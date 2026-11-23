import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError, type Client, type Event } from '../api'
import { useAuth } from '../auth/AuthContext'
import { EmptyState } from '../components/EmptyState'
import {
  STATUS_LABEL,
  formatDateTimeRange,
  formatMoney,
  formatPhone,
  statusChipClass,
} from '../utils/format'

export function ClientDetailPage() {
  const { id } = useParams()
  const { isOwner } = useAuth()
  const clientId = Number(id)
  const [client, setClient] = useState<Client | null>(null)
  const [events, setEvents] = useState<Event[]>([])
  const [notes, setNotes] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function load() {
      setError(null)
      try {
        const [c, ev] = await Promise.all([
          api.getClient(clientId),
          api.listEvents({ client: clientId, ordering: '-starts_at' }),
        ])
        if (cancelled) return
        setClient(c)
        setNotes(c.notes || '')
        setEvents(ev.results)
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : 'Не удалось загрузить клиента')
        }
      }
    }
    if (Number.isFinite(clientId)) void load()
    return () => {
      cancelled = true
    }
  }, [clientId])

  async function saveNotes(e: FormEvent) {
    e.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const updated = await api.updateClient(clientId, { notes })
      setClient(updated)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось сохранить')
    } finally {
      setSaving(false)
    }
  }

  if (error && !client) {
    return <div className="banner banner-error">{error}</div>
  }

  if (!client) {
    return <div className="banner banner-info">Загрузка…</div>
  }

  return (
    <div className="stack">
      <Link to="/clients" className="chip">
        ← Клиенты
      </Link>
      <h1 className="page-title">{client.full_name}</h1>
      <div className="panel stack">
        <div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>Телефон</div>
          <div>{formatPhone(client.phone)}</div>
        </div>
        {client.telegram_username ? (
          <div>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>Telegram</div>
            <div>@{client.telegram_username}</div>
          </div>
        ) : null}
        <form className="stack" onSubmit={(e) => void saveNotes(e)}>
          <div className="field">
            <label htmlFor="notes">Заметки</label>
            <textarea id="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          {error ? <div className="banner banner-error">{error}</div> : null}
          <button type="submit" className="btn btn-primary" disabled={saving}>
            Сохранить заметки
          </button>
        </form>
      </div>

      <section className="stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>История событий</h2>
        {events.length === 0 ? (
          <EmptyState>Событий нет</EmptyState>
        ) : (
          <div className="panel">
            {events.map((ev) => (
              <Link key={ev.id} to={`/events/${ev.id}`} className="list-row">
                <div>
                  <div style={{ fontWeight: 500 }}>{ev.title || 'Событие'}</div>
                  <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                    {formatDateTimeRange(ev.starts_at, ev.ends_at)}
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div className={statusChipClass(ev.status)}>
                    {STATUS_LABEL[ev.status]}
                  </div>
                  {isOwner && ev.revenue != null ? (
                    <div className="tabular" style={{ marginTop: 4, fontSize: 'var(--text-sm)' }}>
                      {formatMoney(ev.revenue)}
                    </div>
                  ) : null}
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
