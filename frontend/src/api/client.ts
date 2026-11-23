import type { ApiErrorBody } from './types'

const TOKEN_KEY = 'crmbanket_token'
const SANDBOX_KEY = 'crmbanket_sandbox_token'
const DEMO_MODE_KEY = 'crmbanket_demo_mode'

export function getApiBaseUrl(): string {
  // Empty / unset → same-origin relative `/api` (Docker/nginx). Never default to 127.0.0.1
  // in production builds — that breaks phone/LAN access.
  const raw = import.meta.env.VITE_API_BASE_URL
  if (raw === undefined || raw === null || String(raw).trim() === '') {
    return ''
  }
  return String(raw).replace(/\/$/, '')
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export function getSandboxToken(): string | null {
  return sessionStorage.getItem(SANDBOX_KEY)
}

export function setSandboxToken(token: string | null): void {
  if (token) sessionStorage.setItem(SANDBOX_KEY, token)
  else sessionStorage.removeItem(SANDBOX_KEY)
}

export type StoredDemoMode = 'showcase' | 'sandbox' | null

export function getStoredDemoMode(): StoredDemoMode {
  const v = sessionStorage.getItem(DEMO_MODE_KEY)
  if (v === 'showcase' || v === 'sandbox') return v
  return null
}

export function setStoredDemoMode(mode: StoredDemoMode): void {
  if (mode) sessionStorage.setItem(DEMO_MODE_KEY, mode)
  else sessionStorage.removeItem(DEMO_MODE_KEY)
}

export class ApiError extends Error {
  status: number
  code?: string
  errors?: Record<string, string[]>
  warnings?: ApiErrorBody['warnings']

  constructor(status: number, body: ApiErrorBody | string) {
    const detail = typeof body === 'string' ? body : body.detail || 'Ошибка запроса'
    super(detail)
    this.name = 'ApiError'
    this.status = status
    if (typeof body !== 'string') {
      this.code = body.code
      this.errors = body.errors
      this.warnings = body.warnings
    }
  }
}

type RequestOptions = Omit<RequestInit, 'body'> & {
  body?: unknown
  auth?: boolean
  query?: Record<string, string | number | boolean | null | undefined>
}

function buildUrl(path: string, query?: RequestOptions['query']): string {
  const base = getApiBaseUrl()
  const joined = path.startsWith('http') ? path : `${base}${path}`
  // Relative base: parse against a dummy origin, return path+search for same-origin fetch.
  const url = joined.startsWith('http')
    ? new URL(joined)
    : new URL(joined || '/', 'http://local.invalid')
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value === undefined || value === null || value === '') continue
      url.searchParams.set(key, String(value))
    }
  }
  if (joined.startsWith('http')) return url.toString()
  return `${url.pathname}${url.search}`
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, auth = true, query, headers: initHeaders, ...rest } = options
  const headers = new Headers(initHeaders)

  if (body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  if (auth) {
    const token = getToken()
    if (token) headers.set('Authorization', `Token ${token}`)
  }

  const sandbox = getSandboxToken()
  if (sandbox && !headers.has('X-Sandbox-Token')) {
    headers.set('X-Sandbox-Token', sandbox)
  }

  let response: Response
  try {
    response = await fetch(buildUrl(path, query), {
      ...rest,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, {
      detail: 'Сервер недоступен. Проверьте, что backend запущен и доступен.',
      code: 'network',
    })
  }

  if (response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  let data: unknown = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = { detail: text }
    }
  }

  if (!response.ok) {
    const errBody = (data as ApiErrorBody) || { detail: `Ошибка ${response.status}` }
    if (response.status === 401) {
      setToken(null)
    }
    throw new ApiError(response.status, errBody)
  }

  return data as T
}

/** True when the wave-2 endpoint is not mounted yet (or path missing). */
export function isNotFound(err: unknown): boolean {
  return err instanceof ApiError && err.status === 404
}

/** Run a request; on 404 return fallback instead of throwing. */
export async function optionalApi<T>(run: () => Promise<T>, fallback: T): Promise<T> {
  try {
    return await run()
  } catch (err) {
    if (isNotFound(err)) return fallback
    throw err
  }
}
