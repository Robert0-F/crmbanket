import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const links = [
  { to: '/calendar', label: 'Календарь' },
  { to: '/clients', label: 'Клиенты' },
  { to: '/employees', label: 'Сотрудники' },
  { to: '/stats', label: 'Отчёты' },
]

export function AppShell() {
  const { user, logout } = useAuth()

  return (
    <div className="app-shell">
      <header className="app-header">
        <NavLink to="/calendar" className="brand-wordmark">
          Банкет CRM
        </NavLink>
        <nav className="app-nav" aria-label="Основная навигация">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) => (isActive ? 'active' : undefined)}
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
        <div className="row" style={{ gap: 8 }}>
          <span className="chip">{user?.username}</span>
          <button type="button" className="btn btn-ghost" onClick={() => void logout()}>
            Выйти
          </button>
        </div>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}
