import { useState, useEffect } from 'react'
import { analyticsApi } from '../services/api'
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts'

export default function Analytics() {
  const [loading, setLoading] = useState(true)
  const [engagement, setEngagement] = useState<any>(null)
  const [demographics, setDemographics] = useState<any>(null)
  const [optimalTimes, setOptimalTimes] = useState<any>(null)

  useEffect(() => {
    fetchAnalytics()
  }, [])

  const fetchAnalytics = async () => {
    try {
      const [engRes, demoRes, timesRes] = await Promise.all([
        analyticsApi.getEngagement(),
        analyticsApi.getDemographics(),
        analyticsApi.getOptimalTimes(),
      ])
      setEngagement(engRes.data)
      setDemographics(demoRes.data)
      setOptimalTimes(timesRes.data)
    } catch (err) {
      console.error('Failed to fetch analytics', err)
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

  const COLORS = ['#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

  const ageData = demographics?.age_groups
    ? Object.entries(demographics.age_groups).map(([name, value]) => ({ name, value }))
    : []

  const genderData = demographics?.gender_distribution
    ? Object.entries(demographics.gender_distribution).map(([name, value]) => ({ name, value }))
    : []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="text-gray-500">Detailed analytics and audience insights</p>
      </div>

      {/* Engagement Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Engagement Trend</h3>
          {engagement?.dates && (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={engagement.dates.map((date: string, i: number) => ({
                date: new Date(date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
                rate: engagement.rates[i]
              }))}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line type="monotone" dataKey="rate" stroke="#2563eb" strokeWidth={2} name="Engagement %" />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Engagement Breakdown</h3>
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Like Rate</span>
              <span className="font-medium">{engagement?.like_rate?.toFixed(2)}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${Math.min(engagement?.like_rate * 10, 100)}%` }}></div>
            </div>

            <div className="flex justify-between items-center">
              <span className="text-gray-600">Comment Rate</span>
              <span className="font-medium">{engagement?.comment_rate?.toFixed(2)}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div className="bg-green-600 h-2 rounded-full" style={{ width: `${Math.min(engagement?.comment_rate * 20, 100)}%` }}></div>
            </div>

            <div className="flex justify-between items-center">
              <span className="text-gray-600">Share Rate</span>
              <span className="font-medium">{engagement?.share_rate?.toFixed(2)}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div className="bg-purple-600 h-2 rounded-full" style={{ width: `${Math.min(engagement?.share_rate * 30, 100)}%` }}></div>
            </div>
          </div>
        </div>
      </div>

      {/* Demographics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Age Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={ageData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#2563eb" name="Percentage" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Gender Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={genderData}
                cx="50%"
                cy="50%"
                outerRadius={100}
                dataKey="value"
                label={({ name, value }) => `${name}: ${value}%`}
              >
                {genderData.map((_: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Optimal Posting Times */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Optimal Posting Times</h3>
        {optimalTimes?.best_times?.length > 0 ? (
          <div>
            <p className="text-gray-600 mb-4">{optimalTimes.analysis}</p>
            <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
              {optimalTimes.best_times.slice(0, 5).map((time: any, index: number) => (
                <div key={index} className="bg-primary-50 rounded-lg p-4 text-center">
                  <p className="font-medium text-primary-600">{time.day_of_week}</p>
                  <p className="text-2xl font-bold">{time.hour}:00</p>
                  <p className="text-sm text-gray-500">{time.avg_views.toLocaleString()} avg views</p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-gray-500 text-center py-8">Not enough data to determine optimal posting times.</p>
        )}
      </div>
    </div>
  )
}
