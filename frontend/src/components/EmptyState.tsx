import type { ReactNode } from 'react'

export function EmptyState({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty-state">
      <div>{children}</div>
      {action ? <div className="cta">{action}</div> : null}
    </div>
  )
}
