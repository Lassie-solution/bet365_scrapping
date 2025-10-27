"""Real-time API with WebSocket support."""

import asyncio
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.api.websocket_server import manager, stream_live_odds
from src.utils.logger import logger

# Initialize FastAPI app
app = FastAPI(
    title="Bet365 Real-Time Odds API",
    description="WebSocket API for live betting odds streaming",
    version="2.0.0"
)

# CORS middleware - Allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # Next.js default
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Background task for live streaming
streaming_task = None


class StreamConfig(BaseModel):
    """Stream configuration."""
    sport: str = "football"
    interval: int = 10


@app.on_event("startup")
async def startup_event():
    """Start background tasks on startup."""
    global streaming_task
    logger.info("Starting real-time API server")

    # Start live odds streaming in background
    streaming_task = asyncio.create_task(stream_live_odds("football"))
    logger.info("Live odds streaming started")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    global streaming_task
    if streaming_task:
        streaming_task.cancel()
    logger.info("Real-time API server shutdown")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Bet365 Real-Time Odds API",
        "version": "2.0.0",
        "websocket_url": "/ws/odds",
        "active_connections": len(manager.active_connections),
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "active_connections": len(manager.active_connections)
    }


@app.get("/api/stats")
async def get_stats():
    """Get current statistics."""
    return {
        "active_websocket_connections": len(manager.active_connections),
        "streaming_active": streaming_task is not None and not streaming_task.done(),
        "timestamp": datetime.utcnow().isoformat()
    }


@app.websocket("/ws/odds")
async def websocket_odds_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time odds streaming.

    Clients connect here to receive live odds updates.
    """
    await manager.connect(websocket)

    try:
        # Send welcome message
        await websocket.send_json({
            "type": "connection",
            "message": "Connected to live odds stream",
            "timestamp": datetime.utcnow().isoformat()
        })

        # Keep connection alive and handle client messages
        while True:
            try:
                # Receive messages from client (if any)
                data = await websocket.receive_text()
                message = eval(data)  # Parse JSON

                # Handle client requests
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                elif message.get("type") == "subscribe":
                    sport = message.get("sport", "football")
                    await websocket.send_json({
                        "type": "subscribed",
                        "sport": sport,
                        "timestamp": datetime.utcnow().isoformat()
                    })

            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.warning(f"WebSocket message error: {e}")
                await asyncio.sleep(0.1)

    except WebSocketDisconnect:
        logger.info("Client disconnected")
    finally:
        manager.disconnect(websocket)


@app.post("/api/trigger-scrape")
async def trigger_manual_scrape(config: StreamConfig):
    """Manually trigger a scrape and broadcast results."""
    try:
        from src.scrapers.football import FootballScraper

        scraper = FootballScraper(use_playwright=True, headless=True)
        await scraper.initialize_async()

        result = await scraper.scrape_sport_async(config.sport)
        await scraper.close_async()

        if result.events:
            # Broadcast to connected clients
            message = {
                "type": "manual_update",
                "timestamp": datetime.utcnow().isoformat(),
                "sport": config.sport,
                "events_count": len(result.events),
                "events": [
                    {
                        "event_id": e.event_id,
                        "home_team": e.home_team.name,
                        "away_team": e.away_team.name,
                        "league": e.league,
                        "markets": [
                            {
                                "name": m.market_name,
                                "odds": [
                                    {"outcome": o.outcome, "decimal_odds": o.decimal_odds}
                                    for o in m.odds
                                ]
                            }
                            for m in e.markets[:2]
                        ]
                    }
                    for e in result.events[:5]
                ]
            }

            await manager.broadcast(message)

            return {
                "success": True,
                "events_scraped": len(result.events),
                "broadcasted_to": len(manager.active_connections)
            }
        else:
            return {
                "success": False,
                "message": "No events found"
            }

    except Exception as e:
        logger.error(f"Manual scrape failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "realtime_api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
