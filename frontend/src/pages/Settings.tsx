import { useState, useEffect } from 'react'
import { channelsApi } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { Plus, Trash2, RefreshCw, Youtube } from 'lucide-react'

export default function Settings() {
  const { user } = useAuth()
  const [channels, setChannels] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddModal, setShowAddModal] = useState(false)
  const [syncing, setSyncing] = useState<number | null>(null)
  const [newChannel, setNewChannel] = useState({
    platform: 'youtube',
    platform_channel_id: '',
    channel_name: '',
    channel_url: '',
    access_token: '',
    refresh_token: '',
  })

  useEffect(() => {
    fetchChannels()
  }, [])

  const fetchChannels = async () => {
    try {
      const res = await channelsApi.getAll()
      setChannels(res.data)
    } catch (err) {
      console.error('Failed to fetch channels', err)
    } finally {
      setLoading(false)
    }
  }

  const handleAddChannel = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await channelsApi.create(newChannel)
      setShowAddModal(false)
      setNewChannel({
        platform: 'youtube',
        platform_channel_id: '',
        channel_name: '',
        channel_url: '',
        access_token: '',
        refresh_token: '',
      })
      fetchChannels()
    } catch (err) {
      console.error('Failed to add channel', err)
    }
  }

  const handleDeleteChannel = async (id: number) => {
    if (!confirm('Are you sure you want to delete this channel?')) return
    try {
      await channelsApi.delete(id)
      fetchChannels()
    } catch (err) {
      console.error('Failed to delete channel', err)
    }
  }

  const handleSync = async (id: number) => {
    setSyncing(id)
    try {
      await channelsApi.sync(id)
      fetchChannels()
    } catch (err) {
      console.error('Failed to sync channel', err)
    } finally {
      setSyncing(null)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-500">Manage your account and connected channels</p>
      </div>

      {/* Account Settings */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Account</h3>
        <div className="space-y-4">
          <div>
            <label className="label">Email</label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="input bg-gray-50"
            />
          </div>
          <div>
            <label className="label">Full Name</label>
            <input
              type="text"
              value={user?.full_name || ''}
              disabled
              className="input bg-gray-50"
            />
          </div>
        </div>
      </div>

      {/* Connected Channels */}
      <div className="card">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold">Connected Channels</h3>
          <button onClick={() => setShowAddModal(true)} className="btn-primary text-sm flex items-center">
            <Plus className="w-4 h-4 mr-1" />
            Add Channel
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        ) : channels.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <p>No channels connected yet.</p>
            <p className="text-sm">Add a channel to start tracking your analytics.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {channels.map((channel) => (
              <div key={channel.id} className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                <div className="flex items-center space-x-4">
                  <div className={`p-2 rounded-lg ${channel.platform === 'youtube' ? 'bg-red-50' : 'bg-gray-100'}`}>
                    {channel.platform === 'youtube' ? (
                      <Youtube className="w-5 h-5 text-red-600" />
                    ) : (
                      <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/>
                      </svg>
                    )}
                  </div>
                  <div>
                    <p className="font-medium">{channel.channel_name}</p>
                    <p className="text-sm text-gray-500">
                      {channel.subscriber_count.toLocaleString()} subscribers
                      {channel.last_synced_at && (
                        <span className="ml-2">
                          Last synced: {new Date(channel.last_synced_at).toLocaleDateString()}
                        </span>
                      )}
                    </p>
                  </div>
                </div>
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => handleSync(channel.id)}
                    disabled={syncing === channel.id}
                    className="btn-secondary text-sm py-1 px-3"
                  >
                    <RefreshCw className={`w-4 h-4 ${syncing === channel.id ? 'animate-spin' : ''}`} />
                  </button>
                  <button
                    onClick={() => handleDeleteChannel(channel.id)}
                    className="text-gray-400 hover:text-red-500 p-1"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add Channel Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">Add Channel</h3>
            <form onSubmit={handleAddChannel} className="space-y-4">
              <div>
                <label className="label">Platform</label>
                <select
                  value={newChannel.platform}
                  onChange={(e) => setNewChannel({ ...newChannel, platform: e.target.value })}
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
                  value={newChannel.platform_channel_id}
                  onChange={(e) => setNewChannel({ ...newChannel, platform_channel_id: e.target.value })}
                  className="input"
                  placeholder="UC..."
                  required
                />
              </div>
              <div>
                <label className="label">Channel Name</label>
                <input
                  type="text"
                  value={newChannel.channel_name}
                  onChange={(e) => setNewChannel({ ...newChannel, channel_name: e.target.value })}
                  className="input"
                  required
                />
              </div>
              <div>
                <label className="label">Access Token</label>
                <input
                  type="password"
                  value={newChannel.access_token}
                  onChange={(e) => setNewChannel({ ...newChannel, access_token: e.target.value })}
                  className="input"
                  placeholder="OAuth access token"
                />
              </div>
              <div className="flex justify-end space-x-3">
                <button type="button" onClick={() => setShowAddModal(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Add Channel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
