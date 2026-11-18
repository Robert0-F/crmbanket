import {
  endOfMonth,
  format,
  startOfMonth,
  startOfToday,
} from 'date-fns'
import { useEffect, useMemo, useState } from 'react'
import { api, ApiError, type CalendarDay, type StatsSummary } from '../api'
import { DaySheet } from '../components/DaySheet'
import { MetricBlock } from '../components/MetricBlock'
import { MonthCalendar, getDayData } from '../components/MonthCalendar'
import { formatMoney } from '../utils/format'

export function CalendarPage() {
  const [month, setMonth] = useState(() => startOfMonth(startOfToday()))
  const [days, setDays] = useState<CalendarDay[]>([])
  const [stats, setStats] = useState<StatsSummary | null>(null)
  const [selected, setSelected] = useState<Date | null>(startOfToday())
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const from = format(startOfMonth(month), 'yyyy-MM-dd')
  const to = format(endOfMonth(month), 'yyyy-MM-dd')
  const monthKey = format(month, 'yyyy-MM')

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoading(true)
      setError(null)
      try {
        const [cal, summary] = await Promise.all([
          api.calendar(from, to),
          api.statsSummary(from, to),
        ])
        if (cancelled) return
        setDays(cal.days)
        setStats(summary)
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
  }, [from, to])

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

  return (
    <div className="stack">
      {error ? <div className="banner banner-error">{error}</div> : null}
      {loading ? <div className="banner banner-info">Обновляем месяц…</div> : null}

      <div className="metric-strip" key={monthKey + '-metrics'}>
        <MetricBlock label="Выручка" value={formatMoney(stats?.revenue_total)} />
        <MetricBlock label="Расходы" value={formatMoney(stats?.expenses_total)} />
        <MetricBlock
          label="Прибыль"
          value={formatMoney(stats?.profit_total)}
          tone={(stats?.profit_total ?? 0) >= 0 ? 'positive' : 'negative'}
        />
        <MetricBlock label="Средний чек" value={formatMoney(avgCheck)} delta="на бронь" />
        <MetricBlock
          label="Загрузка"
          value={occupancy == null ? '—' : `${occupancy}%`}
          delta={stats ? `${stats.events_booked} броней` : undefined}
        />
      </div>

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
    </div>
  )
}
