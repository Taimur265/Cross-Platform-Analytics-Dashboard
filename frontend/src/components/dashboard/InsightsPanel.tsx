import { Link } from 'react-router-dom'
import { Lightbulb, AlertTriangle, TrendingUp, Target, ArrowRight } from 'lucide-react'

interface Insight {
  id: number
  insight_type: string
  title: string
  description: string
  priority: number
}

interface InsightsPanelProps {
  insights: Insight[]
}

const insightIcons: Record<string, any> = {
  performance: TrendingUp,
  trend: TrendingUp,
  recommendation: Lightbulb,
  alert: AlertTriangle,
  opportunity: Target,
  benchmark: Target,
}

const insightColors: Record<string, string> = {
  performance: 'bg-blue-50 text-blue-600',
  trend: 'bg-purple-50 text-purple-600',
  recommendation: 'bg-yellow-50 text-yellow-600',
  alert: 'bg-red-50 text-red-600',
  opportunity: 'bg-green-50 text-green-600',
  benchmark: 'bg-indigo-50 text-indigo-600',
}

export default function InsightsPanel({ insights }: InsightsPanelProps) {
  return (
    <div className="card h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">AI Insights</h3>
        <Link to="/insights" className="text-sm text-primary-600 hover:text-primary-700 flex items-center">
          View all
          <ArrowRight className="w-4 h-4 ml-1" />
        </Link>
      </div>

      {insights.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <Lightbulb className="w-12 h-12 mx-auto mb-3 text-gray-300" />
          <p>No insights yet.</p>
          <p className="text-sm">Insights will appear as we analyze your data.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {insights.map((insight) => {
            const Icon = insightIcons[insight.insight_type] || Lightbulb
            const colorClass = insightColors[insight.insight_type] || 'bg-gray-50 text-gray-600'

            return (
              <div key={insight.id} className="flex items-start space-x-3 p-3 bg-gray-50 rounded-lg">
                <div className={`p-2 rounded-lg ${colorClass}`}>
                  <Icon className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {insight.title}
                  </p>
                  <p className="text-xs text-gray-500 line-clamp-2">
                    {insight.description}
                  </p>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
