import { Youtube } from 'lucide-react'

interface Channel {
  id: number
  platform: string
  channel_name: string
  subscriber_count: number
  total_views: number
  video_count: number
}

interface PlatformComparisonProps {
  channels: Channel[]
}

export default function PlatformComparison({ channels }: PlatformComparisonProps) {
  const youtubeChannels = channels.filter(c => c.platform === 'youtube')
  const tiktokChannels = channels.filter(c => c.platform === 'tiktok')

  const youtubeStats = {
    subscribers: youtubeChannels.reduce((sum, c) => sum + c.subscriber_count, 0),
    views: youtubeChannels.reduce((sum, c) => sum + c.total_views, 0),
    videos: youtubeChannels.reduce((sum, c) => sum + c.video_count, 0),
  }

  const tiktokStats = {
    subscribers: tiktokChannels.reduce((sum, c) => sum + c.subscriber_count, 0),
    views: tiktokChannels.reduce((sum, c) => sum + c.total_views, 0),
    videos: tiktokChannels.reduce((sum, c) => sum + c.video_count, 0),
  }

  return (
    <div className="card">
      <h3 className="text-lg font-semibold mb-4">Platform Comparison</h3>

      <div className="grid grid-cols-2 gap-4">
        {/* YouTube */}
        <div className="p-4 bg-red-50 rounded-lg">
          <div className="flex items-center mb-3">
            <div className="p-2 bg-red-100 rounded-lg">
              <Youtube className="w-5 h-5 text-red-600" />
            </div>
            <span className="ml-2 font-medium">YouTube</span>
          </div>
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Subscribers</span>
              <span className="font-medium">{youtubeStats.subscribers.toLocaleString()}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Total Views</span>
              <span className="font-medium">{youtubeStats.views.toLocaleString()}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Videos</span>
              <span className="font-medium">{youtubeStats.videos.toLocaleString()}</span>
            </div>
          </div>
        </div>

        {/* TikTok */}
        <div className="p-4 bg-gray-100 rounded-lg">
          <div className="flex items-center mb-3">
            <div className="p-2 bg-gray-200 rounded-lg">
              <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/>
              </svg>
            </div>
            <span className="ml-2 font-medium">TikTok</span>
          </div>
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Followers</span>
              <span className="font-medium">{tiktokStats.subscribers.toLocaleString()}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Total Likes</span>
              <span className="font-medium">{tiktokStats.views.toLocaleString()}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-600">Videos</span>
              <span className="font-medium">{tiktokStats.videos.toLocaleString()}</span>
            </div>
          </div>
        </div>
      </div>

      {channels.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          <p>No channels connected yet.</p>
          <p className="text-sm">Connect your YouTube or TikTok account to see platform comparison.</p>
        </div>
      )}
    </div>
  )
}
