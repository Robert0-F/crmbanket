import { useMemo, useState } from 'react'
import type { ExpenseKind, ExpenseLine, ExpenseLineWrite, StaffRole } from '../api/types'
import { EXPENSE_KIND_LABEL, FOOD_KINDS, SALARY_KINDS, formatMoney } from '../utils/format'
import { MoneyInput } from './MoneyInput'

interface ExpenseFormProps {
  lines: ExpenseLine[]
  staffRoles: StaffRole[]
  onCreate: (body: ExpenseLineWrite) => Promise<void>
  onUpdate: (id: number, body: Partial<ExpenseLineWrite>) => Promise<void>
  onDelete: (id: number) => Promise<void>
  busy?: boolean
}

function parseAmount(raw: string): number | null {
  const n = Number(raw.replace(',', '.'))
  return Number.isFinite(n) && n >= 0 ? n : null
}

function lineByKind(lines: ExpenseLine[], kind: ExpenseKind): ExpenseLine | undefined {
  return lines.find((l) => l.kind === kind)
}

export function ExpenseForm({
  lines,
  staffRoles,
  onCreate,
  onUpdate,
  onDelete,
  busy,
}: ExpenseFormProps) {
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [unexpectedComment, setUnexpectedComment] = useState('')
  const [unexpectedAmount, setUnexpectedAmount] = useState('')
  const [error, setError] = useState<string | null>(null)

  const unexpectedLines = useMemo(
    () => lines.filter((l) => l.kind === 'unexpected'),
    [lines],
  )

  const total = useMemo(() => lines.reduce((sum, l) => sum + Number(l.amount || 0), 0), [lines])

  const foodTotal = useMemo(
    () => lines.filter((l) => FOOD_KINDS.includes(l.kind)).reduce((s, l) => s + Number(l.amount), 0),
    [lines],
  )
  const salaryTotal = useMemo(
    () =>
      lines.filter((l) => SALARY_KINDS.includes(l.kind)).reduce((s, l) => s + Number(l.amount), 0),
    [lines],
  )
  const rentLine = lineByKind(lines, 'rent')

  async function saveKind(kind: ExpenseKind, raw: string, staffRole?: number | null) {
    setError(null)
    const amount = parseAmount(raw)
    if (amount == null) {
      setError('Укажите корректную сумму')
      return
    }
    const existing = lineByKind(lines, kind)
    try {
      if (existing) {
        if (amount === 0) await onDelete(existing.id)
        else await onUpdate(existing.id, { amount, staff_role: staffRole ?? existing.staff_role })
      } else if (amount > 0) {
        await onCreate({ kind, amount, staff_role: staffRole ?? null })
      }
      setDrafts((d) => {
        const next = { ...d }
        delete next[kind]
        return next
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось сохранить')
    }
  }

  async function addUnexpected() {
    setError(null)
    const amount = parseAmount(unexpectedAmount)
    if (amount == null || amount <= 0) {
      setError('Сумма непредвиденного расхода обязательна')
      return
    }
    if (unexpectedComment.trim().length < 3) {
      setError('Для непредвиденных расходов нужен комментарий (мин. 3 символа)')
      return
    }
    try {
      await onCreate({
        kind: 'unexpected',
        amount,
        comment: unexpectedComment.trim(),
      })
      setUnexpectedAmount('')
      setUnexpectedComment('')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось добавить')
    }
  }

  function amountValue(kind: ExpenseKind): string {
    if (drafts[kind] !== undefined) return drafts[kind]
    const line = lineByKind(lines, kind)
    return line ? String(line.amount) : ''
  }

  return (
    <div>
      {error ? <div className="banner banner-error" style={{ marginBottom: 12 }}>{error}</div> : null}

      <section className="muted-block expense-section">
        <h3>Аренда</h3>
        <div className="expense-row">
          <label htmlFor="rent">Аренда зала</label>
          <MoneyInput
            id="rent"
            value={amountValue('rent')}
            onChange={(v) => setDrafts((d) => ({ ...d, rent: v }))}
          />
        </div>
        <button
          type="button"
          className="btn btn-ghost"
          disabled={busy}
          onClick={() => void saveKind('rent', amountValue('rent'))}
        >
          {rentLine ? 'Обновить аренду' : 'Сохранить аренду'}
        </button>
      </section>

      <section className="muted-block expense-section">
        <h3>Кухня и бар</h3>
        {FOOD_KINDS.map((kind) => (
          <div className="expense-row" key={kind}>
            <label htmlFor={kind}>{EXPENSE_KIND_LABEL[kind]}</label>
            <div style={{ display: 'flex', gap: 8 }}>
              <MoneyInput
                id={kind}
                value={amountValue(kind)}
                onChange={(v) => setDrafts((d) => ({ ...d, [kind]: v }))}
              />
              <button
                type="button"
                className="btn btn-ghost"
                disabled={busy}
                onClick={() => void saveKind(kind, amountValue(kind))}
              >
                OK
              </button>
            </div>
          </div>
        ))}
        <div className="expense-subtotal">
          <span>Итого кухня</span>
          <span className="tabular">{formatMoney(foodTotal)}</span>
        </div>
      </section>

      <section className="muted-block expense-section">
        <h3>Персонал</h3>
        {SALARY_KINDS.map((kind) => {
          const roleCode = kind.replace('salary_', '')
          const role = staffRoles.find((r) => r.code === roleCode)
          return (
            <div className="expense-row" key={kind}>
              <label htmlFor={kind}>{role?.name_ru ? `Зарплата: ${role.name_ru}` : EXPENSE_KIND_LABEL[kind]}</label>
              <div style={{ display: 'flex', gap: 8 }}>
                <MoneyInput
                  id={kind}
                  value={amountValue(kind)}
                  onChange={(v) => setDrafts((d) => ({ ...d, [kind]: v }))}
                />
                <button
                  type="button"
                  className="btn btn-ghost"
                  disabled={busy}
                  onClick={() => void saveKind(kind, amountValue(kind), role?.id ?? null)}
                >
                  OK
                </button>
              </div>
            </div>
          )
        })}
        <div className="expense-subtotal">
          <span>Итого персонал</span>
          <span className="tabular">{formatMoney(salaryTotal)}</span>
        </div>
      </section>

      <section className="muted-block expense-section unexpected">
        <h3>Непредвиденное</h3>
        {unexpectedLines.map((line) => (
          <div key={line.id} className="expense-row" style={{ gridTemplateColumns: '1fr auto auto' }}>
            <div>
              <div style={{ fontSize: 'var(--text-sm)' }}>{line.comment || '—'}</div>
              <div className="tabular">{formatMoney(line.amount)}</div>
            </div>
            <button
              type="button"
              className="btn btn-danger"
              disabled={busy}
              onClick={() => void onDelete(line.id)}
            >
              Удалить
            </button>
          </div>
        ))}
        <div className="form-grid" style={{ marginTop: 8 }}>
          <div className="field">
            <label htmlFor="unexp-comment">Описание</label>
            <input
              id="unexp-comment"
              value={unexpectedComment}
              onChange={(e) => setUnexpectedComment(e.target.value)}
              placeholder="Что случилось"
            />
          </div>
          <MoneyInput value={unexpectedAmount} onChange={setUnexpectedAmount} />
          <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => void addUnexpected()}>
            + Добавить расход
          </button>
        </div>
      </section>

      <div className="sticky-footer">
        <div>
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>Итого расходов</div>
          <div className="tabular" style={{ fontSize: 'var(--text-xl)', fontWeight: 600 }}>
            {formatMoney(total)}
          </div>
        </div>
      </div>
    </div>
  )
}
