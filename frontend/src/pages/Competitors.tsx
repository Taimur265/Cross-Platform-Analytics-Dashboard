import { useState, useEffect } from 'react'
import { competitorsApi, channelsApi } from '../services/api'
import { Plus, Trash2, TrendingUp, TrendingDown, Minus } from 'lucide-react'

export default function Competitors() {
  const [loading, setLoading] = useState(true)
  const [competitors, setCompetitors] = useState<any[]>([])
  const [channels, setChannels] = useState<any[]>([])
  const [benchmarks, setBenchmarks] = useState<any[]>([])
  const [showAddModal, setShowAddModal] = useState(false)
  const [newCompetitor, setNewCompetitor] = useState({
    platform: 'youtube',
    platform_channel_id: '',
    channel_name: '',
    channel_url: '',
  })

  useEffect(() => {
    fetchData()
  }, [])

  const fetchData = async () => {
    try {
      const [compRes, channelsRes] = await Promise.all([
        competitorsApi.getAll(),
        channelsApi.getAll(),
      ])
      setCompetitors(compRes.data)
      setChannels(channelsRes.data)

      if (channelsRes.data.length > 0) {
        const benchRes = await competitorsApi.getBenchmarks(channelsRes.data[0].id)
        setBenchmarks(benchRes.data)
      }
    } catch (err) {
      console.error('Failed to fetch competitors', err)
    } finally {
      setLoading(false)
    }
  }

  const handleAddCompetitor = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await competitorsApi.create(newCompetitor)
      setShowAddModal(false)
      setNewCompetitor({
        platform: 'youtube',
        platform_channel_id: '',
        channel_name: '',
        channel_url: '',
      })
      fetchData()
    } catch (err) {
      console.error('Failed to add competitor', err)
    }
  }

  const handleDeleteCompetitor = async (id: number) => {
    if (!confirm('Are you sure you want to stop tracking this competitor?')) return
    try {
      await competitorsApi.delete(id)
      fetchData()
    } catch (err) {
      console.error('Failed to delete competitor', err)
    }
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
          <h1 className="text-2xl font-bold text-gray-900">Competitors</h1>
          <p className="text-gray-500">Track and benchmark against your competitors</p>
        </div>
        <button onClick={() => setShowAddModal(true)} className="btn-primary flex items-center">
          <Plus className="w-4 h-4 mr-2" />
          Add Competitor
        </button>
      </div>

      {/* Benchmarks */}
      {benchmarks.length > 0 && (
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Benchmark Comparison</h3>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 font-medium text-gray-500">Competitor</th>
                  <th className="text-right py-3 px-4 font-medium text-gray-500">Subscribers</th>
                  <th className="text-right py-3 px-4 font-medium text-gray-500">Views</th>
                  <th className="text-right py-3 px-4 font-medium text-gray-500">Your Position</th>
                </tr>
              </thead>
              <tbody>
                {benchmarks.map((benchmark) => (
                  <tr key={benchmark.competitor_id} className="border-b border-gray-100">
                    <td className="py-3 px-4 font-medium">{benchmark.competitor_name}</td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end">
                        {benchmark.subscriber_diff > 0 ? (
                          <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
                        ) : benchmark.subscriber_diff < 0 ? (
                          <TrendingDown className="w-4 h-4 text-red-500 mr-1" />
                        ) : (
                          <Minus className="w-4 h-4 text-gray-400 mr-1" />
                        )}
                        <span className={benchmark.subscriber_diff >= 0 ? 'text-green-600' : 'text-red-600'}>
                          {benchmark.subscriber_diff >= 0 ? '+' : ''}{benchmark.subscriber_diff.toLocaleString()}
                        </span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end">
                        {benchmark.views_diff > 0 ? (
                          <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
                        ) : benchmark.views_diff < 0 ? (
                          <TrendingDown className="w-4 h-4 text-red-500 mr-1" />
                        ) : (
                          <Minus className="w-4 h-4 text-gray-400 mr-1" />
                        )}
                        <span className={benchmark.views_diff >= 0 ? 'text-green-600' : 'text-red-600'}>
                          {benchmark.views_diff >= 0 ? '+' : ''}{benchmark.views_diff.toLocaleString()}
                        </span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <span className={`inline-flex px-2 py-1 rounded text-xs font-medium ${
                        benchmark.subscriber_diff_pct >= 0
                          ? 'bg-green-100 text-green-700'
                          : 'bg-red-100 text-red-700'
                      }`}>
                        {benchmark.subscriber_diff_pct >= 0 ? '+' : ''}{benchmark.subscriber_diff_pct.toFixed(1)}%
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Competitors List */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Tracked Competitors</h3>
        {competitors.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <p>No competitors tracked yet.</p>
            <p className="text-sm">Add competitors to benchmark your performance.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {competitors.map((comp) => (
              <div key={comp.id} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-medium">{comp.channel_name}</p>
                    <p className="text-sm text-gray-500 capitalize">{comp.platform}</p>
                  </div>
                  <button
                    onClick={() => handleDeleteCompetitor(comp.id)}
                    className="text-gray-400 hover:text-red-500"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                <div className="mt-3 space-y-1 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Subscribers</span>
                    <span>{comp.subscriber_count.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Views</span>
                    <span>{comp.total_views.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Videos</span>
                    <span>{comp.video_count}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">Add Competitor</h3>
            <form onSubmit={handleAddCompetitor} className="space-y-4">
              <div>
                <label className="label">Platform</label>
                <select
                  value={newCompetitor.platform}
                  onChange={(e) => setNewCompetitor({ ...newCompetitor, platform: e.target.value })}
                  className="input"
                >
                  <option value="youtube">YouTube</option>
                  <option value="tiktok">TikTok</option>
                </select>
              </div>
              <div>
                <label className="label">Channel ID</label>
                <input
                  type="text"
                  value={newCompetitor.platform_channel_id}
                  onChange={(e) => setNewCompetitor({ ...newCompetitor, platform_channel_id: e.target.value })}
                  className="input"
                  required
                />
              </div>
              <div>
                <label className="label">Channel Name</label>
                <input
                  type="text"
                  value={newCompetitor.channel_name}
                  onChange={(e) => setNewCompetitor({ ...newCompetitor, channel_name: e.target.value })}
                  className="input"
                  required
                />
              </div>
              <div className="flex justify-end space-x-3">
                <button type="button" onClick={() => setShowAddModal(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Add Competitor
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
