import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  api,
  ApiError,
  type Client,
  type Employee,
  type Event,
  type EventStaffPayment,
  type ExpenseLine,
  type RevenueMode,
} from '../api'
import { ExpenseForm } from '../components/ExpenseForm'
import { MoneyInput } from '../components/MoneyInput'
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
  const starts = `${dateStr}T18:00`
  const ends = `${dateStr}T23:00`
  return { starts, ends }
}

function parseMoney(raw: string): number | null {
  if (raw.trim() === '') return null
  const n = Number(raw.replace(',', '.'))
  return Number.isFinite(n) ? n : null
}

export function EventPage() {
  const { id } = useParams()
  const isNew = id === 'new'
  const eventId = isNew ? null : Number(id)
  const [search] = useSearchParams()
  const navigate = useNavigate()

  const [event, setEvent] = useState<Event | null>(null)
  const [clients, setClients] = useState<Client[]>([])
  const [employees, setEmployees] = useState<Employee[]>([])
  const [lines, setLines] = useState<ExpenseLine[]>([])
  const [payouts, setPayouts] = useState<EventStaffPayment[]>([])
  const [payoutsReady, setPayoutsReady] = useState(false)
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

  const [fullCost, setFullCost] = useState('')
  const [depositAmount, setDepositAmount] = useState('')
  const [depositPaidAt, setDepositPaidAt] = useState('')
  const [amountPaid, setAmountPaid] = useState('')
  const [isFullyPaid, setIsFullyPaid] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function load() {
      setError(null)
      try {
        const [clientPage, empList] = await Promise.all([
          api.listClients({ ordering: 'full_name', page: 1 }),
          api.listEmployees({ is_active: true }).catch(() => [] as Employee[]),
        ])
        if (cancelled) return
        setClients(clientPage.results)
        setEmployees(empList)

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

        const cost = ev.banquet_total ?? (ev.revenue_mode === 'banquet_total' ? ev.revenue : null)
        setFullCost(cost != null ? String(cost) : '')
        setDepositAmount(ev.deposit_amount != null ? String(ev.deposit_amount) : '')
        setDepositPaidAt(ev.deposit_paid_at || '')
        setAmountPaid(ev.amount_paid != null ? String(ev.amount_paid) : '')
        setIsFullyPaid(Boolean(ev.is_fully_paid))

        setLines(ev.expense_lines ?? (await api.listExpenses(eventId)))

        try {
          const pay = ev.staff_payments ?? (await api.listStaffPayments(eventId))
          if (!cancelled) {
            setPayouts(pay)
            setPayoutsReady(true)
          }
        } catch {
          if (!cancelled) {
            setPayouts([])
            setPayoutsReady(false)
          }
        }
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

  const remaining = useMemo(() => {
    const total = parseMoney(fullCost) ?? computedPreview
    const paid = parseMoney(amountPaid) ?? 0
    return total - paid
  }, [amountPaid, computedPreview, fullCost])

  function applyPaymentFromEvent(ev: Event) {
    if (ev.banquet_total != null) {
      setFullCost(String(ev.banquet_total))
      setBanquetTotal(String(ev.banquet_total))
    }
    setDepositAmount(ev.deposit_amount != null ? String(ev.deposit_amount) : '')
    setDepositPaidAt(ev.deposit_paid_at || '')
    setAmountPaid(ev.amount_paid != null ? String(ev.amount_paid) : '')
    setIsFullyPaid(Boolean(ev.is_fully_paid))
  }

  async function saveEvent(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const paymentBanquet = parseMoney(fullCost)
      const body = {
        client: Number(clientId),
        title: title.trim() || null,
        starts_at: fromLocalInput(startsAt),
        ends_at: fromLocalInput(endsAt),
        status,
        guests: guests === '' ? null : Number(guests),
        avg_check: avgCheck === '' ? null : Number(avgCheck.replace(',', '.')),
        banquet_total:
          paymentBanquet != null
            ? paymentBanquet
            : banquetTotal === ''
              ? null
              : Number(banquetTotal.replace(',', '.')),
        revenue_mode: revenueMode,
        notes,
        deposit_amount: parseMoney(depositAmount),
        deposit_paid_at: depositPaidAt || null,
        amount_paid: parseMoney(amountPaid),
        is_fully_paid: isFullyPaid,
      }

      if (isNew) {
        const created = await api.createEvent(body)
        navigate(`/events/${created.id}`, { replace: true })
        return
      }
      if (!eventId) return
      const updated = await api.updateEvent(eventId, body)
      setEvent(updated)
      applyPaymentFromEvent(updated)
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
    setLines(await api.listExpenses(eventId))
    setEvent(await api.getEvent(eventId))
  }

  async function refreshPayouts() {
    if (!eventId) return
    try {
      setPayouts(await api.listStaffPayments(eventId))
      setPayoutsReady(true)
    } catch {
      setPayoutsReady(false)
    }
    setEvent(await api.getEvent(eventId))
  }

  function onFullyPaidToggle(checked: boolean) {
    setIsFullyPaid(checked)
    if (checked) {
      const total = parseMoney(fullCost) ?? computedPreview
      if (total > 0) setAmountPaid(String(total))
    }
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
            <label htmlFor="banquet">Сумма банкета (режим)</label>
            <input
              id="banquet"
              className="tabular"
              value={banquetTotal}
              onChange={(e) => {
                setBanquetTotal(e.target.value)
                if (revenueMode === 'banquet_total') setFullCost(e.target.value)
              }}
              disabled={revenueMode !== 'banquet_total'}
            />
          </div>
        </div>

        <section className="muted-block stack">
          <h2 style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: 500 }}>Оплата</h2>
          <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
            Предоплата и внесённые суммы по этой брони
          </p>
          <div className="form-grid two">
            <div className="field">
              <label htmlFor="full-cost">Полная стоимость банкета</label>
              <MoneyInput
                id="full-cost"
                value={fullCost}
                onChange={(v) => {
                  setFullCost(v)
                  if (revenueMode === 'banquet_total') setBanquetTotal(v)
                }}
              />
            </div>
            <div className="field">
              <label htmlFor="deposit">Предоплата</label>
              <MoneyInput id="deposit" value={depositAmount} onChange={setDepositAmount} />
            </div>
            <div className="field">
              <label htmlFor="deposit-date">Дата предоплаты</label>
              <input
                id="deposit-date"
                type="date"
                value={depositPaidAt}
                onChange={(e) => setDepositPaidAt(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="amount-paid">Внесено всего (включая предоплату)</label>
              <MoneyInput id="amount-paid" value={amountPaid} onChange={setAmountPaid} />
            </div>
          </div>
          <label className="row" style={{ cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={isFullyPaid}
              onChange={(e) => onFullyPaidToggle(e.target.checked)}
            />
            <span>Оплачено полностью</span>
          </label>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <span className="chip">Остаток {formatMoney(remaining)}</span>
            {isFullyPaid ? <span className="chip chip-brand">Закрыто</span> : null}
          </div>
        </section>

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
              <span className="chip">Персонал {formatMoney(event.staff_payments_total)}</span>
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
          <p style={{ marginTop: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
            Аренда зала — помесячно в «Отчётах». Зарплаты — через выплаты сотрудникам ниже.
          </p>
          <ExpenseForm
            lines={lines}
            payouts={payouts}
            employees={employees}
            payoutsReady={payoutsReady}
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
            onCreatePayout={async (body) => {
              setBusy(true)
              try {
                await api.createStaffPayment(eventId, body)
                await refreshPayouts()
              } finally {
                setBusy(false)
              }
            }}
            onUpdatePayout={async (payoutId, body) => {
              setBusy(true)
              try {
                await api.updateStaffPayment(payoutId, body)
                await refreshPayouts()
              } finally {
                setBusy(false)
              }
            }}
            onDeletePayout={async (payoutId) => {
              setBusy(true)
              try {
                await api.deleteStaffPayment(payoutId)
                await refreshPayouts()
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
