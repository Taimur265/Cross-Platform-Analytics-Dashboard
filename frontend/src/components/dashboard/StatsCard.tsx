import { LucideIcon, TrendingUp, TrendingDown } from 'lucide-react'

interface StatsCardProps {
  title: string
  value: number
  change?: number
  icon: LucideIcon
  format?: 'number' | 'percentage' | 'hours'
}

export default function StatsCard({ title, value, change, icon: Icon, format = 'number' }: StatsCardProps) {
  const formatValue = () => {
    switch (format) {
      case 'percentage':
        return `${value.toFixed(2)}%`
      case 'hours':
        return `${value.toLocaleString()} hrs`
      default:
        return value.toLocaleString()
    }
  }

  return (
    <div className="stat-card">
      <div className="flex items-center justify-between">
        <div>
          <p className="stat-label">{title}</p>
          <p className="stat-value mt-1">{formatValue()}</p>
          {change !== undefined && (
            <div className={`flex items-center mt-2 stat-change ${
              change >= 0 ? 'stat-change-positive' : 'stat-change-negative'
            }`}>
              {change >= 0 ? (
                <TrendingUp className="w-4 h-4 mr-1" />
              ) : (
                <TrendingDown className="w-4 h-4 mr-1" />
              )}
              <span>{Math.abs(change).toFixed(1)}%</span>
            </div>
          )}
        </div>
        <div className="p-3 bg-primary-50 rounded-lg">
          <Icon className="w-6 h-6 text-primary-600" />
        </div>
      </div>
    </div>
  )
}
