import { holdRemainingLabel, isHoldUrgent } from '../utils/hold'

interface HoldChipProps {
  holdUntil?: string | null
  compact?: boolean
}

export function HoldChip({ holdUntil, compact }: HoldChipProps) {
  const remaining = holdRemainingLabel(holdUntil)
  const urgent = isHoldUrgent(holdUntil)
  return (
    <span className={`chip chip-hold${urgent ? ' chip-hold-urgent' : ''}`}>
      {compact ? 'Бронь' : remaining ? `Бронь · ${remaining}` : 'Бронь'}
    </span>
  )
}
