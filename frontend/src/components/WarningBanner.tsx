import type { ApiWarning } from '../api'

interface WarningBannerProps {
  warnings: ApiWarning[]
  className?: string
}

/** Soft conflict / density alert — wine wash, short slide-in. */
export function WarningBanner({ warnings, className = '' }: WarningBannerProps) {
  if (!warnings.length) return null
  return (
    <div className={`banner banner-warning warning-enter ${className}`.trim()} role="status">
      <ul className="warning-list">
        {warnings.map((w) => (
          <li key={`${w.code}-${w.message_ru}`}>{w.message_ru}</li>
        ))}
      </ul>
    </div>
  )
}
