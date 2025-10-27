'use client'

import { ReactNode } from 'react'

interface StatsCardProps {
  title: string
  value: string | number
  icon: ReactNode
  color: string
  pulse?: boolean
}

export default function StatsCard({ title, value, icon, color, pulse }: StatsCardProps) {
  return (
    <div className={`bg-gray-800 rounded-lg p-6 shadow-lg ${pulse ? 'pulse-green' : ''}`}>
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-medium text-gray-400">{title}</h3>
        <div className={`${color} p-2 rounded-lg`}>
          {icon}
        </div>
      </div>
      <p className="text-3xl font-bold text-white">
        {value}
      </p>
    </div>
  )
}
