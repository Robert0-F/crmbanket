import { differenceInHours, formatDistanceStrict, isPast, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

export function holdRemainingLabel(holdUntil: string | null | undefined): string | null {
  if (!holdUntil) return null
  const until = parseISO(holdUntil)
  if (Number.isNaN(until.getTime())) return null
  if (isPast(until)) return 'Просрочен'
  return formatDistanceStrict(until, new Date(), { locale: ru, addSuffix: false })
}

export function isHoldUrgent(holdUntil: string | null | undefined): boolean {
  if (!holdUntil) return false
  const until = parseISO(holdUntil)
  if (Number.isNaN(until.getTime()) || isPast(until)) return true
  return differenceInHours(until, new Date()) < 6
}

export function defaultHoldUntil(hours: number): string {
  const d = new Date(Date.now() + Math.max(1, hours) * 60 * 60 * 1000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function toLocalInput(iso: string): string {
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function fromLocalInput(value: string): string {
  return new Date(value).toISOString()
}
