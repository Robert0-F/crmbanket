import {
  endOfMonth,
  format,
  startOfMonth,
  startOfToday,
} from 'date-fns'
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError, type CalendarDay, type StatsSummary } from '../api'
import { useAuth } from '../auth/AuthContext'
import { useDemo } from '../auth/DemoContext'
import { DaySheet } from '../components/DaySheet'
import { MetricBlock } from '../components/MetricBlock'
import { MonthCalendar, getDayData } from '../components/MonthCalendar'
import { ShareLinkDialog } from '../components/ShareLinkDialog'
import { formatMoney } from '../utils/format'

export function CalendarPage() {
  const { isOwner } = useAuth()
  const { readonly, openCta } = useDemo()
  const [month, setMonth] = useState(() => startOfMonth(startOfToday()))
  const [days, setDays] = useState<CalendarDay[]>([])
  const [stats, setStats] = useState<StatsSummary | null>(null)
  const [selected, setSelected] = useState<Date | null>(startOfToday())
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [shareOpen, setShareOpen] = useState(false)

  const from = format(startOfMonth(month), 'yyyy-MM-dd')
  const to = format(endOfMonth(month), 'yyyy-MM-dd')
  const monthKey = format(month, 'yyyy-MM')

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoading(true)
      setError(null)
      try {
        const cal = await api.calendar(from, to)
        if (cancelled) return
        setDays(cal.days)

        if (isOwner) {
          try {
            const summary = await api.statsSummary(from, to)
            if (!cancelled) setStats(summary)
          } catch {
            if (!cancelled) setStats(null)
          }
        } else {
          setStats(null)
        }
      } catch (err) {
        if (cancelled) return
        setDays([])
        setStats(null)
        setError(err instanceof ApiError ? err.message : 'Не удалось загрузить календарь')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [from, to, isOwner])

  const selectedDay = useMemo(
    () => (selected ? getDayData(days, selected) : undefined),
    [days, selected],
  )

  const occupancy = useMemo(() => {
    if (!stats) return null
    const daysInMonth = endOfMonth(month).getDate()
    const busyDays = days.filter((d) => d.busy).length
    return Math.round((busyDays / daysInMonth) * 100)
  }, [days, month, stats])

  const avgCheck = useMemo(() => {
    if (!stats || !stats.events_booked) return null
    return stats.revenue_total / stats.events_booked
  }, [stats])

  const shareButton = readonly ? null : (
    <button type="button" className="btn btn-ghost btn-compact" onClick={() => setShareOpen(true)}>
      Ссылка на свободные
    </button>
  )

  return (
    <div className={`stack calendar-page${isOwner ? '' : ' calendar-page-manager'}`}>
      {error ? <div className="banner banner-error">{error}</div> : null}
      {loading ? <div className="banner banner-info">Обновляем месяц…</div> : null}

      {isOwner ? (
        <div className="metric-strip metric-strip-air" key={monthKey + '-metrics'}>
          <MetricBlock label="Выручка" value={formatMoney(stats?.revenue_total)} />
          <MetricBlock label="Расходы" value={formatMoney(stats?.expenses_total)} />
          <MetricBlock
            label="Средний чек"
            value={formatMoney(avgCheck)}
            delta="за открытый месяц"
          />
          <MetricBlock
            label="Загрузка"
            value={occupancy == null ? '—' : `${occupancy}%`}
            delta={stats ? `${stats.events_booked} подтв.` : undefined}
          />
        </div>
      ) : (
        <div className="manager-calendar-cta row">
          {readonly ? (
            <button type="button" className="btn btn-primary" onClick={openCta}>
              Запросить свою копию
            </button>
          ) : (
            <Link
              className="btn btn-primary"
              to={`/events/new?date=${format(selected ?? startOfToday(), 'yyyy-MM-dd')}`}
            >
              Создать
            </Link>
          )}
          {!readonly ? shareButton : null}
        </div>
      )}

      <div className="workspace-split">
        <MonthCalendar
          month={month}
          days={days}
          selected={selected}
          onMonthChange={(d) => {
            setMonth(startOfMonth(d))
            setSelected(null)
          }}
          onSelectDay={setSelected}
          monthKey={monthKey}
          headerExtra={isOwner ? shareButton : null}
        />

        {selected ? (
          <>
            <DaySheet
              date={selected}
              day={selectedDay}
              onClose={() => setSelected(null)}
              variant="panel"
            />
            <DaySheet
              date={selected}
              day={selectedDay}
              onClose={() => setSelected(null)}
              variant="sheet"
            />
          </>
        ) : (
          <aside className="day-sheet-desktop">
            <p style={{ color: 'var(--color-ink-muted)', margin: 0 }}>Выберите день</p>
          </aside>
        )}
      </div>

      <ShareLinkDialog month={month} open={shareOpen} onClose={() => setShareOpen(false)} />
    </div>
  )
}
