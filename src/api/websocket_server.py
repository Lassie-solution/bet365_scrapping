"""WebSocket server for real-time odds streaming."""

import asyncio
import json
from datetime import datetime
from typing import Set
from fastapi import WebSocket, WebSocketDisconnect
from src.utils.logger import logger


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """Accept new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"New WebSocket connection. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection."""
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients."""
        disconnected = set()

        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send to client: {e}")
                disconnected.add(connection)

        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)

    async def send_personal(self, message: dict, websocket: WebSocket):
        """Send message to specific client."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")


# Global connection manager
manager = ConnectionManager()


async def stream_live_odds(sport: str = "football"):
    """
    Continuously scrape and stream live odds.

    This function runs in the background and broadcasts
    updates to all connected WebSocket clients.
    """
    from src.scrapers.football import FootballScraper
    from src.models.odds import Event

    logger.info(f"Starting live odds stream for {sport}")

    scraper = None
    scrape_interval = 10  # seconds between scrapes

    try:
        while True:
            if len(manager.active_connections) == 0:
                # No clients connected, wait
                await asyncio.sleep(5)
                continue

            # Initialize scraper if needed
            if scraper is None:
                scraper = FootballScraper(use_playwright=True, headless=True)
                await scraper.initialize_async()
                logger.info("Scraper initialized for live streaming")

            try:
                # Scrape live matches
                logger.info("Scraping live odds...")
                result = await scraper.scrape_sport_async(sport)

                if result.events:
                    # Prepare broadcast message
                    message = {
                        "type": "odds_update",
                        "timestamp": datetime.utcnow().isoformat(),
                        "sport": sport,
                        "events_count": len(result.events),
                        "events": [
                            {
                                "event_id": e.event_id,
                                "home_team": e.home_team.name,
                                "away_team": e.away_team.name,
                                "league": e.league,
                                "is_live": e.is_live,
                                "markets": [
                                    {
                                        "name": m.market_name,
                                        "type": m.market_type,
                                        "odds": [
                                            {
                                                "outcome": o.outcome,
                                                "decimal_odds": o.decimal_odds
                                            }
                                            for o in m.odds
                                        ]
                                    }
                                    for m in e.markets
                                ]
                            }
                            for e in result.events[:10]  # Limit to 10 events
                        ]
                    }

                    # Broadcast to all clients
                    await manager.broadcast(message)
                    logger.success(f"Broadcasted {len(result.events)} events to {len(manager.active_connections)} clients")

            except Exception as e:
                logger.error(f"Error during scraping: {e}")
                # Send error message to clients
                await manager.broadcast({
                    "type": "error",
                    "message": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })

            # Wait before next scrape
            await asyncio.sleep(scrape_interval)

    except Exception as e:
        logger.error(f"Live stream error: {e}")
    finally:
        if scraper:
            await scraper.close_async()
            logger.info("Scraper closed")
