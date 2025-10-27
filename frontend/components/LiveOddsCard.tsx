'use client'

import { Trophy, TrendingUp } from 'lucide-react'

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

export default function LiveOddsCard({ event }: { event: Event }) {
  const mainMarket = event.markets.find(m => m.type === 'match_winner') || event.markets[0]

  return (
    <div className={`bg-gray-800 rounded-lg p-6 shadow-xl border-2 transition-all hover:scale-105 ${
      event.is_live ? 'border-green-500 pulse-green' : 'border-gray-700'
    }`}>
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-2">
          <Trophy className="w-5 h-5 text-yellow-500" />
          <span className="text-sm text-gray-400">{event.league}</span>
        </div>
        {event.is_live && (
          <span className="flex items-center space-x-1 text-green-400 text-sm font-semibold">
            <span className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></span>
            <span>LIVE</span>
          </span>
        )}
      </div>

      {/* Teams */}
      <div className="mb-6">
        <div className="flex items-center justify-between">
          <h3 className="text-xl font-bold text-white">{event.home_team}</h3>
          <span className="text-gray-500 text-lg">vs</span>
          <h3 className="text-xl font-bold text-white">{event.away_team}</h3>
        </div>
      </div>

      {/* Odds */}
      {mainMarket && (
        <div className="space-y-3">
          <div className="flex items-center space-x-2 mb-2">
            <TrendingUp className="w-4 h-4 text-blue-400" />
            <p className="text-sm font-semibold text-gray-300">{mainMarket.name}</p>
          </div>

          <div className="grid grid-cols-3 gap-2">
            {mainMarket.odds.map((odd, idx) => (
              <div
                key={idx}
                className="bg-gray-700 rounded-lg p-3 text-center hover:bg-gray-600 transition-colors cursor-pointer"
              >
                <div className="text-xs text-gray-400 mb-1">{odd.outcome}</div>
                <div className="text-2xl font-bold text-green-400">
                  {odd.decimal_odds?.toFixed(2) || 'N/A'}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Additional Markets Count */}
      {event.markets.length > 1 && (
        <div className="mt-4 pt-4 border-t border-gray-700">
          <p className="text-xs text-gray-500 text-center">
            +{event.markets.length - 1} more markets available
          </p>
        </div>
      )}
    </div>
  )
}
