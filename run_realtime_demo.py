"""Run real-time demo with mock data for testing."""

import asyncio
import json
from datetime import datetime
import random
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Simple demo server
app = FastAPI(title="Bet365 Live Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

connections = set()


def generate_mock_event(event_id: int):
    """Generate a mock betting event."""
    teams = [
        ("Manchester United", "Liverpool"),
        ("Arsenal", "Chelsea"),
        ("Manchester City", "Tottenham"),
        ("Newcastle", "Brighton"),
        ("Real Madrid", "Barcelona"),
    ]

    home, away = random.choice(teams)
    is_live = random.random() > 0.5

    return {
        "event_id": f"evt_{event_id:03d}",
        "home_team": home,
        "away_team": away,
        "league": random.choice(["Premier League", "La Liga", "Bundesliga"]),
        "is_live": is_live,
        "markets": [
            {
                "name": "Match Winner (1X2)",
                "type": "match_winner",
                "odds": [
                    {"outcome": "Home Win", "decimal_odds": round(random.uniform(1.5, 3.5), 2)},
                    {"outcome": "Draw", "decimal_odds": round(random.uniform(2.8, 4.2), 2)},
                    {"outcome": "Away Win", "decimal_odds": round(random.uniform(1.5, 4.0), 2)}
                ]
            },
            {
                "name": "Over/Under 2.5",
                "type": "over_under",
                "odds": [
                    {"outcome": "Over 2.5", "decimal_odds": round(random.uniform(1.6, 2.2), 2)},
                    {"outcome": "Under 2.5", "decimal_odds": round(random.uniform(1.6, 2.2), 2)}
                ]
            }
        ]
    }


@app.websocket("/ws/odds")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for live odds."""
    await websocket.accept()
    connections.add(websocket)

    try:
        # Send welcome
        await websocket.send_json({
            "type": "connection",
            "message": "Connected to demo live odds stream",
            "timestamp": datetime.utcnow().isoformat()
        })

        print(f"✅ Client connected. Total: {len(connections)}")

        # Keep connection alive
        while True:
            await asyncio.sleep(1)

    except Exception as e:
        print(f"❌ Client disconnected: {e}")
    finally:
        connections.discard(websocket)


async def broadcast_odds():
    """Broadcast mock odds periodically."""
    while True:
        if connections:
            # Generate mock events
            events = [generate_mock_event(i) for i in range(1, 6)]

            message = {
                "type": "odds_update",
                "timestamp": datetime.utcnow().isoformat(),
                "sport": "football",
                "events_count": len(events),
                "events": events
            }

            # Broadcast to all clients
            disconnected = set()
            for ws in connections:
                try:
                    await ws.send_json(message)
                except:
                    disconnected.add(ws)

            # Clean up
            for ws in disconnected:
                connections.discard(ws)

            if connections:
                print(f"📡 Broadcasted {len(events)} events to {len(connections)} clients")

        await asyncio.sleep(5)  # Update every 5 seconds


@app.on_event("startup")
async def startup():
    """Start background tasks."""
    asyncio.create_task(broadcast_odds())
    print("🚀 Demo server started!")
    print("📡 WebSocket: ws://localhost:8001/ws/odds")
    print("🌐 Open Next.js dashboard at: http://localhost:3000")


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "name": "Bet365 Live Demo Server",
        "websocket": "ws://localhost:8001/ws/odds",
        "active_connections": len(connections),
        "status": "running"
    }


if __name__ == "__main__":
    print("=" * 60)
    print("REAL-TIME BETTING ODDS DEMO")
    print("=" * 60)
    print("\n1. Starting demo WebSocket server...")
    print("2. Open Next.js dashboard: http://localhost:3000")
    print("3. Watch live odds update every 5 seconds\n")
    print("=" * 60)

    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="warning")
