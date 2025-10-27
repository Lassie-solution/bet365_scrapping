'use client'

import { Wifi, WifiOff } from 'lucide-react'

export default function ConnectionStatus({ connected }: { connected: boolean }) {
  return (
    <div className={`flex items-center space-x-2 px-4 py-2 rounded-full ${
      connected ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
    }`}>
      {connected ? (
        <Wifi className="w-5 h-5 animate-pulse" />
      ) : (
        <WifiOff className="w-5 h-5" />
      )}
      <span className="text-sm font-semibold">
        {connected ? 'Live' : 'Disconnected'}
      </span>
    </div>
  )
}
