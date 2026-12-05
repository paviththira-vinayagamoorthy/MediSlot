import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { apiRequest, setAccessToken } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [expiresAt, setExpiresAt] = useState(null)

  const logout = () => {
    setAccessToken(null)
    setUser(null)
    setExpiresAt(null)
  }

  const acceptSession = (session) => {
    setAccessToken(session.access_token)
    setUser(session.user)
    setExpiresAt(Date.now() + session.expires_in * 1000)
    return session.user
  }

  const login = async (credentials) => acceptSession(await apiRequest('/api/auth/login', {
    method: 'POST',
    body: credentials,
    auth: false,
  }))

  const register = async (details) => acceptSession(await apiRequest('/api/auth/register', {
    method: 'POST',
    body: details,
    auth: false,
  }))

  useEffect(() => {
    const handleUnauthorized = () => logout()
    window.addEventListener('medislot:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('medislot:unauthorized', handleUnauthorized)
  }, [])

  useEffect(() => {
    if (!expiresAt) return undefined
    const timer = window.setTimeout(logout, Math.max(0, expiresAt - Date.now()))
    return () => window.clearTimeout(timer)
  }, [expiresAt])

  const value = useMemo(() => ({ user, login, register, logout }), [user])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
