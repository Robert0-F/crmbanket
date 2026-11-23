import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { api, ApiError, getToken, setToken, type UserBrief, type UserRole } from '../api'
import { useDemo } from './DemoContext'

interface AuthState {
  user: UserBrief | null
  role: UserRole | null
  isOwner: boolean
  isManager: boolean
  loading: boolean
  login: (username: string, password: string) => Promise<UserBrief>
  logout: () => Promise<void>
  applyDemoUser: (user: UserBrief) => void
}

const AuthContext = createContext<AuthState | null>(null)

function normalizeRole(raw: unknown): UserRole {
  if (raw === 'manager') return 'manager'
  // owner / admin / staff → owner shell
  return 'owner'
}

function withRole(user: UserBrief, roleHint?: UserRole | string | null): UserBrief {
  const role = normalizeRole(roleHint ?? user.role)
  return { ...user, role }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserBrief | null>(null)
  const [loading, setLoading] = useState(true)
  const { clearDemo, mode: demoMode } = useDemo()

  useEffect(() => {
    let cancelled = false
    async function boot() {
      if (!getToken()) {
        if (!cancelled) setLoading(false)
        return
      }
      try {
        const me = await api.me()
        if (!cancelled) setUser(withRole(me))
      } catch {
        setToken(null)
        if (!cancelled) setUser(null)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void boot()
    return () => {
      cancelled = true
    }
  }, [])

  const applyDemoUser = useCallback((next: UserBrief) => {
    setUser(withRole(next))
    setLoading(false)
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    clearDemo()
    const res = await api.login(username, password)
    setToken(res.token)
    const next = withRole(res.user, res.role ?? res.user.role)
    setUser(next)
    return next
  }, [clearDemo])

  const logout = useCallback(async () => {
    const skipServerLogout = demoMode === 'showcase'
    try {
      if (!skipServerLogout) await api.logout()
    } catch (err) {
      if (!(err instanceof ApiError && err.status === 0)) {
        /* ignore offline logout */
      }
    } finally {
      setToken(null)
      clearDemo()
      setUser(null)
    }
  }, [clearDemo, demoMode])

  const role = user?.role ?? null
  const value = useMemo(
    () => ({
      user,
      role,
      isOwner: role === 'owner',
      isManager: role === 'manager',
      loading,
      login,
      logout,
      applyDemoUser,
    }),
    [user, role, loading, login, logout, applyDemoUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth outside AuthProvider')
  return ctx
}
