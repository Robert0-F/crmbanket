import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, ApiError, type Client, type Event, type ExpenseLine, type RevenueMode, type StaffRole } from '../api'
import { ExpenseForm } from '../components/ExpenseForm'
import { formatMoney, formatPhone, STATUS_LABEL } from '../utils/format'

function toLocalInput(iso: string): string {
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function fromLocalInput(value: string): string {
  return new Date(value).toISOString()
}

function defaultSlotForDate(dateStr: string): { starts: string; ends: string } {
  // Architecture default: 18:00–23:00 Moscow; browser local used for input UX
  const starts = `${dateStr}T18:00`
  const ends = `${dateStr}T23:00`
  return { starts, ends }
}

export function EventPage() {
  const { id } = useParams()
  const isNew = id === 'new'
  const eventId = isNew ? null : Number(id)
  const [search] = useSearchParams()
  const navigate = useNavigate()

  const [event, setEvent] = useState<Event | null>(null)
  const [clients, setClients] = useState<Client[]>([])
  const [staffRoles, setStaffRoles] = useState<StaffRole[]>([])
  const [lines, setLines] = useState<ExpenseLine[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const [clientId, setClientId] = useState('')
  const [title, setTitle] = useState('')
  const [startsAt, setStartsAt] = useState('')
  const [endsAt, setEndsAt] = useState('')
  const [status, setStatus] = useState<'draft' | 'booked' | 'cancelled'>('draft')
  const [guests, setGuests] = useState('')
  const [avgCheck, setAvgCheck] = useState('')
  const [banquetTotal, setBanquetTotal] = useState('')
  const [revenueMode, setRevenueMode] = useState<RevenueMode>('avg_check')
  const [notes, setNotes] = useState('')

  useEffect(() => {
    let cancelled = false
    async function load() {
      setError(null)
      try {
        const [clientPage, roles] = await Promise.all([
          api.listClients({ ordering: 'full_name', page: 1 }),
          api.staffRoles().catch(() => [] as StaffRole[]),
        ])
        if (cancelled) return
        setClients(clientPage.results)
        setStaffRoles(roles)

        if (isNew) {
          const date = search.get('date') || new Date().toISOString().slice(0, 10)
          const slot = defaultSlotForDate(date)
          setStartsAt(slot.starts)
          setEndsAt(slot.ends)
          return
        }

        if (!eventId) return
        const ev = await api.getEvent(eventId)
        if (cancelled) return
        setEvent(ev)
        setClientId(String(ev.client))
        setTitle(ev.title || '')
        setStartsAt(toLocalInput(ev.starts_at))
        setEndsAt(toLocalInput(ev.ends_at))
        setStatus(ev.status)
        setGuests(ev.guests != null ? String(ev.guests) : '')
        setAvgCheck(ev.avg_check != null ? String(ev.avg_check) : '')
        setBanquetTotal(ev.banquet_total != null ? String(ev.banquet_total) : '')
        setRevenueMode(ev.revenue_mode)
        setNotes(ev.notes || '')
        setLines(ev.expense_lines ?? (await api.listExpenses(eventId)))
      } catch (err) {
        if (!cancelled) setError(err instanceof ApiError ? err.message : 'Ошибка загрузки')
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [eventId, isNew, search])

  const computedPreview = useMemo(() => {
    const g = Number(guests)
    const avg = Number(avgCheck.replace(',', '.'))
    const ban = Number(banquetTotal.replace(',', '.'))
    if (revenueMode === 'banquet_total') return Number.isFinite(ban) ? ban : 0
    if (Number.isFinite(g) && Number.isFinite(avg)) return g * avg
    return 0
  }, [avgCheck, banquetTotal, guests, revenueMode])

  async function saveEvent(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const body = {
        client: Number(clientId),
        title: title.trim() || null,
        starts_at: fromLocalInput(startsAt),
        ends_at: fromLocalInput(endsAt),
        status,
        guests: guests === '' ? null : Number(guests),
        avg_check: avgCheck === '' ? null : Number(avgCheck.replace(',', '.')),
        banquet_total: banquetTotal === '' ? null : Number(banquetTotal.replace(',', '.')),
        revenue_mode: revenueMode,
        notes,
      }

      if (isNew) {
        const created = await api.createEvent(body)
        navigate(`/events/${created.id}`, { replace: true })
        return
      }
      if (!eventId) return
      const updated = await api.updateEvent(eventId, body)
      setEvent(updated)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось сохранить')
    } finally {
      setBusy(false)
    }
  }

  async function confirm() {
    if (!eventId) return
    setBusy(true)
    setError(null)
    try {
      const updated = await api.confirmEvent(eventId)
      setEvent(updated)
      setStatus(updated.status)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось подтвердить')
    } finally {
      setBusy(false)
    }
  }

  async function cancel() {
    if (!eventId) return
    setBusy(true)
    setError(null)
    try {
      const updated = await api.cancelEvent(eventId)
      setEvent(updated)
      setStatus(updated.status)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось отменить')
    } finally {
      setBusy(false)
    }
  }

  async function refreshLines() {
    if (!eventId) return
    const next = await api.listExpenses(eventId)
    setLines(next)
    const ev = await api.getEvent(eventId)
    setEvent(ev)
  }

  return (
    <div className="stack">
      <Link to="/calendar" className="chip">
        ← Календарь
      </Link>
      <h1 className="page-title">{isNew ? 'Новое событие' : event?.title || 'Событие'}</h1>

      {error ? <div className="banner banner-error">{error}</div> : null}

      <form className="panel stack" onSubmit={(e) => void saveEvent(e)}>
        <div className="form-grid two">
          <div className="field">
            <label htmlFor="client">Клиент</label>
            <select
              id="client"
              value={clientId}
              onChange={(e) => setClientId(e.target.value)}
              required
            >
              <option value="">Выберите…</option>
              {clients.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name} · {formatPhone(c.phone)}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="title">Название</label>
            <input id="title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Свадьба" />
          </div>
          <div className="field">
            <label htmlFor="starts">Начало</label>
            <input
              id="starts"
              type="datetime-local"
              value={startsAt}
              onChange={(e) => setStartsAt(e.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="ends">Конец</label>
            <input
              id="ends"
              type="datetime-local"
              value={endsAt}
              onChange={(e) => setEndsAt(e.target.value)}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="status">Статус</label>
            <select
              id="status"
              value={status}
              onChange={(e) => setStatus(e.target.value as typeof status)}
            >
              <option value="draft">{STATUS_LABEL.draft}</option>
              <option value="booked">{STATUS_LABEL.booked}</option>
              <option value="cancelled">{STATUS_LABEL.cancelled}</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="guests">Гости</label>
            <input
              id="guests"
              className="tabular"
              inputMode="numeric"
              value={guests}
              onChange={(e) => setGuests(e.target.value.replace(/\D/g, ''))}
            />
          </div>
        </div>

        <div>
          <div style={{ marginBottom: 8, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
            Режим выручки
          </div>
          <div className="radio-row">
            <label>
              <input
                type="radio"
                name="revenue_mode"
                checked={revenueMode === 'avg_check'}
                onChange={() => setRevenueMode('avg_check')}
              />
              Средний чек × гости
            </label>
            <label>
              <input
                type="radio"
                name="revenue_mode"
                checked={revenueMode === 'banquet_total'}
                onChange={() => setRevenueMode('banquet_total')}
              />
              Фикс. сумма банкета
            </label>
          </div>
        </div>

        <div className="form-grid two">
          <div className="field">
            <label htmlFor="avg">Средний чек</label>
            <input
              id="avg"
              className="tabular"
              value={avgCheck}
              onChange={(e) => setAvgCheck(e.target.value)}
              disabled={revenueMode !== 'avg_check'}
            />
          </div>
          <div className="field">
            <label htmlFor="banquet">Сумма банкета</label>
            <input
              id="banquet"
              className="tabular"
              value={banquetTotal}
              onChange={(e) => setBanquetTotal(e.target.value)}
              disabled={revenueMode !== 'banquet_total'}
            />
          </div>
        </div>

        <div className="field">
          <label htmlFor="notes">Заметки</label>
          <textarea id="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
        </div>

        <div className="muted-block row" style={{ justifyContent: 'space-between' }}>
          <div>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>Выручка (расчёт)</div>
            <div className="tabular" style={{ fontWeight: 600 }}>
              {formatMoney(event?.revenue ?? computedPreview)}
            </div>
          </div>
          {event ? (
            <div className="row">
              <span className="chip">Расходы {formatMoney(event.expenses_total)}</span>
              <span className={`chip${event.profit >= 0 ? ' chip-brand' : ' chip-danger'}`}>
                Прибыль {formatMoney(event.profit)}
              </span>
            </div>
          ) : null}
        </div>

        <div className="row">
          <button type="submit" className="btn btn-primary" disabled={busy || !clientId}>
            Сохранить
          </button>
          {!isNew && status === 'draft' ? (
            <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => void confirm()}>
              Подтвердить бронь
            </button>
          ) : null}
          {!isNew && status !== 'cancelled' ? (
            <button type="button" className="btn btn-danger" disabled={busy} onClick={() => void cancel()}>
              Отменить
            </button>
          ) : null}
        </div>
      </form>

      {!isNew && eventId ? (
        <section className="panel">
          <h2 style={{ marginTop: 0, fontSize: 'var(--text-lg)' }}>Расходы</h2>
          <ExpenseForm
            lines={lines}
            staffRoles={staffRoles}
            busy={busy}
            onCreate={async (body) => {
              setBusy(true)
              try {
                await api.createExpense(eventId, body)
                await refreshLines()
              } finally {
                setBusy(false)
              }
            }}
            onUpdate={async (lineId, body) => {
              setBusy(true)
              try {
                await api.updateExpense(lineId, body)
                await refreshLines()
              } finally {
                setBusy(false)
              }
            }}
            onDelete={async (lineId) => {
              setBusy(true)
              try {
                await api.deleteExpense(lineId)
                await refreshLines()
              } finally {
                setBusy(false)
              }
            }}
          />
        </section>
      ) : null}
    </div>
  )
}
