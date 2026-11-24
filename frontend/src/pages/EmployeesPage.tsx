import { useEffect, useState, type FormEvent } from 'react'
import { api, ApiError, isNotFound, type Employee, type EmployeeRole } from '../api'
import { apiRequest } from '../api/client'
import { useDemo } from '../auth/DemoContext'
import { EmptyState } from '../components/EmptyState'
import { EMPLOYEE_ROLE_LABEL, EMPLOYEE_ROLES, formatDateRu, formatPhone } from '../utils/format'

const emptyForm = {
  name: '',
  role: 'waiter' as EmployeeRole,
  phone: '',
  birth_date: '',
}

export function EmployeesPage() {
  const { readonly, openCta } = useDemo()
  const [employees, setEmployees] = useState<Employee[]>([])
  const [roleFilter, setRoleFilter] = useState<EmployeeRole | ''>('')
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [apiReady, setApiReady] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [form, setForm] = useState(emptyForm)
  const [busy, setBusy] = useState(false)

  async function load(filter: EmployeeRole | '' = roleFilter) {
    setLoading(true)
    setError(null)
    setInfo(null)
    try {
      try {
        await apiRequest('/api/employees/', {
          query: { role: filter || undefined, page: 1 },
        })
      } catch (probeErr) {
        if (isNotFound(probeErr)) {
          setApiReady(false)
          setEmployees([])
          setInfo('Справочник сотрудников появится, когда backend подключит /api/employees/.')
          return
        }
        throw probeErr
      }

      setApiReady(true)
      const list = await api.listEmployees({ role: filter || undefined })
      setEmployees(list)
    } catch (err) {
      setEmployees([])
      setError(err instanceof ApiError ? err.message : 'Не удалось загрузить сотрудников')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function openCreate() {
    setEditingId(null)
    setForm(emptyForm)
    setShowForm(true)
  }

  function openEdit(emp: Employee) {
    setEditingId(emp.id)
    setForm({
      name: emp.name,
      role: emp.role,
      phone: emp.phone || '',
      birth_date: emp.birth_date || '',
    })
    setShowForm(true)
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (readonly) {
      openCta('save')
      return
    }
    if (!form.name.trim()) {
      setError('Укажите имя')
      return
    }
    setBusy(true)
    setError(null)
    try {
      const body = {
        name: form.name.trim(),
        role: form.role,
        phone: form.phone.trim() || null,
        birth_date: form.birth_date || null,
      }
      if (editingId) await api.updateEmployee(editingId, body)
      else await api.createEmployee(body)
      setShowForm(false)
      setEditingId(null)
      setForm(emptyForm)
      await load()
    } catch (err) {
      setError(
        err instanceof ApiError
          ? isNotFound(err)
            ? 'API сотрудников ещё не готов (404).'
            : err.message
          : 'Не удалось сохранить',
      )
    } finally {
      setBusy(false)
    }
  }

  async function onDelete(id: number) {
    if (!window.confirm('Удалить сотрудника?')) return
    setBusy(true)
    setError(null)
    try {
      await api.deleteEmployee(id)
      await load()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось удалить')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h1 className="page-title" style={{ margin: 0 }}>
          Сотрудники
        </h1>
        <button
          type="button"
          className="btn btn-primary"
          disabled={!apiReady && !readonly}
          onClick={() => {
            if (readonly) {
              openCta()
              return
            }
            if (showForm && !editingId) setShowForm(false)
            else openCreate()
          }}
        >
          {readonly ? 'Запросить ключ' : showForm && !editingId ? 'Скрыть' : '+ Сотрудник'}
        </button>
      </div>

      {readonly ? (
        <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
          Команда зала для демо: официанты, повара и менеджеры. Изменения — по персональному ключу.
        </p>
      ) : null}

      <div className="row">
        <button
          type="button"
          className={`btn ${roleFilter === '' ? 'btn-primary' : 'btn-ghost'}`}
          onClick={() => {
            setRoleFilter('')
            void load('')
          }}
        >
          Все
        </button>
        {EMPLOYEE_ROLES.map((role) => (
          <button
            key={role}
            type="button"
            className={`btn ${roleFilter === role ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => {
              setRoleFilter(role)
              void load(role)
            }}
          >
            {EMPLOYEE_ROLE_LABEL[role]}
          </button>
        ))}
      </div>

      {showForm ? (
        <form className="panel stack" onSubmit={(e) => void onSubmit(e)}>
          <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>
            {editingId ? 'Редактировать' : 'Новый сотрудник'}
          </h2>
          <div className="form-grid two">
            <div className="field">
              <label htmlFor="emp-name">Имя</label>
              <input
                id="emp-name"
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                required
                placeholder="Анна Иванова"
              />
            </div>
            <div className="field">
              <label htmlFor="emp-role">Роль</label>
              <select
                id="emp-role"
                value={form.role}
                onChange={(e) => setForm((f) => ({ ...f, role: e.target.value as EmployeeRole }))}
              >
                {EMPLOYEE_ROLES.map((role) => (
                  <option key={role} value={role}>
                    {EMPLOYEE_ROLE_LABEL[role]}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="emp-phone">Телефон</label>
              <input
                id="emp-phone"
                value={form.phone}
                onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
                placeholder="+79001234567"
              />
            </div>
            <div className="field">
              <label htmlFor="emp-birth">Дата рождения</label>
              <input
                id="emp-birth"
                type="date"
                value={form.birth_date}
                onChange={(e) => setForm((f) => ({ ...f, birth_date: e.target.value }))}
              />
            </div>
          </div>
          <div className="row">
            <button type="submit" className="btn btn-primary" disabled={busy}>
              Сохранить
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={busy}
              onClick={() => {
                setShowForm(false)
                setEditingId(null)
              }}
            >
              Отмена
            </button>
          </div>
        </form>
      ) : null}

      {error ? <div className="banner banner-error">{error}</div> : null}
      {info ? <div className="banner banner-info">{info}</div> : null}
      {loading ? <div className="banner banner-info">Загрузка…</div> : null}

      {!loading && apiReady && employees.length === 0 ? (
        <EmptyState>
          Сотрудников пока нет
          <div className="cta">
            <button type="button" className="btn btn-primary" onClick={openCreate}>
              Добавить сотрудника
            </button>
          </div>
        </EmptyState>
      ) : null}

      {!loading && employees.length > 0 ? (
        <div className="panel">
          {employees.map((emp) => (
            <div key={emp.id} className="list-row">
              <div>
                <div style={{ fontWeight: 500 }}>{emp.name}</div>
                <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                  {EMPLOYEE_ROLE_LABEL[emp.role]}
                  {' · '}
                  {formatPhone(emp.phone)}
                  {emp.birth_date ? ` · ${formatDateRu(emp.birth_date)}` : ''}
                </div>
              </div>
              {readonly ? null : (
                <div className="row" style={{ gap: 8 }}>
                  <button
                    type="button"
                    className="btn btn-ghost"
                    disabled={busy}
                    onClick={() => openEdit(emp)}
                  >
                    Изменить
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger"
                    disabled={busy}
                    onClick={() => void onDelete(emp.id)}
                  >
                    Удалить
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      ) : null}
    </div>
  )
}
