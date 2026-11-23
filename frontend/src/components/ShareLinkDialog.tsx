import { endOfMonth, format, startOfMonth } from 'date-fns'
import { useState, type FormEvent } from 'react'
import { api, ApiError, isNotFound } from '../api'

interface ShareLinkDialogProps {
  month: Date
  open: boolean
  onClose: () => void
}

function publicPath(token: string): string {
  // FE page (handoff); API fetch stays on /api/public/availability/{token}/
  return `${window.location.origin}/public/free-dates/${token}`
}

export function ShareLinkDialog({ month, open, onClose }: ShareLinkDialogProps) {
  const [ttlDays, setTtlDays] = useState('7')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [url, setUrl] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  if (!open) return null

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setCopied(false)
    try {
      const share = await api.createAvailabilityShare({
        date_from: format(startOfMonth(month), 'yyyy-MM-dd'),
        date_to: format(endOfMonth(month), 'yyyy-MM-dd'),
        ttl_days: Number(ttlDays) || 7,
        password: password.trim() || null,
      })
      const link = share.public_url || publicPath(share.token)
      setUrl(link)
    } catch (err) {
      if (isNotFound(err)) {
        setError('Ссылки на свободные даты появятся, когда backend подключит /api/availability-shares/.')
      } else {
        setError(err instanceof ApiError ? err.message : 'Не удалось создать ссылку')
      }
    } finally {
      setBusy(false)
    }
  }

  async function copy() {
    if (!url) return
    try {
      await navigator.clipboard.writeText(url)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose} role="presentation">
      <div
        className="modal-card stack"
        role="dialog"
        aria-modal="true"
        aria-label="Ссылка на свободные даты"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <h2 style={{ margin: 0, fontSize: 'var(--text-lg)' }}>Свободные даты</h2>
          <button type="button" className="btn btn-ghost btn-compact" onClick={onClose} aria-label="Закрыть">
            ✕
          </button>
        </div>
        <p style={{ margin: 0, color: 'var(--color-ink-muted)', fontSize: 'var(--text-sm)' }}>
          Публичный месяц free/busy без клиентов и сумм. Месяц:{' '}
          <strong>{format(month, 'LLLL yyyy')}</strong>
        </p>

        {error ? <div className="banner banner-error">{error}</div> : null}

        {url ? (
          <div className="stack">
            <div className="field">
              <label htmlFor="share-url">Ссылка</label>
              <input id="share-url" readOnly value={url} onFocus={(e) => e.target.select()} />
            </div>
            <button type="button" className="btn btn-primary" onClick={() => void copy()}>
              {copied ? 'Скопировано' : 'Копировать'}
            </button>
          </div>
        ) : (
          <form className="stack" onSubmit={(e) => void onSubmit(e)}>
            <div className="form-grid two">
              <div className="field">
                <label htmlFor="ttl">Срок жизни, дней</label>
                <input
                  id="ttl"
                  className="tabular"
                  inputMode="numeric"
                  value={ttlDays}
                  onChange={(e) => setTtlDays(e.target.value.replace(/\D/g, ''))}
                />
              </div>
              <div className="field">
                <label htmlFor="share-pass">Пароль (опц.)</label>
                <input
                  id="share-pass"
                  type="text"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="off"
                />
              </div>
            </div>
            <button type="submit" className="btn btn-primary" disabled={busy}>
              {busy ? 'Создаём…' : 'Создать ссылку'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
