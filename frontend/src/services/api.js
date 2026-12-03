import axios from 'axios'

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
const API_BASE_URL = rawBaseUrl.replace(/\/+$/, '').replace(/\/api$/i, '')

export const TOKEN_STORAGE_KEY = 'arth_pm_token'
export const USER_STORAGE_KEY = 'arth_pm_user'

let onUnauthorizedHandler = null

export function setUnauthorizedHandler(handler) {
  onUnauthorizedHandler = handler
}

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const requestUrl = error?.config?.url || ''
    const isAuthEndpoint =
      requestUrl.includes('/api/auth/login') || requestUrl.includes('/api/auth/register')

    if (status === 401 && !isAuthEndpoint) {
      localStorage.removeItem(TOKEN_STORAGE_KEY)
      localStorage.removeItem(USER_STORAGE_KEY)
      if (typeof onUnauthorizedHandler === 'function') {
        onUnauthorizedHandler()
      } else if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

export default api
