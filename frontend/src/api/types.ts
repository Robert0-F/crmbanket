/** Types aligned with docs/architecture.md + internal/api-contract.json */

export type EventStatus = 'draft' | 'booked' | 'cancelled'
export type RevenueMode = 'banquet_total' | 'avg_check'
export type EventSource = 'manual' | 'telegram'
export type CategoryKind = 'event_type' | 'expense_group' | 'other'

export type ExpenseKind =
  | 'rent'
  | 'food_meat'
  | 'food_fruit'
  | 'food_veg'
  | 'food_sweet'
  | 'food_grains'
  | 'food_other'
  | 'salary_waiter'
  | 'salary_cook'
  | 'salary_hostess'
  | 'salary_cleaner'
  | 'salary_manager'
  | 'salary_dj'
  | 'salary_decorator'
  | 'unexpected'

export interface ApiErrorBody {
  detail: string
  code?: string
  errors?: Record<string, string[]>
}

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface UserBrief {
  id: number
  username: string
}

export interface LoginResponse {
  token: string
  user: UserBrief
}

export interface Client {
  id: number
  full_name: string
  phone: string | null
  telegram_username: string | null
  notes: string
  created_at: string
  updated_at: string
}

export interface ClientBrief {
  id: number
  full_name: string
  phone: string | null
}

export interface ClientWrite {
  full_name: string
  phone?: string | null
  telegram_username?: string | null
  notes?: string
}

export interface StaffRole {
  id: number
  code: string
  name_ru: string
  is_active: boolean
  sort_order: number
}

export interface Category {
  id: number
  code: string
  name_ru: string
  kind: CategoryKind
}

export interface ExpenseLine {
  id: number
  event: number
  kind: ExpenseKind
  amount: number
  comment: string
  staff_role: number | null
  staff_role_detail: StaffRole | null
}

export interface ExpenseLineWrite {
  kind: ExpenseKind
  amount: number
  comment?: string
  staff_role?: number | null
}

export interface Event {
  id: number
  client: number
  client_detail: ClientBrief
  title: string | null
  starts_at: string
  ends_at: string
  status: EventStatus
  guests: number | null
  avg_check: number | null
  banquet_total: number | null
  revenue_mode: RevenueMode
  revenue: number
  expenses_total: number
  profit: number
  source: EventSource
  notes: string
  categories: string[]
  expense_lines?: ExpenseLine[]
  created_at: string
  updated_at: string
}

export interface EventWrite {
  client: number | ClientWrite
  title?: string | null
  starts_at: string
  ends_at: string
  status?: EventStatus
  guests?: number | null
  avg_check?: number | null
  banquet_total?: number | null
  revenue_mode?: RevenueMode
  notes?: string
  categories?: string[]
}

export interface CalendarEventBrief {
  id: number
  title: string | null
  status: EventStatus
  starts_at: string
  ends_at: string
  client_name: string
}

export interface CalendarDay {
  date: string
  busy: boolean
  events: CalendarEventBrief[]
}

export interface CalendarResponse {
  days: CalendarDay[]
}

export interface StatsSummary {
  period: { from: string; to: string }
  events_booked: number
  events_draft: number
  events_cancelled: number
  revenue_total: number
  expenses_total: number
  profit_total: number
  expenses_by_kind: Partial<Record<ExpenseKind, number>>
}
