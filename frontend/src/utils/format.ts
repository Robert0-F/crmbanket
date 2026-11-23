import { format, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'
import type { EmployeeRole, EventStatus, ExpenseKind } from '../api/types'

const moneyFmt = new Intl.NumberFormat('ru-RU', {
  style: 'currency',
  currency: 'RUB',
  maximumFractionDigits: 0,
})

const moneyPrecise = new Intl.NumberFormat('ru-RU', {
  style: 'currency',
  currency: 'RUB',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})

export function formatMoney(value: number | null | undefined, precise = false): string {
  if (value == null || Number.isNaN(value)) return '—'
  return (precise ? moneyPrecise : moneyFmt).format(value)
}

/** Display RU phones as +7… when possible */
export function formatPhone(phone: string | null | undefined): string {
  if (!phone) return '—'
  const digits = phone.replace(/\D/g, '')
  let normalized = digits
  if (digits.length === 11 && digits.startsWith('8')) {
    normalized = `7${digits.slice(1)}`
  } else if (digits.length === 10) {
    normalized = `7${digits}`
  }
  if (normalized.length === 11 && normalized.startsWith('7')) {
    return `+7 ${normalized.slice(1, 4)} ${normalized.slice(4, 7)}-${normalized.slice(7, 9)}-${normalized.slice(9)}`
  }
  if (phone.startsWith('+')) return phone
  return phone
}

/** UI dates: ДД.ММ.ГГГГ (API stays ISO). */
export function formatDateRu(iso: string, pattern = 'dd.MM.yyyy'): string {
  return format(parseISO(iso), pattern, { locale: ru })
}

export function formatTimeRu(iso: string): string {
  return format(parseISO(iso), 'HH:mm', { locale: ru })
}

export function formatDateTimeRange(startsAt: string, endsAt: string): string {
  const start = parseISO(startsAt)
  const end = parseISO(endsAt)
  const sameDay = format(start, 'yyyy-MM-dd') === format(end, 'yyyy-MM-dd')
  if (sameDay) {
    return `${format(start, 'dd.MM.yyyy', { locale: ru })}, ${format(start, 'HH:mm')}–${format(end, 'HH:mm')}`
  }
  return `${format(start, 'dd.MM.yyyy HH:mm', { locale: ru })} – ${format(end, 'dd.MM.yyyy HH:mm', { locale: ru })}`
}

export const STATUS_LABEL: Record<EventStatus, string> = {
  draft: 'Черновик',
  hold: 'Бронь',
  booked: 'Подтверждено',
  cancelled: 'Отменено',
}

export function statusChipClass(status: EventStatus): string {
  if (status === 'booked') return 'chip chip-brand'
  if (status === 'hold') return 'chip chip-hold'
  if (status === 'cancelled') return 'chip chip-cancelled'
  return 'chip'
}

export const EXPENSE_KIND_LABEL: Record<ExpenseKind, string> = {
  rent: 'Аренда',
  food_meat: 'Еда: мясо',
  food_fruit: 'Еда: фрукты',
  food_veg: 'Еда: овощи',
  food_sweet: 'Еда: сладкое',
  food_grains: 'Еда: крупы',
  food_other: 'Еда: другое',
  salary_waiter: 'Зарплата: официант',
  salary_cook: 'Зарплата: повар',
  salary_hostess: 'Зарплата: хостес',
  salary_cleaner: 'Зарплата: уборщица',
  salary_manager: 'Зарплата: менеджер',
  salary_dj: 'Зарплата: DJ',
  salary_decorator: 'Зарплата: декоратор',
  unexpected: 'Непредвиденные',
}

export const FOOD_KINDS: ExpenseKind[] = [
  'food_meat',
  'food_fruit',
  'food_veg',
  'food_sweet',
  'food_grains',
  'food_other',
]

export const SALARY_KINDS: ExpenseKind[] = [
  'salary_waiter',
  'salary_cook',
  'salary_hostess',
  'salary_cleaner',
  'salary_manager',
  'salary_dj',
  'salary_decorator',
]

export const EMPLOYEE_ROLE_LABEL: Record<EmployeeRole, string> = {
  cook: 'Повар',
  waiter: 'Официант',
  manager: 'Менеджер',
}

export const EMPLOYEE_ROLES: EmployeeRole[] = ['cook', 'waiter', 'manager']
