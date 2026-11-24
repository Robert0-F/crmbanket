import { useDemo } from '../auth/DemoContext'

export function DemoCtaModal() {
  const { ctaOpen, closeCta, ctaLabel, ctaUrl, ctaReason } = useDemo()
  if (!ctaOpen) return null

  const isSave = ctaReason === 'save'

  return (
    <div
      className="demo-cta-fullscreen"
      role="presentation"
      onClick={closeCta}
    >
      <div
        className="demo-cta-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="demo-cta-title"
        onClick={(e) => e.stopPropagation()}
      >
        <p className="demo-cta-brand">CRMBanket</p>
        <h2 id="demo-cta-title">
          {isSave ? 'Сохранение доступно по персональному ключу' : 'Хотите свою копию CRMBanket?'}
        </h2>
        <p>
          {isSave
            ? 'Форма заполнена — отлично. Чтобы реально сохранить событие и протестировать запись, запросите у компании (Роберт / CRMBanket) персональный ключ или ссылку доступа.'
            : 'Это демонстрационная витрина CRMBanket: календарь и отчёты можно листать, формы — заполнять. Запись в базу на витрине отключена. Для полного теста попросите у Роберта персональный ключ или ссылку.'}
        </p>
        <div className="demo-cta-actions">
          {ctaUrl ? (
            <a className="btn btn-primary" href={ctaUrl} target="_blank" rel="noreferrer">
              {ctaLabel}
            </a>
          ) : (
            <p className="demo-cta-fallback">
              Напишите Роберту (CRMBanket) в WhatsApp / Telegram и попросите персональный ключ или
              ссылку на песочницу — пришлём отдельно, без пароля на общей витрине.
            </p>
          )}
          <button type="button" className="btn btn-ghost" onClick={closeCta}>
            Продолжить просмотр
          </button>
        </div>
      </div>
    </div>
  )
}
