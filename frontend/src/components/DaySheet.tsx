import { format } from 'date-fns'
import { ru } from 'date-fns/locale'
import { Link } from 'react-router-dom'
import type { CalendarDay } from '../api/types'
import { formatTimeRu, STATUS_LABEL } from '../utils/format'
import { EmptyState } from './EmptyState'

interface DaySheetProps {
  date: Date
  day: CalendarDay | undefined
  onClose: () => void
  variant: 'sheet' | 'panel'
}

export function DaySheet({ date, day, onClose, variant }: DaySheetProps) {
  const events = day?.events ?? []
  const bookedGuestsHint = events.filter((e) => e.status === 'booked').length
  const title = format(date, 'd MMMM, EEEE', { locale: ru })

  const content = (
    <>
      <div className="day-sheet-header">
        <div>
          <h3>{title}</h3>
          <div style={{ marginTop: 6 }}>
            <span className="chip chip-brass">
              {events.length
                ? `${events.length} ${events.length === 1 ? 'событие' : 'события'}${
                    bookedGuestsHint ? ` · броней ${bookedGuestsHint}` : ''
                  }`
                : 'Свободно'}
            </span>
          </div>
        </div>
        {variant === 'sheet' ? (
          <button type="button" className="btn btn-ghost" onClick={onClose} aria-label="Закрыть">
            ✕
          </button>
        ) : null}
      </div>

      {events.length === 0 ? (
        <EmptyState
          action={
            <Link className="btn btn-primary" to={`/events/new?date=${format(date, 'yyyy-MM-dd')}`}>
              Добавить событие
            </Link>
          }
        >
          Нет событий
        </EmptyState>
      ) : (
        <div>
          {events.map((ev) => (
            <Link
              key={ev.id}
              to={`/events/${ev.id}`}
              className={`event-row${ev.status === 'cancelled' ? ' cancelled' : ''}`}
            >
              <div className="title-line">
                <span>
                  {formatTimeRu(ev.starts_at)}–{formatTimeRu(ev.ends_at)} · {ev.title || 'Событие'}
                </span>
                <span className={`chip${ev.status === 'cancelled' ? ' chip-cancelled' : ev.status === 'booked' ? ' chip-brand' : ''}`}>
                  {STATUS_LABEL[ev.status]}
                </span>
              </div>
              <div className="meta">{ev.client_name}</div>
            </Link>
          ))}
          <div style={{ marginTop: 16 }}>
            <Link className="btn btn-primary" to={`/events/new?date=${format(date, 'yyyy-MM-dd')}`}>
              + Добавить событие
            </Link>
          </div>
        </div>
      )}
    </>
  )

  if (variant === 'panel') {
    return <aside className="day-sheet-desktop">{content}</aside>
  }

  return (
    <>
      <div className="sheet-backdrop" onClick={onClose} aria-hidden />
      <div className="day-sheet" role="dialog" aria-modal="true" aria-label={title}>
        {content}
      </div>
    </>
  )
}
