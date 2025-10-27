'use client'

import { useState, useEffect, useCallback } from 'react'
import LiveOddsCard from '@/components/LiveOddsCard'
import StatsCard from '@/components/StatsCard'
import ConnectionStatus from '@/components/ConnectionStatus'
import { Activity, TrendingUp, Clock, Wifi } from 'lucide-react'

interface OddsData {
  outcome: string
  decimal_odds: number
}

interface Market {
  name: string
  type: string
  odds: OddsData[]
}

interface Event {
  event_id: string
  home_team: string
  away_team: string
  league: string
  is_live: boolean
  markets: Market[]
}

interface WebSocketMessage {
  type: string
  timestamp: string
  sport?: string
  events_count?: number
  events?: Event[]
  message?: string
}

export default function Home() {
  const [events, setEvents] = useState<Event[]>([])
  const [connected, setConnected] = useState(false)
  const [lastUpdate, setLastUpdate] = useState<string>('')
  const [totalEvents, setTotalEvents] = useState(0)
  const [liveEvents, setLiveEvents] = useState(0)
  const [ws, setWs] = useState<WebSocket | null>(null)

  const connectWebSocket = useCallback(() => {
    const websocket = new WebSocket('ws://localhost:8001/ws/odds')

    websocket.onopen = () => {
      console.log('WebSocket connected')
      setConnected(true)
    }

    websocket.onmessage = (event) => {
      try {
        const data: WebSocketMessage = JSON.parse(event.data)
        console.log('Received:', data.type)

        if (data.type === 'odds_update' && data.events) {
          setEvents(data.events)
          setTotalEvents(data.events_count || 0)
          setLiveEvents(data.events.filter(e => e.is_live).length)
          setLastUpdate(new Date().toLocaleTimeString())
        } else if (data.type === 'connection') {
          console.log(data.message)
        } else if (data.type === 'error') {
          console.error('Error:', data.message)
        }
      } catch (error) {
        console.error('Parse error:', error)
      }
    }

    websocket.onerror = (error) => {
      console.error('WebSocket error:', error)
      setConnected(false)
    }

    websocket.onclose = () => {
      console.log('WebSocket disconnected')
      setConnected(false)

      // Reconnect after 5 seconds
      setTimeout(() => {
        console.log('Attempting to reconnect...')
        connectWebSocket()
      }, 5000)
    }

    setWs(websocket)

    return websocket
  }, [])

  useEffect(() => {
    const websocket = connectWebSocket()

    return () => {
      if (websocket) {
        websocket.close()
      }
    }
  }, [connectWebSocket])

  return (
    <main className="min-h-screen bg-gradient-to-br from-gray-900 to-gray-800 text-white p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold mb-2">
                🎰 Bet365 Live Odds Dashboard
              </h1>
              <p className="text-gray-400">
                Real-time betting odds scraper and visualization
              </p>
            </div>
            <ConnectionStatus connected={connected} />
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <StatsCard
            title="Total Events"
            value={totalEvents}
            icon={<Activity className="w-6 h-6" />}
            color="bg-blue-500"
          />
          <StatsCard
            title="Live Events"
            value={liveEvents}
            icon={<TrendingUp className="w-6 h-6" />}
            color="bg-green-500"
            pulse={liveEvents > 0}
          />
          <StatsCard
            title="Last Update"
            value={lastUpdate || 'Waiting...'}
            icon={<Clock className="w-6 h-6" />}
            color="bg-purple-500"
          />
          <StatsCard
            title="Connection"
            value={connected ? 'Connected' : 'Disconnected'}
            icon={<Wifi className="w-6 h-6" />}
            color={connected ? 'bg-green-500' : 'bg-red-500'}
          />
        </div>

        {/* Events Grid */}
        <div className="space-y-4">
          <h2 className="text-2xl font-bold mb-4">
            Live Odds {events.length > 0 && `(${events.length})`}
          </h2>

          {events.length === 0 ? (
            <div className="bg-gray-800 rounded-lg p-12 text-center">
              <div className="animate-pulse">
                <Activity className="w-12 h-12 mx-auto mb-4 text-gray-600" />
                <p className="text-gray-400 text-lg">
                  {connected ? 'Waiting for odds data...' : 'Connecting to server...'}
                </p>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {events.map((event) => (
                <LiveOddsCard key={event.event_id} event={event} />
              ))}
            </div>
          )}
        </div>
      </div>
    </main>
  )
}
