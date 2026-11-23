import { useEffect, useState, type FormEvent } from 'react'
import {
  api,
  ApiError,
  isNotFound,
  type HallSettings,
  type HoldExpireTo,
  type ManagerUser,
} from '../api'
import { EmptyState } from '../components/EmptyState'

const emptyCreate = { username: '', full_name: '', password: '' }

export function ManagersPage() {
  const [managers, setManagers] = useState<ManagerUser[]>([])
  const [loading, setLoading] = useState(true)
  const [apiReady, setApiReady] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyCreate)
  const [busy, setBusy] = useState(false)
  const [resetId, setResetId] = useState<number | null>(null)
  const [resetPassword, setResetPassword] = useState('')

  const [, setSettings] = useState<HallSettings | null>(null)
  const [settingsReady, setSettingsReady] = useState(false)
  const [settingsForm, setSettingsForm] = useState({
    default_hold_hours: '48',
    hold_expire_to: 'draft' as HoldExpireTo,
    max_events_per_day: '2',
    max_guests_per_day: '120',
  })

  async function loadManagers() {
    setLoading(true)
    setError(null)
    try {
      const list = await api.listManagers()
      // optionalApi returns [] on 404 — probe by attempting create path readiness:
      // if empty and we got silent 404, show info. Distinguish via a lightweight re-check.
      setManagers(list)
      setApiReady(true)
      if (list.length === 0) {
        // Probe: if endpoint missing, optionalApi already returned []. Try me-safe get via create would be wrong.
        // Keep ready=true; empty state handles no managers.
      }
    } catch (err) {
      if (isNotFound(err)) {
        setApiReady(false)
        setManagers([])
        setInfo('Управление менеджерами появится после /api/users/managers/.')
      } else {
        setError(err instanceof ApiError ? err.message : 'Не удалось загрузить менеджеров')
      }
    } finally {
      setLoading(false)
    }
  }

  async function loadSettings() {
    const data = await api.getHallSettings()
    if (!data) {
      setSettingsReady(false)
      return
    }
    setSettings(data)
    setSettingsReady(true)
    setSettingsForm({
      default_hold_hours: String(data.default_hold_hours),
      hold_expire_to: data.hold_expire_to,
      max_events_per_day: String(data.max_events_per_day),
      max_guests_per_day: String(data.max_guests_per_day),
    })
  }

  useEffect(() => {
    void loadManagers()
    void loadSettings()
  }, [])

  async function onCreate(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setInfo(null)
    try {
      await api.createManager({
        username: form.username.trim(),
        full_name: form.full_name.trim(),
        password: form.password,
      })
      setForm(emptyCreate)
      setShowForm(false)
      setInfo('Менеджер создан')
      await loadManagers()
    } catch (err) {
      if (isNotFound(err)) {
        setApiReady(false)
        setInfo('API менеджеров ещё не готов (404).')
      } else {
        setError(err instanceof ApiError ? err.message : 'Не удалось создать')
      }
    } finally {
      setBusy(false)
    }
  }

  async function deactivate(m: ManagerUser) {
    setBusy(true)
    setError(null)
    try {
      await api.updateManager(m.id, { is_active: false })
      setInfo(`${m.full_name || m.username} деактивирован`)
      await loadManagers()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось деактивировать')
    } finally {
      setBusy(false)
    }
  }

  async function activate(m: ManagerUser) {
    setBusy(true)
    setError(null)
    try {
      await api.updateManager(m.id, { is_active: true })
      setInfo(`${m.full_name || m.username} активирован`)
      await loadManagers()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось активировать')
    } finally {
      setBusy(false)
    }
  }

  async function onReset(e: FormEvent) {
    e.preventDefault()
    if (resetId == null) return
    setBusy(true)
    setError(null)
    try {
      await api.resetManagerPassword(resetId, { password: resetPassword })
      setResetId(null)
      setResetPassword('')
      setInfo('Пароль сброшен')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось сбросить пароль')
    } finally {
      setBusy(false)
    }
  }

  async function saveSettings(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const saved = await api.updateHallSettings({
        default_hold_hours: Number(settingsForm.default_hold_hours) || 48,
        hold_expire_to: settingsForm.hold_expire_to,
        max_events_per_day: Number(settingsForm.max_events_per_day) || 2,
        max_guests_per_day: Number(settingsForm.max_guests_per_day) || 120,
      })
      setSettings(saved)
      setInfo('Настройки зала сохранены')
    } catch (err) {
      if (isNotFound(err)) {
        setSettingsReady(false)
        setInfo('Настройки брони/плотности появятся после /api/hall-settings/.')
      } else {
        setError(err instanceof ApiError ? err.message : 'Не удалось сохранить настройки')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="stack">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h1 className="page-title" style={{ margin: 0 }}>
          Менеджеры
        </h1>
        {apiReady ? (
          <button type="button" className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>
            {showForm ? 'Закрыть' : 'Создать'}
          </button>
        ) : null}
      </div>

      {error ? <div className="banner banner-error">{error}</div> : null}
      {info ? <div className="banner banner-info">{info}</div> : null}
      {loading ? <div className="banner banner-info">Загрузка…</div> : null}

      {showForm ? (
        <form className="panel stack form-card" onSubmit={(e) => void onCreate(e)}>
          <h2 style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: 500 }}>Новый менеджер</h2>
          <div className="form-grid two">
            <div className="field">
              <label htmlFor="m-user">Логин</label>
              <input
                id="m-user"
                value={form.username}
                onChange={(e) => setForm((f) => ({ ...f, username: e.target.value }))}
                required
                autoComplete="off"
              />
            </div>
            <div className="field">
              <label htmlFor="m-name">ФИО</label>
              <input
                id="m-name"
                value={form.full_name}
                onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="m-pass">Пароль</label>
              <input
                id="m-pass"
                type="password"
                value={form.password}
                onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
                required
                autoComplete="new-password"
              />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Создать
          </button>
        </form>
      ) : null}

      {!apiReady ? (
        <EmptyState>API менеджеров ещё не подключён</EmptyState>
      ) : managers.length === 0 && !loading ? (
        <EmptyState>Нет менеджеров</EmptyState>
      ) : (
        <div className="panel" style={{ paddingTop: 8, paddingBottom: 8 }}>
          {managers.map((m) => (
            <div key={m.id} className="list-row">
              <div>
                <div style={{ fontWeight: 500 }}>
                  {m.full_name || m.username}
                  {!m.is_active ? <span className="chip chip-cancelled" style={{ marginLeft: 8 }}>Неактивен</span> : null}
                </div>
                <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                  @{m.username}
                </div>
              </div>
              <div className="row">
                {m.is_active ? (
                  <button
                    type="button"
                    className="btn btn-danger btn-compact"
                    disabled={busy}
                    onClick={() => void deactivate(m)}
                  >
                    Деактивировать
                  </button>
                ) : (
                  <button
                    type="button"
                    className="btn btn-ghost btn-compact"
                    disabled={busy}
                    onClick={() => void activate(m)}
                  >
                    Активировать
                  </button>
                )}
                <button
                  type="button"
                  className="btn btn-ghost btn-compact"
                  onClick={() => {
                    setResetId(m.id)
                    setResetPassword('')
                  }}
                >
                  Сбросить пароль
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {resetId != null ? (
        <form className="panel stack form-card" onSubmit={(e) => void onReset(e)}>
          <h2 style={{ margin: 0, fontSize: 'var(--text-lg)', fontWeight: 500 }}>Сброс пароля</h2>
          <div className="field">
            <label htmlFor="reset-pass">Новый пароль</label>
            <input
              id="reset-pass"
              type="password"
              value={resetPassword}
              onChange={(e) => setResetPassword(e.target.value)}
              required
              autoComplete="new-password"
            />
          </div>
          <div className="row">
            <button type="submit" className="btn btn-primary" disabled={busy}>
              Сбросить пароль
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setResetId(null)}>
              Отмена
            </button>
          </div>
        </form>
      ) : null}

      <section className="panel stack">
        <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Бронь и плотность</h2>
        <p style={{ margin: 0, fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
          TTL холда по умолчанию и пороги soft-warning на день
        </p>
        {!settingsReady ? (
          <div className="banner banner-info">
            Настройки появятся после /api/hall-settings/. Форма ниже готова к подключению.
          </div>
        ) : null}
        <form className="stack" onSubmit={(e) => void saveSettings(e)}>
          <div className="form-grid two">
            <div className="field">
              <label htmlFor="hold-hours">Бронь, часов</label>
              <input
                id="hold-hours"
                className="tabular"
                value={settingsForm.default_hold_hours}
                onChange={(e) =>
                  setSettingsForm((s) => ({ ...s, default_hold_hours: e.target.value.replace(/\D/g, '') }))
                }
              />
            </div>
            <div className="field">
              <label htmlFor="hold-expire">Просроченная бронь →</label>
              <select
                id="hold-expire"
                value={settingsForm.hold_expire_to}
                onChange={(e) =>
                  setSettingsForm((s) => ({
                    ...s,
                    hold_expire_to: e.target.value as HoldExpireTo,
                  }))
                }
              >
                <option value="draft">Черновик</option>
                <option value="cancelled">Отменено</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="max-events">Макс. событий / день</label>
              <input
                id="max-events"
                className="tabular"
                value={settingsForm.max_events_per_day}
                onChange={(e) =>
                  setSettingsForm((s) => ({ ...s, max_events_per_day: e.target.value.replace(/\D/g, '') }))
                }
              />
            </div>
            <div className="field">
              <label htmlFor="max-guests">Макс. гостей / день</label>
              <input
                id="max-guests"
                className="tabular"
                value={settingsForm.max_guests_per_day}
                onChange={(e) =>
                  setSettingsForm((s) => ({ ...s, max_guests_per_day: e.target.value.replace(/\D/g, '') }))
                }
              />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Сохранить настройки
          </button>
        </form>
      </section>
    </div>
  )
}
