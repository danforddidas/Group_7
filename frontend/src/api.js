import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

const api = axios.create({ baseURL: API_URL })

// ---- send the access token with every request ----
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ---- if the token expired (401), refresh it once and try again ----
let refreshing = null

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    const url = original?.url || ''
    const isAuthCall = url.includes('auth/login') || url.includes('auth/refresh')

    if (error.response?.status === 401 && !original._retry && !isAuthCall) {
      const refresh = localStorage.getItem('refresh')
      if (refresh) {
        original._retry = true
        try {
          refreshing =
            refreshing ||
            axios.post(`${API_URL}/auth/refresh/`, { refresh }).finally(() => {
              refreshing = null
            })
          const { data } = await refreshing
          localStorage.setItem('access', data.access)
          if (data.refresh) localStorage.setItem('refresh', data.refresh)
          original.headers.Authorization = `Bearer ${data.access}`
          return api(original)
        } catch {
          localStorage.removeItem('access')
          localStorage.removeItem('refresh')
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(error)
  }
)

// Django (DEBUG on) answers a crash with an HTML page. Pull the error name and message out of it.
function serverErrorText(html) {
  const clean = (t) => t
    .replace(/<[^>]*>/g, '')
    .replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ').trim()
  const title = html.match(/<title>([\s\S]*?)<\/title>/i)
  const detail = html.match(/<pre class="exception_value">([\s\S]*?)<\/pre>/i)
  const parts = [title && clean(title[1]), detail && clean(detail[1])].filter(Boolean)
  return parts.length ? `Server error: ${parts.join(' - ')}` : 'Server error. Check the Django terminal.'
}

// Turns a Django error answer into a list of readable lines
export function errorLines(err) {
  const data = err?.response?.data
  if (!err?.response) return ['Cannot reach the server. Is Django running on port 8000?']
  if (!data) return ['Something went wrong.']
  if (typeof data === 'string') return [serverErrorText(data)]
  const lines = []
  for (const [key, value] of Object.entries(data)) {
    const text = Array.isArray(value) ? value.join(' ') : String(value)
    lines.push(key === 'detail' || key === 'non_field_errors' ? text : `${key}: ${text}`)
  }
  return lines.length ? lines : ['Something went wrong.']
}

export default api