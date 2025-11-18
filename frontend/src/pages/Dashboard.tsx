import { useState, useEffect } from 'react'
import { analyticsApi, channelsApi, insightsApi } from '../services/api'
import StatsCard from '../components/dashboard/StatsCard'
import PerformanceChart from '../components/charts/PerformanceChart'
import EngagementChart from '../components/charts/EngagementChart'
import PlatformComparison from '../components/dashboard/PlatformComparison'
import InsightsPanel from '../components/dashboard/InsightsPanel'
import { Eye, Users, Heart, Clock } from 'lucide-react'

interface OverviewData {
  total_views: number
  total_subscribers: number
  total_engagement: number
  engagement_rate: number
  watch_time_hours: number
  avg_view_duration: number
  views_change: number
  subscribers_change: number
  engagement_change: number
  dates: string[]
  daily_views: number[]
  daily_subscribers: number[]
  daily_engagement: number[]
}

export default function Dashboard() {
  const [loading, setLoading] = useState(true)
  const [overview, setOverview] = useState<OverviewData | null>(null)
  const [channels, setChannels] = useState<any[]>([])
  const [insights, setInsights] = useState<any[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    try {
      setLoading(true)
      const [overviewRes, channelsRes, insightsRes] = await Promise.all([
        analyticsApi.getOverview(),
        channelsApi.getAll(),
        insightsApi.getAll({ limit: 5 }),
      ])

      setOverview(overviewRes.data)
      setChannels(channelsRes.data)
      setInsights(insightsRes.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-red-50 text-red-600 p-4 rounded-lg">
        {error}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500">Overview of your cross-platform performance</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatsCard
          title="Total Views"
          value={overview?.total_views || 0}
          change={overview?.views_change || 0}
          icon={Eye}
          format="number"
        />
        <StatsCard
          title="Subscribers"
          value={overview?.total_subscribers || 0}
          change={overview?.subscribers_change || 0}
          icon={Users}
          format="number"
        />
        <StatsCard
          title="Engagement Rate"
          value={overview?.engagement_rate || 0}
          change={overview?.engagement_change || 0}
          icon={Heart}
          format="percentage"
        />
        <StatsCard
          title="Watch Time"
          value={overview?.watch_time_hours || 0}
          icon={Clock}
          format="hours"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Performance Trend</h3>
          {overview && (
            <PerformanceChart
              dates={overview.dates}
              views={overview.daily_views}
              subscribers={overview.daily_subscribers}
            />
          )}
        </div>
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Engagement Overview</h3>
          {overview && (
            <EngagementChart
              dates={overview.dates}
              engagement={overview.daily_engagement}
            />
          )}
        </div>
      </div>

      {/* Platform Comparison & Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <PlatformComparison channels={channels} />
        </div>
        <div>
          <InsightsPanel insights={insights} />
        </div>
      </div>
    </div>
  )
}
