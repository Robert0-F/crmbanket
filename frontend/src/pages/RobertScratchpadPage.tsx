import { useCallback, useEffect, useRef, useState } from 'react'
import { getApiBaseUrl } from '../api/client'

const SCRATCHPAD_ENDPOINT = '/api/public/scratchpad/robert-2026-11-30/'
const AUTOSAVE_DELAY_MS = 1200

type SaveState = 'idle' | 'dirty' | 'saving' | 'saved' | 'error'

interface ScratchpadResponse {
  slug: string
  content: string
  updated_at: string | null
}

function formatMoscowTime(iso: string | null): string | null {
  if (!iso) return null
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return null
  return new Intl.DateTimeFormat('ru-RU', {
    timeZone: 'Europe/Moscow',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).format(date)
}

function endpointUrl(): string {
  const base = getApiBaseUrl()
  return `${base}${SCRATCHPAD_ENDPOINT}`
}

export function RobertScratchpadPage() {
  const [content, setContent] = useState('')
  const [loading, setLoading] = useState(true)
  const [saveState, setSaveState] = useState<SaveState>('idle')
  const [savedAt, setSavedAt] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const contentRef = useRef('')
  const lastSavedRef = useRef('')
  const versionRef = useRef(0)
  const timerRef = useRef<number | null>(null)
  const copyTimerRef = useRef<number | null>(null)

  const clearAutosaveTimer = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current)
      timerRef.current = null
    }
  }, [])

  const loadFromServer = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(endpointUrl(), {
        method: 'GET',
        headers: { Accept: 'application/json' },
        cache: 'no-store',
      })
      if (!res.ok) {
        throw new Error(`Ошибка загрузки (${res.status})`)
      }
      const data = (await res.json()) as ScratchpadResponse
      const nextText = typeof data.content === 'string' ? data.content : ''
      clearAutosaveTimer()
      versionRef.current += 1
      contentRef.current = nextText
      lastSavedRef.current = nextText
      setContent(nextText)
      setSavedAt(data.updated_at ?? null)
      setSaveState(data.updated_at ? 'saved' : 'idle')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не удалось загрузить текст')
    } finally {
      setLoading(false)
    }
  }, [clearAutosaveTimer])

  const saveToServer = useCallback(
    async (textToSave: string, version: number) => {
      clearAutosaveTimer()
      setSaveState('saving')
      setError(null)
      try {
        const res = await fetch(endpointUrl(), {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
          },
          body: JSON.stringify({ content: textToSave }),
        })
        if (!res.ok) {
          let detail = `Ошибка сохранения (${res.status})`
          try {
            const body = (await res.json()) as { detail?: string }
            if (body?.detail) detail = body.detail
          } catch {
            /* ignore json parse error */
          }
          throw new Error(detail)
        }
        const data = (await res.json()) as ScratchpadResponse
        lastSavedRef.current = textToSave
        setSavedAt(data.updated_at ?? new Date().toISOString())
        if (versionRef.current === version) {
          setSaveState('saved')
        }
      } catch (err) {
        if (versionRef.current === version) {
          setSaveState('error')
        }
        setError(err instanceof Error ? err.message : 'Не удалось сохранить')
      }
    },
    [clearAutosaveTimer],
  )

  useEffect(() => {
    const prevTitle = document.title
    document.title = 'Robert 30.11.2026'

    const meta = document.createElement('meta')
    meta.name = 'robots'
    meta.content = 'noindex, nofollow'
    document.head.appendChild(meta)

    void loadFromServer()

    return () => {
      document.title = prevTitle
      meta.remove()
      clearAutosaveTimer()
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current)
      }
    }
  }, [loadFromServer, clearAutosaveTimer])

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault()
        if (!loading) {
          void saveToServer(contentRef.current, versionRef.current)
        }
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [loading, saveToServer])

  useEffect(() => {
    function onBeforeUnload(e: BeforeUnloadEvent) {
      if (saveState === 'dirty' || saveState === 'saving') {
        e.preventDefault()
      }
    }
    window.addEventListener('beforeunload', onBeforeUnload)
    return () => window.removeEventListener('beforeunload', onBeforeUnload)
  }, [saveState])

  function handleChange(nextValue: string) {
    contentRef.current = nextValue
    setContent(nextValue)
    setError(null)
    versionRef.current += 1
    const nextVersion = versionRef.current

    if (nextValue === lastSavedRef.current && savedAt) {
      clearAutosaveTimer()
      setSaveState('saved')
      return
    }

    setSaveState('dirty')
    clearAutosaveTimer()
    timerRef.current = window.setTimeout(() => {
      void saveToServer(contentRef.current, nextVersion)
    }, AUTOSAVE_DELAY_MS)
  }

  function handleManualSave() {
    if (loading) return
    void saveToServer(contentRef.current, versionRef.current)
  }

  function handleRefresh() {
    if (
      (saveState === 'dirty' || saveState === 'error') &&
      !window.confirm('Есть несохранённые изменения. Загрузить версию с сервера?')
    ) {
      return
    }
    void loadFromServer()
  }

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(contentRef.current)
      setCopied(true)
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current)
      }
      copyTimerRef.current = window.setTimeout(() => setCopied(false), 1800)
    } catch {
      setError('Не удалось скопировать в буфер обмена')
    }
  }

  const formattedTime = formatMoscowTime(savedAt)
  const lineCount = content.length === 0 ? 0 : content.split('\n').length

  let statusText = 'Пока не сохранялось'
  let statusClass = 'scratchpad-status'
  if (loading) {
    statusText = 'Загрузка…'
  } else if (saveState === 'saving') {
    statusText = 'Сохранение…'
  } else if (saveState === 'error') {
    statusText = 'Ошибка сохранения'
    statusClass = 'scratchpad-status scratchpad-status-error'
  } else if (saveState === 'dirty') {
    statusText = 'Есть несохранённые изменения…'
    statusClass = 'scratchpad-status scratchpad-status-dirty'
  } else if (saveState === 'saved' && formattedTime) {
    statusText = `Сохранено · ${formattedTime} МСК`
    statusClass = 'scratchpad-status scratchpad-status-saved'
  }

  return (
    <div className="scratchpad-page">
      <header className="scratchpad-header">
        <div className="scratchpad-title-group">
          <h1 className="scratchpad-title">Robert 30.11.2026</h1>
          <span className={statusClass} role="status" aria-live="polite">
            {statusText}
          </span>
        </div>

        <div className="scratchpad-actions">
          <button
            type="button"
            className="btn btn-ghost btn-compact"
            onClick={handleRefresh}
            disabled={loading || saveState === 'saving'}
          >
            Обновить
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-compact"
            onClick={() => void handleCopy()}
            disabled={loading || content.length === 0}
          >
            {copied ? 'Скопировано' : 'Копировать'}
          </button>
          <button
            type="button"
            className="btn btn-primary btn-compact"
            onClick={handleManualSave}
            disabled={loading || saveState === 'saving'}
          >
            {saveState === 'saving' ? 'Сохранение…' : 'Сохранить'}
          </button>
        </div>
      </header>

      {error ? (
        <div className="scratchpad-error" role="alert">
          {error}
        </div>
      ) : null}

      <main className="scratchpad-main">
        <textarea
          className="scratchpad-editor"
          value={content}
          onChange={(e) => handleChange(e.target.value)}
          disabled={loading}
          spellCheck={false}
          autoCapitalize="off"
          autoCorrect="off"
          placeholder="Вставьте текст или код…"
          aria-label="Текстовый редактор Robert 30.11.2026"
        />
      </main>

      <footer className="scratchpad-footer">
        <span className="tabular">
          {lineCount} строк · {content.length} симв.
        </span>
        <span>Автосохранение · Ctrl+S</span>
      </footer>
    </div>
  )
}
