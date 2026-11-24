import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { useDemo } from '../auth/DemoContext'
import { DemoBanner } from './DemoBanner'

const ownerLinks = [
  { to: '/calendar', label: 'Календарь' },
  { to: '/clients', label: 'Клиенты' },
  { to: '/employees', label: 'Сотрудники' },
  { to: '/stats', label: 'Отчёты' },
  { to: '/staff-days', label: 'Дни работы' },
  { to: '/managers', label: 'Менеджеры' },
]

const managerLinks = [
  { to: '/calendar', label: 'Календарь' },
  { to: '/events', label: 'События' },
  { to: '/clients', label: 'Клиенты' },
  { to: '/more', label: 'Ещё' },
]

export function AppShell() {
  const { user, isOwner, isManager, logout } = useAuth()
  const { mode, openCta } = useDemo()
  const links = isOwner ? ownerLinks : managerLinks

  return (
    <div className={`app-shell${isManager ? ' app-shell-manager' : ' app-shell-owner'}`}>
      <DemoBanner />
      <header className="app-header">
        <NavLink to="/calendar" className="brand-wordmark">
          Банкет CRM
        </NavLink>
        <nav className="app-nav app-nav-desktop" aria-label="Основная навигация">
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
        <div className="row header-actions" style={{ gap: 8 }}>
          <span className="chip chip-brand">
            {mode === 'showcase'
              ? 'Витрина'
              : mode === 'sandbox'
                ? 'Песочница'
                : isOwner
                  ? 'Владелец'
                  : 'Менеджер'}
            {user?.full_name || user?.username ? ` · ${user.full_name || user.username}` : ''}
          </span>
          {mode === 'showcase' ? (
            <button type="button" className="btn btn-ghost btn-compact" onClick={() => openCta()}>
              Запросить ключ
            </button>
          ) : (
            <button type="button" className="btn btn-ghost btn-compact" onClick={() => void logout()}>
              Выйти
            </button>
          )}
        </div>
      </header>

      <main className="app-main">
        <Outlet />
      </main>

      {isManager ? (
        <nav className="bottom-nav" aria-label="Меню менеджера">
          {managerLinks.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) => (isActive ? 'active' : undefined)}
            >
              <span className="bottom-nav-label">{link.label}</span>
            </NavLink>
          ))}
        </nav>
      ) : null}
    </div>
  )
}
