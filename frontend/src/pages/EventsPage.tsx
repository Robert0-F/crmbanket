import { format, startOfToday } from 'date-fns'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError, type Event, type EventStatus } from '../api'
import { useDemo } from '../auth/DemoContext'
import { EmptyState } from '../components/EmptyState'
import { HoldChip } from '../components/HoldChip'
import { formatDateTimeRange, statusChipClass, STATUS_LABEL } from '../utils/format'

const FILTERS: { value: EventStatus | ''; label: string }[] = [
  { value: '', label: 'Все' },
  { value: 'hold', label: 'Бронь' },
  { value: 'booked', label: 'Подтверждено' },
  { value: 'draft', label: 'Черновик' },
  { value: 'cancelled', label: 'Отменено' },
]

export function EventsPage() {
  const { readonly, openCta } = useDemo()
  const [status, setStatus] = useState<EventStatus | ''>('')
  const [events, setEvents] = useState<Event[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoading(true)
      setError(null)
      try {
        const page = await api.listEvents({
          status: status || undefined,
          ordering: 'starts_at',
          page: 1,
        })
        if (!cancelled) setEvents(page.results)
      } catch (err) {
        if (!cancelled) {
          setEvents([])
          setError(err instanceof ApiError ? err.message : 'Не удалось загрузить события')
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [status])

  return (
    <div className="stack">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h1 className="page-title" style={{ margin: 0 }}>
          События
        </h1>
        {readonly ? (
          <button type="button" className="btn btn-primary" onClick={openCta}>
            Запросить свою копию
          </button>
        ) : (
          <Link
            className="btn btn-primary"
            to={`/events/new?date=${format(startOfToday(), 'yyyy-MM-dd')}`}
          >
            Создать
          </Link>
        )}
      </div>

      <div className="row">
        {FILTERS.map((f) => (
          <button
            key={f.value || 'all'}
            type="button"
            className={`btn btn-compact ${status === f.value ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => setStatus(f.value)}
          >
            {f.label}
          </button>
        ))}
      </div>

      {error ? <div className="banner banner-error">{error}</div> : null}
      {loading ? <div className="banner banner-info">Загрузка…</div> : null}

      {!loading && events.length === 0 ? (
        <EmptyState
          action={
            readonly ? (
              <button type="button" className="btn btn-primary" onClick={openCta}>
                Запросить свою копию
              </button>
            ) : (
              <Link
                className="btn btn-primary"
                to={`/events/new?date=${format(startOfToday(), 'yyyy-MM-dd')}`}
              >
                Добавить событие
              </Link>
            )
          }
        >
          Нет событий
        </EmptyState>
      ) : (
        <div className="panel" style={{ paddingTop: 4, paddingBottom: 4 }}>
          {events.map((ev) => (
            <Link key={ev.id} to={`/events/${ev.id}`} className="list-row">
              <div>
                <div style={{ fontWeight: 500 }}>{ev.title || 'Событие'}</div>
                <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                  {formatDateTimeRange(ev.starts_at, ev.ends_at)} · {ev.client_detail?.full_name}
                </div>
              </div>
              {ev.status === 'hold' ? (
                <HoldChip holdUntil={ev.hold_expires_at} />
              ) : (
                <span className={statusChipClass(ev.status)}>{STATUS_LABEL[ev.status]}</span>
              )}
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
