import {
  endOfMonth,
  format,
  startOfMonth,
  subMonths,
} from 'date-fns'
import { useEffect, useMemo, useState } from 'react'
import { api, ApiError, type ExpenseKind, type StatsSummary } from '../api'
import { MetricBlock } from '../components/MetricBlock'
import { EXPENSE_KIND_LABEL, formatMoney } from '../utils/format'

type PeriodPreset = 'month' | 'half' | 'custom'

export function StatsPage() {
  const today = new Date()
  const [preset, setPreset] = useState<PeriodPreset>('month')
  const [from, setFrom] = useState(format(startOfMonth(today), 'yyyy-MM-dd'))
  const [to, setTo] = useState(format(endOfMonth(today), 'yyyy-MM-dd'))
  const [stats, setStats] = useState<StatsSummary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [tick, setTick] = useState(0)

  function applyPreset(next: PeriodPreset) {
    setPreset(next)
    const now = new Date()
    if (next === 'month') {
      setFrom(format(startOfMonth(now), 'yyyy-MM-dd'))
      setTo(format(endOfMonth(now), 'yyyy-MM-dd'))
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

  const avgCheck = useMemo(() => {
    if (!stats || !stats.events_booked) return null
    return stats.revenue_total / stats.events_booked
  }, [stats])

  const occupancyApprox = useMemo(() => {
    if (!stats) return null
    // Proxy: booked days not available here — show booked share of all statuses
    const total = stats.events_booked + stats.events_draft + stats.events_cancelled
    if (!total) return 0
    return Math.round((stats.events_booked / total) * 100)
  }, [stats])

  const kindRows = useMemo(() => {
    const entries = Object.entries(stats?.expenses_by_kind || {}) as [ExpenseKind, number][]
    return entries
      .filter(([, amount]) => amount > 0)
      .sort((a, b) => b[1] - a[1])
  }, [stats])

  const kindMax = kindRows[0]?.[1] || 1

  return (
    <div className="stack">
      <h1 className="page-title">Отчёты</h1>

      <div className="row">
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

      <div className="metric-strip" key={tick}>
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
          value={occupancyApprox == null ? '—' : `${occupancyApprox}%`}
          delta={stats ? `${stats.events_booked} броней` : undefined}
        />
      </div>

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>События за период</h2>
        <div className="row">
          <span className="chip chip-brand">Бронь: {stats?.events_booked ?? '—'}</span>
          <span className="chip">Черновики: {stats?.events_draft ?? '—'}</span>
          <span className="chip chip-cancelled">Отмены: {stats?.events_cancelled ?? '—'}</span>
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
