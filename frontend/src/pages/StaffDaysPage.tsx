import {
  endOfMonth,
  format,
  startOfMonth,
} from 'date-fns'
import { useEffect, useState } from 'react'
import { api, ApiError, type EmployeeRole, type StaffDaysRow } from '../api'
import { EmptyState } from '../components/EmptyState'
import { EMPLOYEE_ROLE_LABEL, EMPLOYEE_ROLES, formatDateRu } from '../utils/format'

export function StaffDaysPage() {
  const today = new Date()
  const [from, setFrom] = useState(format(startOfMonth(today), 'yyyy-MM-dd'))
  const [to, setTo] = useState(format(endOfMonth(today), 'yyyy-MM-dd'))
  const [role, setRole] = useState<EmployeeRole | ''>('')
  const [rows, setRows] = useState<StaffDaysRow[]>([])
  const [expanded, setExpanded] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function load() {
      setLoading(true)
      setError(null)
      setInfo(null)
      try {
        const data = await api.staffDays({ from, to, role })
        if (cancelled) return
        setRows(data)
        if (data.length === 0) {
          setInfo(null)
        }
      } catch (err) {
        if (!cancelled) {
          setRows([])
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
  }, [from, to, role])

  return (
    <div className="stack">
      <h1 className="page-title">Дни работы</h1>
      <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
        Уникальные календарные даты с выплатой сотруднику на событии (не отменённом). Europe/Moscow,
        дата старта события.
      </p>

      <div className="form-grid two panel" style={{ padding: 'var(--space-3)' }}>
        <div className="field">
          <label htmlFor="sd-from">С</label>
          <input id="sd-from" type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
        </div>
        <div className="field">
          <label htmlFor="sd-to">По</label>
          <input id="sd-to" type="date" value={to} onChange={(e) => setTo(e.target.value)} />
        </div>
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
      </div>

      {error ? <div className="banner banner-error">{error}</div> : null}
      {info ? <div className="banner banner-info">{info}</div> : null}
      {loading ? <div className="banner banner-info">Считаем…</div> : null}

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
                <th>Даты</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => {
                const open = expanded === row.employee_id
                return (
                  <tr key={row.employee_id}>
                    <td>{row.name}</td>
                    <td>{EMPLOYEE_ROLE_LABEL[row.role] || row.role}</td>
                    <td className="tabular">{row.days_count}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-ghost btn-compact"
                        onClick={() => setExpanded(open ? null : row.employee_id)}
                      >
                        {open ? 'Скрыть' : `${row.dates.length} дат`}
                      </button>
                      {open ? (
                        <div className="date-chips">
                          {row.dates.map((d) => (
                            <span key={d} className="chip">
                              {formatDateRu(d, 'd MMM')}
                            </span>
                          ))}
                        </div>
                      ) : null}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
