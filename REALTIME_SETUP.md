# Real-Time Odds Scraper with Next.js Dashboard

Complete setup guide for running the real-time betting odds scraper with live dashboard.

## 🏗️ Architecture

```
┌─────────────────┐         WebSocket         ┌──────────────────┐
│  Bet365 Scraper │  ◄─────────────────────►  │  Next.js         │
│  (Python)       │                            │  Dashboard       │
│                 │                            │                  │
│  - Playwright   │     Real-time Updates      │  - React         │
│  - Async Scrape │     (Every 10 seconds)     │  - WebSocket     │
│  - WebSocket    │                            │  - TailwindCSS   │
└─────────────────┘                            └──────────────────┘
```

## 📋 Prerequisites

- Python 3.9+
- Node.js 18+
- Virtual environment activated

## 🚀 Quick Start

### Step 1: Backend Setup (Python)

```bash
# Activate virtual environment
./venv/Scripts/activate  # Windows
source venv/bin/activate # Linux/Mac

# Install additional dependencies (if needed)
pip install websockets

# Start the real-time API server
python -m src.api.realtime_api
```

Server will start at: `http://localhost:8001`
WebSocket endpoint: `ws://localhost:8001/ws/odds`

### Step 2: Frontend Setup (Next.js)

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Dashboard will open at: `http://localhost:3000`

## 🎯 Features

### Backend (Python + WebSocket)

✅ **Real-time Scraping** - Scrapes odds every 10 seconds
✅ **WebSocket Streaming** - Broadcasts updates to all connected clients
✅ **Auto-reconnect** - Clients automatically reconnect if disconnected
✅ **Multiple Sports** - Football, Basketball support
✅ **Live Odds** - Tracks live match odds
✅ **RESTful API** - Additional REST endpoints for manual triggers

### Frontend (Next.js Dashboard)

✅ **Real-time Updates** - Live odds updates via WebSocket
✅ **Beautiful UI** - Modern, responsive design with Tailwind CSS
✅ **Live Indicators** - Shows which matches are currently live
✅ **Connection Status** - Visual indicator of WebSocket connection
✅ **Statistics** - Total events, live events, last update time
✅ **Auto-reconnect** - Automatically reconnects to backend
✅ **Responsive** - Works on mobile, tablet, and desktop

## 📁 Project Structure

```
bet365_scrapping/
├── src/
│   └── api/
│       ├── realtime_api.py      # FastAPI + WebSocket server
│       └── websocket_server.py  # WebSocket connection manager
│
└── frontend/                     # Next.js dashboard
    ├── app/
    │   ├── layout.tsx           # Root layout
    │   ├── page.tsx             # Main dashboard page
    │   └── globals.css          # Global styles
    ├── components/
    │   ├── LiveOddsCard.tsx     # Individual event card
    │   ├── StatsCard.tsx        # Statistics card
    │   └── ConnectionStatus.tsx # WebSocket status indicator
    ├── package.json
    └── tsconfig.json
```

## 🔧 Configuration

### Backend Configuration

Edit `src/api/realtime_api.py`:

```python
# Change scraping interval (seconds)
scrape_interval = 10  # Default: 10 seconds

# Change allowed origins for CORS
allow_origins=["http://localhost:3000"]  # Add your domains
```

### Frontend Configuration

Edit `frontend/app/page.tsx`:

```typescript
// Change WebSocket URL
const websocket = new WebSocket('ws://localhost:8001/ws/odds')

// Adjust reconnection delay
setTimeout(() => connectWebSocket(), 5000)  // 5 seconds
```

## 📡 API Endpoints

### WebSocket

**Connect to live stream:**
```
ws://localhost:8001/ws/odds
```

**Message Types:**

```typescript
// Connection confirmation
{
  "type": "connection",
  "message": "Connected to live odds stream",
  "timestamp": "2025-10-27T..."
}

// Odds update
{
  "type": "odds_update",
  "timestamp": "2025-10-27T...",
  "sport": "football",
  "events_count": 8,
  "events": [...]
}

// Error
{
  "type": "error",
  "message": "Error description",
  "timestamp": "2025-10-27T..."
}
```

### REST API

**Health Check:**
```bash
GET http://localhost:8001/health
```

**Get Stats:**
```bash
GET http://localhost:8001/api/stats
```

**Manual Trigger:**
```bash
POST http://localhost:8001/api/trigger-scrape
Content-Type: application/json

{
  "sport": "football",
  "interval": 10
}
```

## 🧪 Testing

### Test with Mock Data

For testing without actual scraping, you can use the data generator:

```bash
# Generate sample data
python generate_sample_data.py

# This creates sample odds in data/ folder
```

### Test WebSocket Connection

```javascript
// In browser console (while dashboard is running)
const ws = new WebSocket('ws://localhost:8001/ws/odds')
ws.onmessage = (event) => console.log(JSON.parse(event.data))
```

## 🎨 Dashboard Screenshots

The dashboard includes:

1. **Header** - Title and connection status
2. **Stats Cards** - Total events, live events, last update, connection
3. **Live Odds Grid** - Cards showing each match with odds
4. **Live Indicators** - Green pulse for live matches
5. **Responsive Design** - Works on all screen sizes

## 🔥 Real-Time Features

### How It Works

1. **Backend starts** → Initializes scraper and WebSocket server
2. **Client connects** → Dashboard connects via WebSocket
3. **Scraping loop** → Backend scrapes every 10 seconds
4. **Broadcast** → Updates sent to all connected clients
5. **Dashboard updates** → React state updated, UI re-renders
6. **Auto-reconnect** → If disconnected, tries to reconnect every 5 seconds

### Performance

- **Scraping**: ~5-10 seconds per scrape (depends on site speed)
- **WebSocket latency**: < 100ms
- **Dashboard update**: Instant upon receiving data
- **Multiple clients**: Supports unlimited concurrent connections

## 🐛 Troubleshooting

### Backend won't start

```bash
# Check if port 8001 is available
netstat -an | grep 8001  # Linux/Mac
netstat -an | findstr 8001  # Windows

# Try different port
# Edit realtime_api.py, change port=8001 to port=8002
```

### Frontend won't connect

1. Ensure backend is running on port 8001
2. Check browser console for WebSocket errors
3. Verify CORS settings in `realtime_api.py`
4. Try hard refresh (Ctrl+Shift+R)

### No data showing

1. Check if scraper is actually running
2. Look at backend logs for errors
3. Verify WebSocket connection in browser DevTools
4. Check `generate_sample_data.py` for mock data

## 📚 Next Steps

1. **Customize Scraper** - Update selectors for actual Bet365
2. **Add Sports** - Extend to basketball, tennis, etc.
3. **Database** - Store historical odds data
4. **Charts** - Add odds movement charts
5. **Filters** - Filter by league, live status, etc.
6. **Notifications** - Alert on odds changes
7. **Deploy** - Deploy to production

## 🚢 Deployment

### Backend (Python)

```bash
# Using Gunicorn + Uvicorn
pip install gunicorn
gunicorn src.api.realtime_api:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8001
```

### Frontend (Next.js)

```bash
cd frontend
npm run build
npm start

# Or deploy to Vercel
vercel deploy
```

## 📖 Documentation

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Next.js Docs](https://nextjs.org/docs)
- [WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)
- [Tailwind CSS](https://tailwindcss.com/docs)

---

**Built with ❤️ for real-time betting odds analysis**
