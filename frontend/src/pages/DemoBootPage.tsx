import { useEffect, useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api'
import { useAuth } from '../auth/AuthContext'
import { useDemo } from '../auth/DemoContext'

/** /demo — public read-only showcase, no password. */
export function DemoBootPage() {
  const { applyDemoUser } = useAuth()
  const { enterShowcase } = useDemo()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function boot() {
      try {
        const user = await enterShowcase()
        if (cancelled) return
        applyDemoUser(user)
        navigate('/calendar', { replace: true })
      } catch (err) {
        if (cancelled) return
        setError(err instanceof ApiError ? err.message : 'Не удалось открыть демо')
      }
    }
    void boot()
    return () => {
      cancelled = true
    }
  }, [applyDemoUser, enterShowcase, navigate])

  if (error) {
    return (
      <div className="login-page">
        <div className="login-card stack">
          <h1 className="brand-wordmark">CRMBanket</h1>
          <div className="banner banner-error">{error}</div>
          <a className="btn btn-primary" href="/login">
            Войти как владелец
          </a>
        </div>
      </div>
    )
  }

  return (
    <div className="login-page">
      <p className="banner banner-info">Открываем демо-витрину…</p>
    </div>
  )
}

/** /sandbox/:token — writable ephemeral clone. */
export function SandboxBootPage() {
  const { token } = useParams()
  const { applyDemoUser } = useAuth()
  const { enterSandbox } = useDemo()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!token) return
    let cancelled = false
    async function boot() {
      try {
        const user = await enterSandbox(token!)
        if (cancelled) return
        applyDemoUser(user)
        navigate('/calendar', { replace: true })
      } catch (err) {
        if (cancelled) return
        setError(err instanceof ApiError ? err.message : 'Песочница недоступна')
      }
    }
    void boot()
    return () => {
      cancelled = true
    }
  }, [token, applyDemoUser, enterSandbox, navigate])

  if (!token) return <Navigate to="/demo" replace />

  if (error) {
    return (
      <div className="login-page">
        <div className="login-card stack">
          <h1 className="brand-wordmark">CRMBanket</h1>
          <div className="banner banner-error">{error}</div>
          <a className="btn btn-primary" href="/demo">
            Открыть витрину
          </a>
        </div>
      </div>
    )
  }

  return (
    <div className="login-page">
      <p className="banner banner-info">Подключаем песочницу…</p>
    </div>
  )
}
