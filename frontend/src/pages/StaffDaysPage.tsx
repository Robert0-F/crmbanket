import {
  addMonths,
  eachDayOfInterval,
  endOfMonth,
  endOfWeek,
  format,
  isSameMonth,
  isToday,
  startOfMonth,
  startOfWeek,
} from 'date-fns'
import { ru } from 'date-fns/locale'
import { useEffect, useMemo, useState } from 'react'
import {
  api,
  ApiError,
  type EmployeeRole,
  type StaffDaysEmployeeDetail,
  type StaffDaysOverviewDay,
  type StaffDaysRow,
} from '../api'
import { EmptyState } from '../components/EmptyState'
import { EMPLOYEE_ROLE_LABEL, EMPLOYEE_ROLES, formatDateRu, formatMoney } from '../utils/format'

const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

type ViewMode = 'overview' | 'employee'

function money(value: number | string | null | undefined): number {
  if (value == null) return 0
  const n = typeof value === 'number' ? value : Number(value)
  return Number.isFinite(n) ? n : 0
}

export function StaffDaysPage() {
  const [month, setMonth] = useState(() => startOfMonth(new Date()))
  const [role, setRole] = useState<EmployeeRole | ''>('')
  const [mode, setMode] = useState<ViewMode>('overview')
  const [rows, setRows] = useState<StaffDaysRow[]>([])
  const [overview, setOverview] = useState<StaffDaysOverviewDay[]>([])
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<number | null>(null)
  const [employeeDetail, setEmployeeDetail] = useState<StaffDaysEmployeeDetail | null>(null)
  const [selectedDay, setSelectedDay] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const from = format(startOfMonth(month), 'yyyy-MM-dd')
  const to = format(endOfMonth(month), 'yyyy-MM-dd')
  const monthKey = format(month, 'yyyy-MM')

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoading(true)
      setError(null)
      try {
        const [list, days] = await Promise.all([
          api.staffDays({ from, to, role }),
          api.staffDaysOverview({ from, to, role }),
        ])
        if (cancelled) return
        setRows(list)
        setOverview(days)
        if (selectedEmployeeId && !list.some((r) => r.employee_id === selectedEmployeeId)) {
          setSelectedEmployeeId(null)
          setMode('overview')
          setEmployeeDetail(null)
        }
      } catch (err) {
        if (!cancelled) {
          setRows([])
          setOverview([])
          setError(err instanceof ApiError ? err.message : 'Не удалось загрузить отчёт')
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [from, to, role, selectedEmployeeId])

  useEffect(() => {
    if (mode !== 'employee' || selectedEmployeeId == null) {
      setEmployeeDetail(null)
      return
    }
    let cancelled = false
    async function loadDetail() {
      try {
        const detail = await api.staffDaysEmployee(selectedEmployeeId!, { from, to })
        if (!cancelled) setEmployeeDetail(detail)
      } catch (err) {
        if (!cancelled) {
          setEmployeeDetail(null)
          setError(err instanceof ApiError ? err.message : 'Не удалось загрузить сотрудника')
        }
      }
    }
    void loadDetail()
    return () => {
      cancelled = true
    }
  }, [mode, selectedEmployeeId, from, to])

  const overviewByDate = useMemo(() => {
    return new Map(overview.map((d) => [d.date, d]))
  }, [overview])

  const employeeWorkDates = useMemo(() => {
    if (!employeeDetail) return new Map<string, number>()
    return new Map(employeeDetail.dates.map((d) => [d.date, money(d.amount)]))
  }, [employeeDetail])

  const selectedOverviewDay = selectedDay ? overviewByDate.get(selectedDay) : undefined

  const cells = useMemo(() => {
    const start = startOfWeek(startOfMonth(month), { weekStartsOn: 1 })
    const end = endOfWeek(endOfMonth(month), { weekStartsOn: 1 })
    return eachDayOfInterval({ start, end })
  }, [month])

  function openEmployee(id: number) {
    setSelectedEmployeeId(id)
    setMode('employee')
    setSelectedDay(null)
  }

  function backToOverview() {
    setMode('overview')
    setSelectedEmployeeId(null)
    setEmployeeDetail(null)
  }

  return (
    <div className="stack">
      <h1 className="page-title">Дни работы</h1>
      <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
        Уникальные календарные даты с выплатой сотруднику на событии (не отменённом). Europe/Moscow,
        дата старта события.
      </p>

      <div className="form-grid two panel" style={{ padding: 'var(--space-3)' }}>
        <div className="field">
          <label htmlFor="sd-role">Роль</label>
          <select
            id="sd-role"
            value={role}
            onChange={(e) => setRole(e.target.value as EmployeeRole | '')}
          >
            <option value="">Все</option>
            {EMPLOYEE_ROLES.map((r) => (
              <option key={r} value={r}>
                {EMPLOYEE_ROLE_LABEL[r]}
              </option>
            ))}
          </select>
        </div>
        <div className="field" style={{ justifyContent: 'flex-end' }}>
          {mode === 'employee' ? (
            <button type="button" className="btn btn-ghost" onClick={backToOverview}>
              ← Обзор месяца
            </button>
          ) : (
            <span style={{ color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
              Клик по дню — кто вышел и сколько
            </span>
          )}
        </div>
      </div>

      {error ? <div className="banner banner-error">{error}</div> : null}
      {loading ? <div className="banner banner-info">Считаем…</div> : null}

      <div className="workspace-split">
        <section className="panel calendar-panel calendar-dense" aria-label="Календарь смен">
          <div className="calendar-header">
            <button
              type="button"
              className="btn btn-ghost btn-compact"
              aria-label="Предыдущий месяц"
              onClick={() => {
                setMonth((m) => startOfMonth(addMonths(m, -1)))
                setSelectedDay(null)
              }}
            >
              ←
            </button>
            <h2>{format(month, 'LLLL yyyy', { locale: ru })}</h2>
            <button
              type="button"
              className="btn btn-ghost btn-compact"
              aria-label="Следующий месяц"
              onClick={() => {
                setMonth((m) => startOfMonth(addMonths(m, 1)))
                setSelectedDay(null)
              }}
            >
              →
            </button>
          </div>

          {mode === 'employee' && employeeDetail ? (
            <div className="calendar-toolbar row" style={{ justifyContent: 'space-between' }}>
              <strong>{employeeDetail.name}</strong>
              <span className="chip chip-brand">
                {employeeDetail.days_count} дн. · {formatMoney(money(employeeDetail.earnings_total))}
              </span>
            </div>
          ) : null}

          <div className="calendar-weekdays">
            {WEEKDAYS.map((d) => (
              <span key={d}>{d}</span>
            ))}
          </div>

          <div className="calendar-grid" key={`${monthKey}-${mode}-${selectedEmployeeId ?? 'all'}`}>
            {cells.map((day, index) => {
              const key = format(day, 'yyyy-MM-dd')
              const inMonth = isSameMonth(day, month)
              if (mode === 'employee') {
                const amount = employeeWorkDates.get(key)
                const worked = amount != null
                return (
                  <button
                    key={key}
                    type="button"
                    className={[
                      'day-cell',
                      !inMonth ? 'outside' : '',
                      isToday(day) ? 'today' : '',
                      worked ? 'busy' : '',
                    ]
                      .filter(Boolean)
                      .join(' ')}
                    style={{ animationDelay: `${Math.min(index, 20) * 12}ms` }}
                    disabled={!worked}
                    aria-label={`${formatDateRu(key)}${worked ? `, смена ${formatMoney(amount)}` : ''}`}
                  >
                    <span className="num">{format(day, 'd')}</span>
                    {worked ? <span className="dot" aria-hidden /> : null}
                  </button>
                )
              }

              const dayData = overviewByDate.get(key)
              const count = dayData?.staff_count ?? 0
              const selected = selectedDay === key
              return (
                <button
                  key={key}
                  type="button"
                  className={[
                    'day-cell',
                    !inMonth ? 'outside' : '',
                    isToday(day) ? 'today' : '',
                    selected ? 'selected' : '',
                    count >= 2 ? 'busy-full' : count === 1 ? 'busy' : '',
                  ]
                    .filter(Boolean)
                    .join(' ')}
                  style={{ animationDelay: `${Math.min(index, 20) * 12}ms` }}
                  onClick={() => setSelectedDay(key)}
                  aria-pressed={selected}
                  aria-label={`${formatDateRu(key)}${count ? `, ${count} на смене` : ''}`}
                >
                  <span className="num">{format(day, 'd')}</span>
                  {count > 0 ? (
                    <span className="staff-count-badge" aria-hidden>
                      {count}
                    </span>
                  ) : null}
                </button>
              )
            })}
          </div>
        </section>

        <aside className="day-sheet-desktop stack">
          {mode === 'employee' && employeeDetail ? (
            <>
              <h3 style={{ margin: 0 }}>{employeeDetail.name}</h3>
              <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
                {EMPLOYEE_ROLE_LABEL[employeeDetail.role] || employeeDetail.role} · за{' '}
                {format(month, 'LLLL yyyy', { locale: ru })}
              </p>
              <div className="row">
                <span className="chip">{employeeDetail.days_count} дн.</span>
                <span className="chip chip-brand">
                  {formatMoney(money(employeeDetail.earnings_total))}
                </span>
              </div>
              {employeeDetail.dates.length === 0 ? (
                <EmptyState>Нет смен за период</EmptyState>
              ) : (
                <ul className="staff-day-list">
                  {employeeDetail.dates.map((d) => (
                    <li key={d.date}>
                      <span>{formatDateRu(d.date)}</span>
                      <strong className="tabular">{formatMoney(money(d.amount))}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </>
          ) : selectedOverviewDay ? (
            <>
              <h3 style={{ margin: 0 }}>{formatDateRu(selectedOverviewDay.date)}</h3>
              <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
                {selectedOverviewDay.staff_count} на смене ·{' '}
                {formatMoney(money(selectedOverviewDay.earnings_total))}
              </p>
              <ul className="staff-day-list">
                {selectedOverviewDay.staff.map((s) => (
                  <li key={s.employee_id}>
                    <button
                      type="button"
                      className="btn btn-ghost btn-compact"
                      onClick={() => openEmployee(s.employee_id)}
                    >
                      {s.name}
                    </button>
                    <strong className="tabular">{formatMoney(money(s.amount))}</strong>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p style={{ color: 'var(--color-ink-muted)', margin: 0 }}>
              Выберите день, чтобы увидеть кто вышел и сколько получил
            </p>
          )}
        </aside>
      </div>

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Сотрудники за месяц</h2>
        {!loading && rows.length === 0 ? (
          <EmptyState>Нет смен за период</EmptyState>
        ) : (
          <div className="report-table-wrap">
            <table className="report-table">
              <thead>
                <tr>
                  <th>Сотрудник</th>
                  <th>Роль</th>
                  <th className="tabular">Дни</th>
                  <th className="tabular">Выплаты</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.employee_id}>
                    <td>
                      <button
                        type="button"
                        className="btn btn-ghost btn-compact"
                        onClick={() => openEmployee(row.employee_id)}
                      >
                        {row.name}
                      </button>
                    </td>
                    <td>{EMPLOYEE_ROLE_LABEL[row.role] || row.role}</td>
                    <td className="tabular">{row.days_count}</td>
                    <td className="tabular">{formatMoney(money(row.earnings_total))}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
