import {
  addMonths,
  endOfMonth,
  format,
  parse,
  startOfMonth,
  subMonths,
} from 'date-fns'
import { ru } from 'date-fns/locale'
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import {
  api,
  ApiError,
  isNotFound,
  type ExpenseKind,
  type MonthlyHallRent,
  type StatsSummary,
} from '../api'
import { apiRequest } from '../api/client'
import { useDemo } from '../auth/DemoContext'
import { MetricBlock } from '../components/MetricBlock'
import { MoneyInput } from '../components/MoneyInput'
import { EXPENSE_KIND_LABEL, formatMoney } from '../utils/format'

type PeriodPreset = 'month' | 'half' | 'custom'

function monthLabel(yyyyMm: string): string {
  try {
    const d = parse(`${yyyyMm}-01`, 'yyyy-MM-dd', new Date())
    return format(d, 'LLLL yyyy', { locale: ru })
  } catch {
    return yyyyMm
  }
}

function parseYearMonth(yyyyMm: string): { year: number; month: number } {
  const [y, m] = yyyyMm.split('-').map(Number)
  return { year: y, month: m }
}

function buildMonthOptions(anchor: Date, back = 6, forward = 6): string[] {
  const start = startOfMonth(subMonths(anchor, back))
  const out: string[] = []
  for (let i = 0; i < back + forward + 1; i += 1) {
    out.push(format(addMonths(start, i), 'yyyy-MM'))
  }
  return out
}

export function StatsPage() {
  const { readonly, openCta } = useDemo()
  const [preset, setPreset] = useState<PeriodPreset>('month')
  const [selectedMonth, setSelectedMonth] = useState(() => format(new Date(), 'yyyy-MM'))
  const [from, setFrom] = useState(() => format(startOfMonth(new Date()), 'yyyy-MM-dd'))
  const [to, setTo] = useState(() => format(endOfMonth(new Date()), 'yyyy-MM-dd'))
  const [stats, setStats] = useState<StatsSummary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [tick, setTick] = useState(0)

  const [rentMonth, setRentMonth] = useState(() => format(new Date(), 'yyyy-MM'))
  const [rentAmount, setRentAmount] = useState('')
  const [utilitiesAmount, setUtilitiesAmount] = useState('')
  const [rentRecord, setRentRecord] = useState<MonthlyHallRent | null>(null)
  const [rentReady, setRentReady] = useState(false)
  const [rentInfo, setRentInfo] = useState<string | null>(null)
  const [rentError, setRentError] = useState<string | null>(null)
  const [rentBusy, setRentBusy] = useState(false)

  const monthOptions = useMemo(() => buildMonthOptions(new Date()), [])

  function applyMonth(yyyyMm: string) {
    setSelectedMonth(yyyyMm)
    setPreset('month')
    const d = parse(`${yyyyMm}-01`, 'yyyy-MM-dd', new Date())
    setFrom(format(startOfMonth(d), 'yyyy-MM-dd'))
    setTo(format(endOfMonth(d), 'yyyy-MM-dd'))
    setRentMonth(yyyyMm)
  }

  function applyPreset(next: PeriodPreset) {
    setPreset(next)
    const now = new Date()
    if (next === 'month') {
      applyMonth(format(now, 'yyyy-MM'))
    } else if (next === 'half') {
      setFrom(format(startOfMonth(subMonths(now, 5)), 'yyyy-MM-dd'))
      setTo(format(endOfMonth(now), 'yyyy-MM-dd'))
    }
  }

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoading(true)
      setError(null)
      try {
        const summary = await api.statsSummary(from, to)
        if (cancelled) return
        setStats(summary)
        setTick((t) => t + 1)
      } catch (err) {
        if (!cancelled) {
          setStats(null)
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
  }, [from, to])

  useEffect(() => {
    let cancelled = false
    async function loadRent() {
      setRentError(null)
      setRentInfo(null)
      const { year, month } = parseYearMonth(rentMonth)
      try {
        await apiRequest('/api/hall-rents/', { query: { year, month } })
        if (cancelled) return
        setRentReady(true)
        const record = await api.getHallRent(year, month)
        if (cancelled) return
        setRentRecord(record)
        setRentAmount(record ? String(record.amount) : '')
        setUtilitiesAmount(record ? String(record.utilities_amount ?? 0) : '')
      } catch (err) {
        if (cancelled) return
        if (isNotFound(err)) {
          setRentReady(false)
          setRentRecord(null)
          setRentAmount('')
          setUtilitiesAmount('')
          setRentInfo('Помесячная аренда зала появится после /api/hall-rents/.')
        } else {
          setRentError(err instanceof ApiError ? err.message : 'Не удалось загрузить аренду')
        }
      }
    }
    void loadRent()
    return () => {
      cancelled = true
    }
  }, [rentMonth])

  const avgCheckPerGuest = useMemo(() => {
    if (stats?.avg_check_per_guest != null) return stats.avg_check_per_guest
    if (!stats?.guests_total) return null
    return stats.revenue_total / stats.guests_total
  }, [stats])

  const kindRows = useMemo(() => {
    const entries = Object.entries(stats?.expenses_by_kind || {}) as [ExpenseKind, number][]
    return entries
      .filter(([, amount]) => amount > 0)
      .sort((a, b) => b[1] - a[1])
  }, [stats])

  const kindMax = kindRows[0]?.[1] || 1
  const forecast = stats?.forecast

  async function saveRent(e: FormEvent) {
    e.preventDefault()
    if (readonly) {
      openCta('save')
      return
    }
    const amount = Number(rentAmount.replace(',', '.'))
    const utilities = Number(utilitiesAmount.replace(',', '.') || '0')
    if (!Number.isFinite(amount) || amount < 0) {
      setRentError('Укажите корректную сумму аренды')
      return
    }
    if (!Number.isFinite(utilities) || utilities < 0) {
      setRentError('Укажите корректную сумму коммунальных')
      return
    }
    const { year, month } = parseYearMonth(rentMonth)
    setRentBusy(true)
    setRentError(null)
    try {
      const saved = await api.upsertHallRent({
        year,
        month,
        amount,
        utilities_amount: utilities,
      })
      setRentRecord(saved)
      setRentAmount(String(saved.amount))
      setUtilitiesAmount(String(saved.utilities_amount ?? 0))
      setRentInfo(`Сохранено: ${monthLabel(rentMonth)}`)
      const summary = await api.statsSummary(from, to)
      setStats(summary)
      setTick((t) => t + 1)
    } catch (err) {
      setRentError(
        err instanceof ApiError
          ? isNotFound(err)
            ? 'API помесячной аренды ещё не готов (404).'
            : err.message
          : 'Не удалось сохранить аренду',
      )
    } finally {
      setRentBusy(false)
    }
  }

  return (
    <div className="stack">
      <h1 className="page-title">Отчёты</h1>

      <div className="row reports-period-bar">
        <button
          type="button"
          className={`btn ${preset === 'month' ? 'btn-primary' : 'btn-ghost'}`}
          onClick={() => applyPreset('month')}
        >
          Месяц
        </button>
        <button
          type="button"
          className={`btn ${preset === 'half' ? 'btn-primary' : 'btn-ghost'}`}
          onClick={() => applyPreset('half')}
        >
          Полгода
        </button>
        <button
          type="button"
          className={`btn ${preset === 'custom' ? 'btn-primary' : 'btn-ghost'}`}
          onClick={() => setPreset('custom')}
        >
          Период
        </button>

        {preset === 'month' ? (
          <div className="field reports-month-select">
            <label htmlFor="report-month">Месяц отчёта</label>
            <select
              id="report-month"
              value={selectedMonth}
              onChange={(e) => applyMonth(e.target.value)}
            >
              {monthOptions.map((ym) => (
                <option key={ym} value={ym}>
                  {monthLabel(ym)}
                </option>
              ))}
            </select>
          </div>
        ) : null}
      </div>

      {preset === 'custom' ? (
        <div className="form-grid two panel">
          <div className="field">
            <label htmlFor="from">С</label>
            <input id="from" type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="to">По</label>
            <input id="to" type="date" value={to} onChange={(e) => setTo(e.target.value)} />
          </div>
        </div>
      ) : null}

      {error ? <div className="banner banner-error">{error}</div> : null}
      {loading ? <div className="banner banner-info">Считаем…</div> : null}

      <div className="metric-strip metric-strip-report" key={tick}>
        <MetricBlock label="Выручка" value={formatMoney(stats?.revenue_total)} />
        <MetricBlock label="Расходы" value={formatMoney(stats?.expenses_total)} />
        <MetricBlock label="Персонал" value={formatMoney(stats?.staff_payments_total)} />
        <MetricBlock label="Аренда зала" value={formatMoney(stats?.hall_rent_total)} />
        <MetricBlock label="Коммунальные" value={formatMoney(stats?.utilities_total)} />
        <MetricBlock
          label="Прибыль"
          value={formatMoney(stats?.profit_total)}
          tone={(stats?.profit_total ?? 0) >= 0 ? 'positive' : 'negative'}
        />
        <MetricBlock
          label="Гости"
          value={stats?.guests_total != null ? String(stats.guests_total) : '—'}
          delta="за период"
        />
        <MetricBlock
          label="Средний чек"
          value={formatMoney(avgCheckPerGuest)}
          delta="на человека"
        />
      </div>

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Аренда и коммунальные</h2>
        <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
          Две суммы на календарный месяц — не привязаны к отдельному событию
        </p>
        {rentInfo ? <div className="banner banner-info">{rentInfo}</div> : null}
        {rentError ? <div className="banner banner-error">{rentError}</div> : null}
        <form className="form-grid two" onSubmit={(e) => void saveRent(e)}>
          <div className="field">
            <label htmlFor="rent-month">Месяц</label>
            <select
              id="rent-month"
              value={rentMonth}
              onChange={(e) => setRentMonth(e.target.value)}
            >
              {monthOptions.map((ym) => (
                <option key={ym} value={ym}>
                  {monthLabel(ym)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="rent-amount">Аренда зала</label>
            <MoneyInput
              id="rent-amount"
              value={rentAmount}
              onChange={setRentAmount}
              disabled={!rentReady || readonly}
            />
          </div>
          <div className="field">
            <label htmlFor="utilities-amount">Коммунальные услуги</label>
            <MoneyInput
              id="utilities-amount"
              value={utilitiesAmount}
              onChange={setUtilitiesAmount}
              disabled={!rentReady || readonly}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={rentBusy || (!rentReady && !readonly)}>
            {readonly ? 'Сохранить' : rentRecord ? 'Обновить' : 'Сохранить'}
          </button>
        </form>
        {rentReady && rentRecord ? (
          <span className="chip chip-brass">
            Сейчас: {monthLabel(rentMonth)} · аренда {formatMoney(rentRecord.amount)} · коммунальные{' '}
            {formatMoney(rentRecord.utilities_amount)}
          </span>
        ) : null}
      </section>

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Прогноз</h2>
        <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
          {forecast?.description ||
            'Считаем по суммам уже созданных подтверждённых броней в периоде, плюс аренда и коммунальные.'}
        </p>
        {!forecast ? (
          <div className="banner banner-info">Блок прогноза ещё не пришёл из API.</div>
        ) : (
          <div className="metric-strip metric-strip-report">
            <MetricBlock
              label="Ожидаемая выручка"
              value={formatMoney(forecast.expected_revenue)}
              delta={`${forecast.events_count ?? '—'} броней`}
            />
            <MetricBlock
              label="Расходы по событиям"
              value={formatMoney(forecast.event_expenses)}
              delta="кухня и прочее"
            />
            <MetricBlock label="Выплаты персоналу" value={formatMoney(forecast.staff_payments)} />
            <MetricBlock label="Аренда зала" value={formatMoney(forecast.hall_rent)} />
            <MetricBlock label="Коммунальные" value={formatMoney(forecast.utilities)} />
            <MetricBlock
              label="Чистая прибыль"
              value={formatMoney(forecast.theory_net_profit)}
              tone={(forecast.theory_net_profit ?? 0) >= 0 ? 'positive' : 'negative'}
            />
          </div>
        )}
      </section>

      {stats?.realized || stats?.upcoming ? (
        <section className="panel stack">
          <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Факт и ещё впереди</h2>
          <div className="form-grid two">
            {stats.realized ? (
              <div className="muted-block stack">
                <h3 style={{ margin: 0, fontSize: 'var(--text-md)' }}>Уже прошло</h3>
                <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                  {stats.realized.description ||
                    'События, которые уже прошли, и постоянные расходы за прошедшие месяцы.'}
                </p>
                <div className="row" style={{ flexWrap: 'wrap' }}>
                  <span className="chip">Броней: {stats.realized.events_booked ?? '—'}</span>
                  <span className="chip">Выручка {formatMoney(stats.realized.revenue_total)}</span>
                  <span className="chip">Прибыль {formatMoney(stats.realized.profit_total)}</span>
                </div>
              </div>
            ) : null}
            {stats.upcoming ? (
              <div className="muted-block stack">
                <h3 style={{ margin: 0, fontSize: 'var(--text-md)' }}>Впереди</h3>
                <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                  {stats.upcoming.description ||
                    'Подтверждённые события впереди и постоянные расходы за будущие месяцы.'}
                </p>
                <div className="row" style={{ flexWrap: 'wrap' }}>
                  <span className="chip">Броней: {stats.upcoming.events_booked ?? '—'}</span>
                  <span className="chip">Выручка {formatMoney(stats.upcoming.expected_revenue)}</span>
                  <span className="chip">
                    Прибыль {formatMoney(stats.upcoming.theory_net_profit)}
                  </span>
                </div>
              </div>
            ) : null}
          </div>
        </section>
      ) : null}

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>События за период</h2>
        <div className="row">
          <span className="chip chip-brand">Подтверждено: {stats?.events_booked ?? '—'}</span>
          <span className="chip chip-hold">Бронь: {stats?.events_hold ?? '—'}</span>
          <span className="chip">Черновики: {stats?.events_draft ?? '—'}</span>
          <span className="chip chip-cancelled">Отменено: {stats?.events_cancelled ?? '—'}</span>
        </div>
      </section>

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Структура расходов</h2>
        {kindRows.length === 0 ? (
          <p style={{ margin: 0, color: 'var(--color-ink-muted)' }}>Нет данных</p>
        ) : (
          kindRows.map(([kind, amount]) => (
            <div key={kind}>
              <div className="row" style={{ justifyContent: 'space-between' }}>
                <span>{EXPENSE_KIND_LABEL[kind] || kind}</span>
                <span className="tabular">{formatMoney(amount)}</span>
              </div>
              <div className="progress" aria-hidden>
                <span style={{ width: `${Math.max(8, (amount / kindMax) * 100)}%` }} />
              </div>
            </div>
          ))
        )}
      </section>
    </div>
  )
}
