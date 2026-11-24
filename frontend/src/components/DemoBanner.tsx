import { useDemo } from '../auth/DemoContext'
import { DemoCtaModal } from './DemoCtaModal'

export function DemoBanner() {
  const { mode, banner, ctaLabel, openCta } = useDemo()
  if (!mode || !banner) return null

  return (
    <>
      <div className={`demo-banner${mode === 'showcase' ? ' demo-banner-showcase' : ' demo-banner-sandbox'}`}>
        <span className="demo-banner-text">{banner}</span>
        {mode === 'showcase' ? (
          <button type="button" className="btn btn-compact demo-banner-cta" onClick={() => openCta()}>
            {ctaLabel}
          </button>
        ) : null}
      </div>
      <DemoCtaModal />
    </>
  )
}
