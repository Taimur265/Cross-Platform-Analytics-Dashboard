import { useState, useEffect } from 'react'
import { contentApi } from '../services/api'
import { Eye, Heart, MessageSquare, Share2, Play } from 'lucide-react'

interface ContentItem {
  id: number
  title: string
  thumbnail_url?: string
  content_url?: string
  view_count: number
  like_count: number
  comment_count: number
  share_count: number
  engagement_rate: number
  published_at?: string
  duration_seconds?: number
}

export default function Content() {
  const [loading, setLoading] = useState(true)
  const [content, setContent] = useState<ContentItem[]>([])
  const [performance, setPerformance] = useState<any>(null)
  const [sortBy, setSortBy] = useState('published_at')

  useEffect(() => {
    fetchContent()
  }, [sortBy])

  const fetchContent = async () => {
    try {
      const [contentRes, perfRes] = await Promise.all([
        contentApi.getAll({ sort_by: sortBy, limit: 50 }),
        contentApi.getPerformance(),
      ])
      setContent(contentRes.data)
      setPerformance(perfRes.data)
    } catch (err) {
      console.error('Failed to fetch content', err)
    } finally {
      setLoading(false)
    }
  }

  const formatDuration = (seconds?: number) => {
    if (!seconds) return '--:--'
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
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
          <h1 className="text-2xl font-bold text-gray-900">Content</h1>
          <p className="text-gray-500">Manage and analyze your content performance</p>
        </div>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="input w-48"
        >
          <option value="published_at">Most Recent</option>
          <option value="views">Most Views</option>
          <option value="engagement">Highest Engagement</option>
          <option value="likes">Most Likes</option>
        </select>
      </div>

      {/* Performance Summary */}
      {performance && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="stat-card">
            <p className="stat-label">Total Views</p>
            <p className="stat-value">{performance.total_views.toLocaleString()}</p>
          </div>
          <div className="stat-card">
            <p className="stat-label">Total Likes</p>
            <p className="stat-value">{performance.total_likes.toLocaleString()}</p>
          </div>
          <div className="stat-card">
            <p className="stat-label">Total Comments</p>
            <p className="stat-value">{performance.total_comments.toLocaleString()}</p>
          </div>
          <div className="stat-card">
            <p className="stat-label">Avg Engagement</p>
            <p className="stat-value">{performance.avg_engagement_rate.toFixed(2)}%</p>
          </div>
        </div>
      )}

      {/* Content List */}
      <div className="card">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left py-3 px-4 font-medium text-gray-500">Content</th>
                <th className="text-right py-3 px-4 font-medium text-gray-500">Views</th>
                <th className="text-right py-3 px-4 font-medium text-gray-500">Likes</th>
                <th className="text-right py-3 px-4 font-medium text-gray-500">Comments</th>
                <th className="text-right py-3 px-4 font-medium text-gray-500">Engagement</th>
                <th className="text-right py-3 px-4 font-medium text-gray-500">Duration</th>
              </tr>
            </thead>
            <tbody>
              {content.map((item) => (
                <tr key={item.id} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="py-3 px-4">
                    <div className="flex items-center">
                      <div className="w-16 h-10 bg-gray-200 rounded relative overflow-hidden flex-shrink-0">
                        {item.thumbnail_url ? (
                          <img
                            src={item.thumbnail_url}
                            alt={item.title}
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <div className="flex items-center justify-center h-full">
                            <Play className="w-4 h-4 text-gray-400" />
                          </div>
                        )}
                      </div>
                      <div className="ml-3 min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate max-w-xs">
                          {item.title}
                        </p>
                        {item.published_at && (
                          <p className="text-xs text-gray-500">
                            {new Date(item.published_at).toLocaleDateString()}
                          </p>
                        )}
                      </div>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <div className="flex items-center justify-end">
                      <Eye className="w-4 h-4 text-gray-400 mr-1" />
                      {item.view_count.toLocaleString()}
                    </div>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <div className="flex items-center justify-end">
                      <Heart className="w-4 h-4 text-gray-400 mr-1" />
                      {item.like_count.toLocaleString()}
                    </div>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <div className="flex items-center justify-end">
                      <MessageSquare className="w-4 h-4 text-gray-400 mr-1" />
                      {item.comment_count.toLocaleString()}
                    </div>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <span className={`inline-flex items-center px-2 py-1 rounded text-xs font-medium ${
                      item.engagement_rate >= 5
                        ? 'bg-green-100 text-green-700'
                        : item.engagement_rate >= 2
                        ? 'bg-yellow-100 text-yellow-700'
                        : 'bg-gray-100 text-gray-700'
                    }`}>
                      {item.engagement_rate.toFixed(2)}%
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right text-sm text-gray-500">
                    {formatDuration(item.duration_seconds)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {content.length === 0 && (
            <div className="text-center py-12 text-gray-500">
              No content found. Connect a channel to see your content.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
