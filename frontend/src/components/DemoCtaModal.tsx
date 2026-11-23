import { useDemo } from '../auth/DemoContext'

export function DemoCtaModal() {
  const { ctaOpen, closeCta, ctaLabel, ctaUrl } = useDemo()
  if (!ctaOpen) return null

  return (
    <div className="modal-backdrop" role="presentation" onClick={closeCta}>
      <div
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="demo-cta-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="demo-cta-title">Хотите свою копию CRMBanket?</h2>
        <p>
          Это демонстрационная витрина — данные примерные, изменения отключены. Ваш зал ставим
          отдельно (Docker в локальной сети): календарь, холды, финансы и кабинет менеджера.
        </p>
        <div className="row" style={{ gap: 8, marginTop: 16, flexWrap: 'wrap' }}>
          {ctaUrl ? (
            <a className="btn btn-primary" href={ctaUrl} target="_blank" rel="noreferrer">
              {ctaLabel}
            </a>
          ) : (
            <p className="demo-cta-fallback">
              Напишите Роберту и запросите установку или временную песочницу — ссылку пришлём в
              WhatsApp / Telegram.
            </p>
          )}
          <button type="button" className="btn btn-ghost" onClick={closeCta}>
            Закрыть
          </button>
        </div>
      </div>
    </div>
  )
}
