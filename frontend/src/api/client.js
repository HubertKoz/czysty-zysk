import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1', timeout: 30000 })

export const getCurrentLoc   = (params) => api.get('/location/current', { params })
export const getLocForecast  = (params) => api.get('/location/forecast', { params })
export const getLocHistory   = (params) => api.get('/location/history', { params })
export const getMapSensors   = (params) => api.get('/location/map-sensors', { params })
export const getTimeMachineComparison  = (params) => api.get('/location/time-machine', { params })
export const getWeeklyComparison       = (params) => api.get('/location/weekly-comparison', { params })

// ── Knowledge ──────────────────────────────────────────────────────────────
export const getKnowledgeArticles  = (params) => api.get('/knowledge/articles', { params })
export const getKnowledgeArticle   = (id)     => api.get(`/knowledge/articles/${id}`)
export const getKnowledgeCategories= ()       => api.get('/knowledge/categories')
export const getQuiz               = (id)     => api.get(`/knowledge/quiz/${id}`)
export const submitQuiz            = (id, answers) => api.post(`/knowledge/quiz/${id}/submit`, { answers })
export const askRagAgent           = (query)  => api.get('/knowledge/chat', { params: { query } })

// ── Profile / Gamification ─────────────────────────────────────────────────
export const getProfile     = (sid)        => api.get(`/profile/${sid}`)
export const addCoins       = (sid, data)  => api.post(`/profile/${sid}/add-coins`, data)
export const updateProfile  = (sid, data)  => api.patch(`/profile/${sid}/update`, data)
export const getLeaderboard = (sid)        => api.get(`/profile/${sid}/leaderboard`)
export const getCommunityStats = ()        => api.get('/profile/community/stats')


// ── Enhancement Mode ───────────────────────────────────────────────────────
const _enhanceCache = { data: null, ts: 0 }
const ENHANCE_TTL_MS = 5 * 60 * 1000

export async function getEnhancedMap(params) {
  const now = Date.now()
  if (_enhanceCache.data && now - _enhanceCache.ts < ENHANCE_TTL_MS) {
    return _enhanceCache.data
  }
  const res = await api.get('/enhance/pollution-map', { params, timeout: 15000 })
  _enhanceCache.data = res
  _enhanceCache.ts = now
  return res
}
