import {
  eachDayOfInterval,
  endOfMonth,
  endOfWeek,
  format,
  isSameMonth,
  parseISO,
  startOfMonth,
  startOfWeek,
} from 'date-fns'
import { ru } from 'date-fns/locale'
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { useParams } from 'react-router-dom'
import { api, ApiError, type PublicAvailability } from '../api'

const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

/** Lightweight public free/busy — no app chrome, no PII. */
export function PublicAvailabilityPage() {
  const { token = '' } = useParams()
  const [password, setPassword] = useState('')
  const [needPassword, setNeedPassword] = useState(false)
  const [data, setData] = useState<PublicAvailability | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function load(pass?: string) {
    setLoading(true)
    setError(null)
    try {
      const res = await api.publicAvailability(token, pass)
      setData(res)
      setNeedPassword(false)
    } catch (err) {
      setData(null)
      if (err instanceof ApiError) {
        if (err.status === 401 || err.status === 403) {
          setNeedPassword(true)
          setError(err.message || 'Нужен пароль')
        } else if (err.status === 404 || err.status === 410) {
          setError('Ссылка недействительна или истекла')
        } else {
          setError(err.message)
        }
      } else {
        setError('Не удалось загрузить')
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (token) void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  const month = useMemo(() => {
    if (!data?.from) return startOfMonth(new Date())
    return startOfMonth(parseISO(data.from))
  }, [data])

  const byDate = useMemo(() => {
    const map = new Map<string, boolean>()
    for (const d of data?.days ?? []) map.set(d.date, d.busy)
    return map
  }, [data])

  const cells = useMemo(() => {
    const start = startOfWeek(startOfMonth(month), { weekStartsOn: 1 })
    const end = endOfWeek(endOfMonth(month), { weekStartsOn: 1 })
    return eachDayOfInterval({ start, end })
  }, [month])

  function onPassword(e: FormEvent) {
    e.preventDefault()
    void load(password)
  }

  return (
    <div className="public-page">
      <header className="public-header">
        <span className="brand-wordmark">Банкет CRM</span>
        <p>Свободные даты</p>
      </header>

      <main className="public-main stack">
        {loading ? <div className="banner banner-info">Загрузка…</div> : null}
        {error ? <div className="banner banner-error">{error}</div> : null}

        {needPassword ? (
          <form className="login-card stack" onSubmit={onPassword}>
            <div className="field">
              <label htmlFor="pub-pass">Пароль ссылки</label>
              <input
                id="pub-pass"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Открыть
            </button>
          </form>
        ) : null}

        {data ? (
          <section className="panel calendar-panel calendar-dense">
            <div className="calendar-header">
              <h2 style={{ margin: 0 }}>{format(month, 'LLLL yyyy', { locale: ru })}</h2>
            </div>
            <div className="row" style={{ marginBottom: 12 }}>
              <span className="chip">Свободно</span>
              <span className="chip chip-brand">Занято</span>
            </div>
            <div className="calendar-weekdays">
              {WEEKDAYS.map((d) => (
                <span key={d}>{d}</span>
              ))}
            </div>
            <div className="calendar-grid">
              {cells.map((day) => {
                const key = format(day, 'yyyy-MM-dd')
                const busy = byDate.get(key)
                const outside = !isSameMonth(day, month)
                const classes = [
                  'day-cell',
                  'day-cell-public',
                  outside ? 'outside' : '',
                  busy ? 'busy' : '',
                ]
                  .filter(Boolean)
                  .join(' ')
                return (
                  <div key={key} className={classes} aria-label={`${key}${busy ? ', занято' : ', свободно'}`}>
                    <span className="num">{format(day, 'd')}</span>
                    {busy ? <span className="dot" aria-hidden /> : null}
                  </div>
                )
              })}
            </div>
          </section>
        ) : null}
      </main>
    </div>
  )
}
