import { useState, useEffect } from 'react'
import { insightsApi, channelsApi } from '../services/api'
import {
  Lightbulb, AlertTriangle, TrendingUp, Target, RefreshCw, X
} from 'lucide-react'

export default function Insights() {
  const [loading, setLoading] = useState(true)
  const [insights, setInsights] = useState<any[]>([])
  const [summary, setSummary] = useState<any>(null)
  const [channels, setChannels] = useState<any[]>([])
  const [generating, setGenerating] = useState(false)
  const [filter, setFilter] = useState('')

  useEffect(() => {
    fetchData()
  }, [filter])

  const fetchData = async () => {
    try {
      const [insightsRes, summaryRes, channelsRes] = await Promise.all([
        insightsApi.getAll({ insight_type: filter || undefined, limit: 50 }),
        insightsApi.getSummary(),
        channelsApi.getAll(),
      ])
      setInsights(insightsRes.data)
      setSummary(summaryRes.data)
      setChannels(channelsRes.data)
    } catch (err) {
      console.error('Failed to fetch insights', err)
    } finally {
      setLoading(false)
    }
  }

  const handleGenerate = async () => {
    if (channels.length === 0) return
    setGenerating(true)
    try {
      const endDate = new Date()
      const startDate = new Date()
      startDate.setDate(startDate.getDate() - 30)

      await insightsApi.generate({
        channel_ids: channels.map(c => c.id),
        start_date: startDate.toISOString(),
        end_date: endDate.toISOString(),
      })
      fetchData()
    } catch (err) {
      console.error('Failed to generate insights', err)
    } finally {
      setGenerating(false)
    }
  }

  const handleDismiss = async (id: number) => {
    try {
      await insightsApi.dismiss(id)
      fetchData()
    } catch (err) {
      console.error('Failed to dismiss insight', err)
    }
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
    performance: 'bg-blue-50 text-blue-600 border-blue-200',
    trend: 'bg-purple-50 text-purple-600 border-purple-200',
    recommendation: 'bg-yellow-50 text-yellow-600 border-yellow-200',
    alert: 'bg-red-50 text-red-600 border-red-200',
    opportunity: 'bg-green-50 text-green-600 border-green-200',
    benchmark: 'bg-indigo-50 text-indigo-600 border-indigo-200',
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Insights</h1>
          <p className="text-gray-500">AI-generated insights and recommendations</p>
        </div>
        <button
          onClick={handleGenerate}
          disabled={generating || channels.length === 0}
          className="btn-primary flex items-center"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${generating ? 'animate-spin' : ''}`} />
          {generating ? 'Generating...' : 'Generate Insights'}
        </button>
      </div>

      {/* Summary */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="stat-card">
            <p className="stat-label">Total Insights</p>
            <p className="stat-value">{summary.total_insights}</p>
          </div>
          <div className="stat-card">
            <p className="stat-label">High Priority</p>
            <p className="stat-value text-red-600">{summary.high_priority_count}</p>
          </div>
          <div className="stat-card">
            <p className="stat-label">Recommendations</p>
            <p className="stat-value">{summary.insights_by_type?.recommendation || 0}</p>
          </div>
          <div className="stat-card">
            <p className="stat-label">Opportunities</p>
            <p className="stat-value">{summary.insights_by_type?.opportunity || 0}</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex space-x-2">
        <button
          onClick={() => setFilter('')}
          className={`px-3 py-1 rounded-full text-sm ${!filter ? 'bg-primary-600 text-white' : 'bg-gray-100 text-gray-700'}`}
        >
          All
        </button>
        <button
          onClick={() => setFilter('recommendation')}
          className={`px-3 py-1 rounded-full text-sm ${filter === 'recommendation' ? 'bg-primary-600 text-white' : 'bg-gray-100 text-gray-700'}`}
        >
          Recommendations
        </button>
        <button
          onClick={() => setFilter('alert')}
          className={`px-3 py-1 rounded-full text-sm ${filter === 'alert' ? 'bg-primary-600 text-white' : 'bg-gray-100 text-gray-700'}`}
        >
          Alerts
        </button>
        <button
          onClick={() => setFilter('opportunity')}
          className={`px-3 py-1 rounded-full text-sm ${filter === 'opportunity' ? 'bg-primary-600 text-white' : 'bg-gray-100 text-gray-700'}`}
        >
          Opportunities
        </button>
      </div>

      {/* Insights List */}
      <div className="space-y-4">
        {insights.length === 0 ? (
          <div className="card text-center py-12 text-gray-500">
            <Lightbulb className="w-12 h-12 mx-auto mb-3 text-gray-300" />
            <p>No insights available.</p>
            <p className="text-sm">Click "Generate Insights" to analyze your data.</p>
          </div>
        ) : (
          insights.map((insight) => {
            const Icon = insightIcons[insight.insight_type] || Lightbulb
            const colorClass = insightColors[insight.insight_type] || 'bg-gray-50 text-gray-600 border-gray-200'

            return (
              <div key={insight.id} className={`card border ${colorClass.split(' ')[2]}`}>
                <div className="flex items-start justify-between">
                  <div className="flex items-start space-x-4">
                    <div className={`p-3 rounded-lg ${colorClass.split(' ').slice(0, 2).join(' ')}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="flex items-center space-x-2">
                        <h4 className="font-medium">{insight.title}</h4>
                        {insight.priority >= 8 && (
                          <span className="px-2 py-0.5 bg-red-100 text-red-700 text-xs rounded-full">
                            High Priority
                          </span>
                        )}
                      </div>
                      <p className="text-gray-600 mt-1">{insight.description}</p>
                      {insight.ai_recommendation && (
                        <p className="text-sm text-primary-600 mt-2">
                          <strong>Recommendation:</strong> {insight.ai_recommendation}
                        </p>
                      )}
                      {insight.metric_name && (
                        <div className="mt-2 flex items-center space-x-4 text-sm text-gray-500">
                          <span>Metric: {insight.metric_name}</span>
                          {insight.metric_value !== null && (
                            <span>Value: {insight.metric_value}</span>
                          )}
                          {insight.metric_change !== null && (
                            <span>Change: {insight.metric_change > 0 ? '+' : ''}{insight.metric_change.toFixed(1)}%</span>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                  <button
                    onClick={() => handleDismiss(insight.id)}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}
