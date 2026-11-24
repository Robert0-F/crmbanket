import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import {
  api,
  getStoredDemoMode,
  setSandboxToken,
  setStoredDemoMode,
  setToken,
  type UserBrief,
} from '../api'

export type DemoMode = 'showcase' | 'sandbox' | null
export type DemoCtaReason = 'general' | 'save'

interface DemoState {
  mode: DemoMode
  readonly: boolean
  banner: string | null
  ctaLabel: string
  ctaUrl: string
  ctaOpen: boolean
  ctaReason: DemoCtaReason
  openCta: (reason?: DemoCtaReason) => void
  closeCta: () => void
  enterShowcase: () => Promise<UserBrief>
  enterSandbox: (token: string) => Promise<UserBrief>
  clearDemo: () => void
}

const DemoContext = createContext<DemoState | null>(null)

const DEFAULT_CTA = 'Запросить персональный ключ'
const SHOWCASE_BANNER = 'Демо-витрина CRMBanket · можно смотреть и пробовать формы'

export function DemoProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<DemoMode>(() => getStoredDemoMode())
  const [readonly, setReadonly] = useState(() => getStoredDemoMode() === 'showcase')
  const [banner, setBanner] = useState<string | null>(() =>
    getStoredDemoMode() === 'showcase'
      ? SHOWCASE_BANNER
      : getStoredDemoMode() === 'sandbox'
        ? 'Песочница CRMBanket · временная копия, можно менять'
        : null,
  )
  const [ctaLabel, setCtaLabel] = useState(DEFAULT_CTA)
  const [ctaUrl, setCtaUrl] = useState('')
  const [ctaOpen, setCtaOpen] = useState(false)
  const [ctaReason, setCtaReason] = useState<DemoCtaReason>('general')

  const clearDemo = useCallback(() => {
    setMode(null)
    setReadonly(false)
    setBanner(null)
    setCtaLabel(DEFAULT_CTA)
    setCtaUrl('')
    setCtaOpen(false)
    setCtaReason('general')
    setStoredDemoMode(null)
    setSandboxToken(null)
  }, [])

  const enterShowcase = useCallback(async () => {
    const session = await api.demoSession()
    setSandboxToken(null)
    setToken(session.token)
    setStoredDemoMode('showcase')
    setMode('showcase')
    setReadonly(true)
    setBanner(session.banner || SHOWCASE_BANNER)
    setCtaLabel(session.cta_label || DEFAULT_CTA)
    setCtaUrl(session.cta_url || '')
    return { ...session.user, role: session.role || session.user.role, is_demo_readonly: true }
  }, [])

  const enterSandbox = useCallback(async (token: string) => {
    const info = await api.demoSandboxInfo(token)
    setSandboxToken(info.token)
    setToken(info.auth_token)
    setStoredDemoMode('sandbox')
    setMode('sandbox')
    setReadonly(false)
    setBanner(info.banner || 'Песочница CRMBanket · временная копия, можно менять')
    setCtaLabel(DEFAULT_CTA)
    setCtaUrl('')
    const me = await api.me()
    return me
  }, [])

  const openCta = useCallback((reason: DemoCtaReason = 'general') => {
    setCtaReason(reason)
    setCtaOpen(true)
  }, [])

  const value = useMemo(
    () => ({
      mode,
      readonly,
      banner,
      ctaLabel,
      ctaUrl,
      ctaOpen,
      ctaReason,
      openCta,
      closeCta: () => setCtaOpen(false),
      enterShowcase,
      enterSandbox,
      clearDemo,
    }),
    [mode, readonly, banner, ctaLabel, ctaUrl, ctaOpen, ctaReason, openCta, enterShowcase, enterSandbox, clearDemo],
  )

  return <DemoContext.Provider value={value}>{children}</DemoContext.Provider>
}

export function useDemo(): DemoState {
  const ctx = useContext(DemoContext)
  if (!ctx) throw new Error('useDemo outside DemoProvider')
  return ctx
}
