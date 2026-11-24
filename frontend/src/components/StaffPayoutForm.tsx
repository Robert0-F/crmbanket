import { useMemo, useState } from 'react'
import type { Employee, EmployeeRole, EventStaffPayment, EventStaffPaymentWrite } from '../api/types'
import { EMPLOYEE_ROLE_LABEL, formatMoney } from '../utils/format'
import { MoneyInput } from './MoneyInput'

/** Typical pay per working day (₽) — used as UI default when adding a payout. */
const DAY_RATE: Record<EmployeeRole, number> = {
  waiter: 4000,
  cook: 5500,
  manager: 6500,
}

interface StaffPayoutFormProps {
  payouts: EventStaffPayment[]
  employees: Employee[]
  apiReady: boolean
  busy?: boolean
  readOnly?: boolean
  onCreate: (body: EventStaffPaymentWrite) => Promise<void>
  onUpdate: (id: number, body: Partial<EventStaffPaymentWrite>) => Promise<void>
  onDelete: (id: number) => Promise<void>
}

function parseAmount(raw: string): number | null {
  const n = Number(raw.replace(',', '.'))
  return Number.isFinite(n) && n >= 0 ? n : null
}

export function StaffPayoutForm({
  payouts,
  employees,
  apiReady,
  busy,
  readOnly = false,
  onCreate,
  onUpdate,
  onDelete,
}: StaffPayoutFormProps) {
  const [employeeId, setEmployeeId] = useState('')
  const [amount, setAmount] = useState('')
  const [drafts, setDrafts] = useState<Record<number, string>>({})
  const [error, setError] = useState<string | null>(null)

  const total = useMemo(
    () => payouts.reduce((sum, p) => sum + Number(p.amount || 0), 0),
    [payouts],
  )

  const usedIds = useMemo(() => new Set(payouts.map((p) => p.employee)), [payouts])
  const available = employees.filter((e) => e.is_active !== false && !usedIds.has(e.id))

  async function addRow() {
    setError(null)
    const emp = Number(employeeId)
    const value = parseAmount(amount)
    if (!emp) {
      setError('Выберите сотрудника')
      return
    }
    if (value == null || value <= 0) {
      setError('Укажите сумму выплаты')
      return
    }
    try {
      await onCreate({ employee: emp, amount: value })
      setEmployeeId('')
      setAmount('')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось добавить')
    }
  }

  async function saveRow(payout: EventStaffPayment) {
    setError(null)
    const raw = drafts[payout.id] ?? String(payout.amount)
    const value = parseAmount(raw)
    if (value == null) {
      setError('Укажите корректную сумму')
      return
    }
    try {
      if (value === 0) await onDelete(payout.id)
      else await onUpdate(payout.id, { amount: value })
      setDrafts((d) => {
        const next = { ...d }
        delete next[payout.id]
        return next
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось сохранить')
    }
  }

  if (!apiReady) {
    return (
      <section className="muted-block expense-section">
        <h3>Персонал</h3>
        <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
          Выплаты сотрудникам за событие появятся после подключения API{' '}
          <code>/api/events/…/staff-payments/</code>.
        </p>
      </section>
    )
  }

  if (readOnly) {
    return (
      <section className="muted-block expense-section">
        <h3>Персонал</h3>
        {payouts.map((p) => {
          const label =
            p.employee_detail?.name ||
            employees.find((e) => e.id === p.employee)?.name ||
            `Сотрудник #${p.employee}`
          const role = p.employee_detail?.role || employees.find((e) => e.id === p.employee)?.role
          return (
            <div key={p.id} className="expense-row">
              <div>
                <div style={{ fontWeight: 500 }}>{label}</div>
                {role ? (
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-ink-muted)' }}>
                    {EMPLOYEE_ROLE_LABEL[role]}
                  </div>
                ) : null}
              </div>
              <span className="tabular">{formatMoney(p.amount)}</span>
            </div>
          )
        })}
        <div className="expense-subtotal">
          <span>Итого персонал</span>
          <span className="tabular">{formatMoney(total)}</span>
        </div>
      </section>
    )
  }

  return (
    <section className="muted-block expense-section">
      <h3>Персонал</h3>
      <p style={{ margin: '0 0 12px', color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
        Сотрудник и сумма за это событие
      </p>

      {error ? (
        <div className="banner banner-error" style={{ marginBottom: 12 }}>
          {error}
        </div>
      ) : null}

      {payouts.length === 0 ? (
        <p style={{ margin: '0 0 12px', color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
          Пока нет выплат. Добавьте сотрудника из справочника.
        </p>
      ) : null}

      {payouts.map((p) => {
        const label =
          p.employee_detail?.name ||
          employees.find((e) => e.id === p.employee)?.name ||
          `Сотрудник #${p.employee}`
        const role = p.employee_detail?.role || employees.find((e) => e.id === p.employee)?.role
        return (
          <div
            key={p.id}
            className="expense-row"
            style={{ gridTemplateColumns: '1fr minmax(120px, 160px) auto auto' }}
          >
            <div>
              <div style={{ fontWeight: 500 }}>{label}</div>
              {role ? (
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--color-ink-muted)' }}>
                  {EMPLOYEE_ROLE_LABEL[role]}
                </div>
              ) : null}
            </div>
            <MoneyInput
              value={drafts[p.id] !== undefined ? drafts[p.id] : String(p.amount)}
              onChange={(v) => setDrafts((d) => ({ ...d, [p.id]: v }))}
            />
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => void saveRow(p)}
            >
              OK
            </button>
            <button
              type="button"
              className="btn btn-danger"
              disabled={busy}
              onClick={() => void onDelete(p.id)}
            >
              Удалить
            </button>
          </div>
        )
      })}

      <div className="form-grid two" style={{ marginTop: 12 }}>
        <div className="field">
          <label htmlFor="payout-emp">Сотрудник</label>
          <select
            id="payout-emp"
            value={employeeId}
            onChange={(e) => {
              const next = e.target.value
              setEmployeeId(next)
              const emp = employees.find((x) => String(x.id) === next)
              if (emp && (!amount || amount === '0')) {
                setAmount(String(DAY_RATE[emp.role] ?? 4000))
              }
            }}
            disabled={employees.length === 0}
          >
            <option value="">
              {employees.length === 0 ? 'Сначала добавьте сотрудников' : 'Выберите…'}
            </option>
            {available.map((e) => (
              <option key={e.id} value={e.id}>
                {e.name} · {EMPLOYEE_ROLE_LABEL[e.role]}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="payout-amount">Сумма за день</label>
          <MoneyInput id="payout-amount" value={amount} onChange={setAmount} />
        </div>
      </div>
      <p style={{ margin: '8px 0 0', fontSize: 'var(--text-xs)', color: 'var(--color-ink-muted)' }}>
        Ориентир: официант ~4000 ₽/день, повар ~5500 ₽/день, менеджер ~6500 ₽/день
      </p>
      <button
        type="button"
        className="btn btn-ghost"
        style={{ marginTop: 8 }}
        disabled={busy || employees.length === 0}
        onClick={() => void addRow()}
      >
        + Добавить выплату
      </button>

      <div className="expense-subtotal">
        <span>Итого персонал</span>
        <span className="tabular">{formatMoney(total)}</span>
      </div>
    </section>
  )
}
