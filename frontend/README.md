# Bet365 Live Odds Dashboard

Real-time betting odds dashboard built with Next.js 14 and TypeScript.

## Features

- 🔴 Real-time odds updates via WebSocket
- 📊 Live statistics and event tracking
- 🎨 Beautiful, responsive UI with Tailwind CSS
- 🔄 Auto-reconnect on connection loss
- 📱 Mobile-friendly design

## Quick Start

```bash
# Install dependencies
npm install

# Run development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Requirements

- Node.js 18+
- Backend API running on http://localhost:8001

## Tech Stack

- Next.js 14 (App Router)
- React 18
- TypeScript
- Tailwind CSS
- Lucide Icons

## Project Structure

```
frontend/
├── app/
│   ├── layout.tsx      # Root layout
│   ├── page.tsx        # Main dashboard
│   └── globals.css     # Global styles
├── components/
│   ├── LiveOddsCard.tsx        # Event card component
│   ├── StatsCard.tsx           # Statistics card
│   └── ConnectionStatus.tsx    # WebSocket status
└── package.json
```

## Configuration

Edit `app/page.tsx` to change WebSocket URL:

```typescript
const websocket = new WebSocket('ws://localhost:8001/ws/odds')
```

## Build for Production

```bash
npm run build
npm start
```

## Deploy to Vercel

```bash
vercel deploy
```

## License

MIT
