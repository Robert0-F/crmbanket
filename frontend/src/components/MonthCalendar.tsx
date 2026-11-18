import {
  addMonths,
  eachDayOfInterval,
  endOfMonth,
  endOfWeek,
  format,
  isSameDay,
  isSameMonth,
  isToday,
  parseISO,
  startOfMonth,
  startOfWeek,
} from 'date-fns'
import { ru } from 'date-fns/locale'
import type { CalendarDay } from '../api/types'

const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

interface MonthCalendarProps {
  month: Date
  days: CalendarDay[]
  selected: Date | null
  onMonthChange: (date: Date) => void
  onSelectDay: (date: Date) => void
  monthKey: string
}

export function MonthCalendar({
  month,
  days,
  selected,
  onMonthChange,
  onSelectDay,
  monthKey,
}: MonthCalendarProps) {
  const byDate = new Map(days.map((d) => [d.date, d]))
  const start = startOfWeek(startOfMonth(month), { weekStartsOn: 1 })
  const end = endOfWeek(endOfMonth(month), { weekStartsOn: 1 })
  const cells = eachDayOfInterval({ start, end })

  return (
    <section className="panel" aria-label="Календарь">
      <div className="calendar-header">
        <button
          type="button"
          className="btn btn-ghost"
          aria-label="Предыдущий месяц"
          onClick={() => onMonthChange(addMonths(month, -1))}
        >
          ←
        </button>
        <h2>{format(month, 'LLLL yyyy', { locale: ru })}</h2>
        <button
          type="button"
          className="btn btn-ghost"
          aria-label="Следующий месяц"
          onClick={() => onMonthChange(addMonths(month, 1))}
        >
          →
        </button>
      </div>

      <div className="calendar-weekdays">
        {WEEKDAYS.map((d) => (
          <span key={d}>{d}</span>
        ))}
      </div>

      <div className="calendar-grid" key={monthKey}>
        {cells.map((day, index) => {
          const key = format(day, 'yyyy-MM-dd')
          const data = byDate.get(key)
          const events = data?.events ?? []
          const booked = events.filter((e) => e.status === 'booked')
          const cancelledOnly =
            events.length > 0 && events.every((e) => e.status === 'cancelled')
          const busyCount = booked.length
          const busyClass =
            busyCount >= 2 ? 'busy-full' : busyCount === 1 ? 'busy' : data?.busy ? 'busy-soft' : ''

          const classes = [
            'day-cell',
            !isSameMonth(day, month) ? 'outside' : '',
            isToday(day) ? 'today' : '',
            selected && isSameDay(day, selected) ? 'selected' : '',
            busyClass,
            cancelledOnly ? 'has-cancelled-only' : '',
          ]
            .filter(Boolean)
            .join(' ')

          return (
            <button
              key={key}
              type="button"
              className={classes}
              style={{ animationDelay: `${Math.min(index, 20) * 12}ms` }}
              onClick={() => onSelectDay(day)}
              aria-pressed={!!(selected && isSameDay(day, selected))}
              aria-label={`${format(day, 'd MMMM', { locale: ru })}${
                busyCount ? `, ${busyCount} бронь` : cancelledOnly ? ', отменённые' : ''
              }`}
            >
              <span className="num">{format(day, 'd')}</span>
              {(busyCount > 0 || cancelledOnly) && <span className="dot" aria-hidden />}
            </button>
          )
        })}
      </div>
    </section>
  )
}

export function getDayData(days: CalendarDay[], date: Date): CalendarDay | undefined {
  return days.find((d) => d.date === format(date, 'yyyy-MM-dd'))
}

export function parseDay(dateStr: string): Date {
  return parseISO(dateStr)
}
