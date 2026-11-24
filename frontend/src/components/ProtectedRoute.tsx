import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { isOwnerOnlyPath } from '../auth/homePath'

export function ProtectedRoute() {
  const { user, loading, isManager } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="login-page">
        <p className="banner banner-info">Загрузка…</p>
      </div>
    )
  }

  if (!user) {
    // Public sales entry: bootstrap showcase session instead of password form.
    return <Navigate to="/demo" replace state={{ from: location.pathname }} />
  }

  if (isManager && isOwnerOnlyPath(location.pathname)) {
    return <Navigate to="/calendar" replace />
  }

  return <Outlet />
}

/** Owner-only nested routes. */
export function OwnerRoute() {
  const { isOwner, loading } = useAuth()

  if (loading) {
    return (
      <div className="login-page">
        <p className="banner banner-info">Загрузка…</p>
      </div>
    )
  }

  if (!isOwner) {
    return <Navigate to="/calendar" replace />
  }

  return <Outlet />
}
