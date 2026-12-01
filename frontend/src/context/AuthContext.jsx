import { createContext, useCallback, useEffect, useState } from 'react'
import { authService } from '../services/authService'
import {
  setUnauthorizedHandler,
  TOKEN_STORAGE_KEY,
  USER_STORAGE_KEY,
} from '../services/api'

export const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY))
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem(USER_STORAGE_KEY)
    if (!raw) return null
    try {
      return JSON.parse(raw)
    } catch {
      return null
    }
  })
  const [loading, setLoading] = useState(Boolean(localStorage.getItem(TOKEN_STORAGE_KEY)))

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    localStorage.removeItem(USER_STORAGE_KEY)
    setToken(null)
    setUser(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearSession()
    })
    return () => setUnauthorizedHandler(null)
  }, [clearSession])

  useEffect(() => {
    let active = true
    async function verifyToken() {
      if (!token) {
        setLoading(false)
        return
      }
      try {
        const response = await authService.getMe()
        if (active && response?.data) {
          setUser(response.data)
          localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(response.data))
        }
      } catch {
        if (active) clearSession()
      } finally {
        if (active) setLoading(false)
      }
    }
    verifyToken()
    return () => {
      active = false
    }
  }, [token, clearSession])

  const login = async (email, password) => {
    const response = await authService.login({ email, password })
    const { access_token, user: userData } = response.data
    localStorage.setItem(TOKEN_STORAGE_KEY, access_token)
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(userData))
    setToken(access_token)
    setUser(userData)
    return userData
  }

  const register = async (name, email, password) => {
    const response = await authService.register({ name, email, password })
    return response.data
  }

  const logout = async () => {
    try {
      if (token) {
        await authService.logout()
      }
    } catch {
      // Clear local session regardless of network/token state
    } finally {
      clearSession()
    }
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
