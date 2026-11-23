import { format } from 'date-fns'
import { ru } from 'date-fns/locale'
import { Link } from 'react-router-dom'
import type { CalendarDay } from '../api/types'
import { useDemo } from '../auth/DemoContext'
import { formatTimeRu, statusChipClass, STATUS_LABEL } from '../utils/format'
import { EmptyState } from './EmptyState'
import { HoldChip } from './HoldChip'
import { WarningBanner } from './WarningBanner'

interface DaySheetProps {
  date: Date
  day: CalendarDay | undefined
  onClose: () => void
  variant: 'sheet' | 'panel'
}

export function DaySheet({ date, day, onClose, variant }: DaySheetProps) {
  const { readonly, openCta } = useDemo()
  const events = day?.events ?? []
  const active = events.filter((e) => e.status !== 'cancelled')
  const guests =
    day?.guests_total ?? active.reduce((sum, e) => sum + (Number(e.guests) || 0), 0)
  const title = format(date, 'dd.MM.yyyy, EEEE', { locale: ru })
  const warnings = day?.warnings ?? []

  const addAction = readonly ? (
    <button type="button" className="btn btn-primary" onClick={openCta}>
      Запросить свою копию
    </button>
  ) : (
    <Link className="btn btn-primary" to={`/events/new?date=${format(date, 'yyyy-MM-dd')}`}>
      Добавить событие
    </Link>
  )

  const content = (
    <>
      <div className="day-sheet-header">
        <div>
          <h3>{title}</h3>
          <div style={{ marginTop: 6 }} className="row">
            <span className="chip chip-brass">
              {events.length
                ? `${active.length || events.length} ${
                    (active.length || events.length) === 1 ? 'событие' : 'события'
                  }${guests ? ` · ${guests} гостей` : ''}`
                : 'Свободно'}
            </span>
            {day?.has_conflict ||
            day?.has_density_warning ||
            (day?.warnings && day.warnings.length > 0) ? (
              <span className="chip chip-danger">Плотность</span>
            ) : null}
          </div>
        </div>
        {variant === 'sheet' ? (
          <button type="button" className="btn btn-ghost btn-compact" onClick={onClose} aria-label="Закрыть">
            ✕
          </button>
        ) : null}
      </div>

      <WarningBanner warnings={warnings} />

      {events.length === 0 ? (
        <EmptyState action={addAction}>Нет событий</EmptyState>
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
                {ev.status === 'hold' ? (
                  <HoldChip holdUntil={ev.hold_expires_at} compact />
                ) : (
                  <span className={statusChipClass(ev.status)}>{STATUS_LABEL[ev.status]}</span>
                )}
              </div>
              <div className="meta">
                {ev.client_name}
                {ev.guests != null ? ` · ${ev.guests} гостей` : ''}
              </div>
            </Link>
          ))}
          <div style={{ marginTop: 16 }}>
            {readonly ? (
              <button type="button" className="btn btn-primary" onClick={openCta}>
                Запросить свою копию
              </button>
            ) : (
              <Link className="btn btn-primary" to={`/events/new?date=${format(date, 'yyyy-MM-dd')}`}>
                + Добавить событие
              </Link>
            )}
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
