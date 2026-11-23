import { endOfMonth, format, startOfMonth, startOfToday } from 'date-fns'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { useDemo } from '../auth/DemoContext'
import { ShareLinkDialog } from '../components/ShareLinkDialog'

/** Manager «Ещё»: профиль, share-link, выход — без финансов. */
export function MorePage() {
  const { user, logout } = useAuth()
  const { readonly, openCta } = useDemo()
  const [shareOpen, setShareOpen] = useState(false)
  const month = startOfMonth(startOfToday())

  return (
    <div className="stack">
      <h1 className="page-title">Ещё</h1>

      <section className="panel stack">
        <div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>Профиль</div>
          <div style={{ fontWeight: 600 }}>{user?.full_name || user?.username}</div>
          <div className="chip chip-brand" style={{ marginTop: 8 }}>
            Менеджер
          </div>
        </div>
      </section>

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: 500 }}>Быстрые действия</h2>
        {readonly ? (
          <button type="button" className="btn btn-primary" onClick={openCta}>
            Запросить свою копию
          </button>
        ) : (
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setShareOpen(true)}>
              Ссылка на свободные даты
            </button>
            <Link className="btn btn-ghost" to={`/events/new?date=${format(startOfToday(), 'yyyy-MM-dd')}`}>
              Создать событие
            </Link>
          </>
        )}
        <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
          Месяц ссылки: {format(month, 'LLLL yyyy')} (
          {format(startOfMonth(month), 'd.MM')}–{format(endOfMonth(month), 'd.MM')})
        </p>
      </section>

      {!readonly ? (
        <button type="button" className="btn btn-danger" onClick={() => void logout()}>
          Выйти
        </button>
      ) : null}

      <ShareLinkDialog month={month} open={shareOpen} onClose={() => setShareOpen(false)} />
    </div>
  )
}
