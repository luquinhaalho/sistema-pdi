import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { api, getAccessToken, setAccessToken, setUnauthorizedHandler } from '../lib/api'
import type { CurrentUser, TokenResponse } from '../types/api'

interface AuthContextValue {
  user: CurrentUser | null
  token: string | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshMe: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null)
  const [user, setUser] = useState<CurrentUser | null>(null)
  const [loading, setLoading] = useState(false)

  const clearSession = useCallback(() => {
    setToken(null)
    setUser(null)
    setAccessToken(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(clearSession)
    return () => setUnauthorizedHandler(null)
  }, [clearSession])

  const refreshMe = useCallback(async () => {
    const { data } = await api.get<CurrentUser>('/auth/me')
    setUser(data)
  }, [])

  const login = useCallback(
    async (email: string, password: string) => {
      setLoading(true)
      try {
        const { data } = await api.post<TokenResponse>('/auth/login', { email, password })
        setAccessToken(data.access_token)
        setToken(data.access_token)
        const me = await api.get<CurrentUser>('/auth/me')
        setUser(me.data)
      } finally {
        setLoading(false)
      }
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      if (getAccessToken()) await api.post('/auth/logout')
    } catch {
      /* descarta token local mesmo se a API falhar */
    } finally {
      clearSession()
    }
  }, [clearSession])

  const value = useMemo(
    () => ({ user, token, loading, login, logout, refreshMe }),
    [user, token, loading, login, logout, refreshMe],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth deve ser usado dentro de AuthProvider')
  return ctx
}
