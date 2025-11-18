import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// Auth
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', new URLSearchParams({ username: email, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  register: (email: string, password: string, fullName?: string) =>
    api.post('/auth/register', { email, password, full_name: fullName }),
  getMe: () => api.get('/auth/me'),
}

// Channels
export const channelsApi = {
  getAll: () => api.get('/channels'),
  get: (id: number) => api.get(`/channels/${id}`),
  create: (data: any) => api.post('/channels', data),
  update: (id: number, data: any) => api.patch(`/channels/${id}`, data),
  delete: (id: number) => api.delete(`/channels/${id}`),
  sync: (id: number) => api.post(`/channels/${id}/sync`),
}

// Analytics
export const analyticsApi = {
  getOverview: (params?: any) => api.get('/analytics/overview', { params }),
  getEngagement: (params?: any) => api.get('/analytics/engagement', { params }),
  getDemographics: (params?: any) => api.get('/analytics/demographics', { params }),
  getOptimalTimes: (params?: any) => api.get('/analytics/optimal-times', { params }),
  getPlatformComparison: (params?: any) => api.get('/analytics/platform-comparison', { params }),
  getAudienceOverlap: () => api.get('/analytics/audience-overlap'),
}

// Content
export const contentApi = {
  getAll: (params?: any) => api.get('/content', { params }),
  getTop: (params?: any) => api.get('/content/top', { params }),
  getPerformance: (params?: any) => api.get('/content/performance', { params }),
  get: (id: number) => api.get(`/content/${id}`),
}

// Competitors
export const competitorsApi = {
  getAll: () => api.get('/competitors'),
  create: (data: any) => api.post('/competitors', data),
  delete: (id: number) => api.delete(`/competitors/${id}`),
  getBenchmarks: (channelId: number) => api.get(`/competitors/benchmark?channel_id=${channelId}`),
  getAnalysis: (channelId: number) => api.get(`/competitors/analysis?channel_id=${channelId}`),
}

// Reports
export const reportsApi = {
  getAll: () => api.get('/reports'),
  get: (id: number) => api.get(`/reports/${id}`),
  create: (data: any) => api.post('/reports', data),
  delete: (id: number) => api.delete(`/reports/${id}`),
  downloadPdf: (id: number) => api.get(`/reports/${id}/download/pdf`, { responseType: 'blob' }),
  downloadExcel: (id: number) => api.get(`/reports/${id}/download/excel`, { responseType: 'blob' }),
}

// Insights
export const insightsApi = {
  getAll: (params?: any) => api.get('/insights', { params }),
  getSummary: () => api.get('/insights/summary'),
  generate: (data: any) => api.post('/insights/generate', data),
  getPredictions: (channelId: number, days?: number) =>
    api.get(`/insights/predictions?channel_id=${channelId}&days=${days || 30}`),
  dismiss: (id: number) => api.delete(`/insights/${id}`),
}

export default api
