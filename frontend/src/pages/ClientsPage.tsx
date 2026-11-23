import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError, type Client } from '../api'
import { useDemo } from '../auth/DemoContext'
import { EmptyState } from '../components/EmptyState'
import { formatPhone } from '../utils/format'

export function ClientsPage() {
  const { readonly, openCta } = useDemo()
  const [clients, setClients] = useState<Client[]>([])
  const [q, setQ] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [fullName, setFullName] = useState('')
  const [phone, setPhone] = useState('')
  const [notes, setNotes] = useState('')

  async function load(search = q) {
    setLoading(true)
    setError(null)
    try {
      const res = await api.listClients({ q: search || undefined, ordering: 'full_name' })
      setClients(res.results)
    } catch (err) {
      setClients([])
      setError(err instanceof ApiError ? err.message : 'Не удалось загрузить клиентов')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function onCreate(e: FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await api.createClient({
        full_name: fullName.trim(),
        phone: phone.trim() || null,
        notes: notes.trim(),
      })
      setFullName('')
      setPhone('')
      setNotes('')
      setShowForm(false)
      await load()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Не удалось создать клиента')
    }
  }

  return (
    <div className="stack">
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h1 className="page-title" style={{ margin: 0 }}>
          Клиенты
        </h1>
        {readonly ? (
          <button type="button" className="btn btn-primary" onClick={openCta}>
            Запросить свою копию
          </button>
        ) : (
          <button type="button" className="btn btn-primary" onClick={() => setShowForm((v) => !v)}>
            {showForm ? 'Скрыть' : '+ Клиент'}
          </button>
        )}
      </div>

      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault()
          void load(q)
        }}
      >
        <div className="field" style={{ flex: 1, minWidth: 200 }}>
          <label htmlFor="q">Поиск</label>
          <input
            id="q"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Имя или телефон"
          />
        </div>
        <button type="submit" className="btn btn-ghost" style={{ alignSelf: 'end' }}>
          Найти
        </button>
      </form>

      {showForm ? (
        <form className="panel stack" onSubmit={(e) => void onCreate(e)}>
          <div className="form-grid two">
            <div className="field">
              <label htmlFor="full_name">ФИО</label>
              <input
                id="full_name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="phone">Телефон</label>
              <input
                id="phone"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+79001234567"
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="notes">Заметки</label>
            <textarea id="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <button type="submit" className="btn btn-primary">
            Сохранить
          </button>
        </form>
      ) : null}

      {error ? <div className="banner banner-error">{error}</div> : null}
      {loading ? <div className="banner banner-info">Загрузка…</div> : null}

      {!loading && clients.length === 0 ? (
        <EmptyState>Клиентов пока нет</EmptyState>
      ) : (
        <div className="panel">
          {clients.map((c) => (
            <Link key={c.id} to={`/clients/${c.id}`} className="list-row">
              <div>
                <div style={{ fontWeight: 500 }}>{c.full_name}</div>
                <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-ink-muted)' }}>
                  {formatPhone(c.phone)}
                  {c.telegram_username ? ` · @${c.telegram_username}` : ''}
                </div>
              </div>
              <span className="chip">Открыть</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
