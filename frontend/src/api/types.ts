/** Types aligned with backend wave-2 API (employees, deposits, staff-payments, hall-rents). */

export type EventStatus = 'draft' | 'booked' | 'cancelled'
export type RevenueMode = 'banquet_total' | 'avg_check'
export type EventSource = 'manual' | 'telegram'
export type CategoryKind = 'event_type' | 'expense_group' | 'other'

/** Employee roles — labels: Повар / Официант / Менеджер */
export type EmployeeRole = 'cook' | 'waiter' | 'manager'

/** Wave-2 expense kinds (rent / salary_* rejected by API). */
export type ExpenseKind =
  | 'food_meat'
  | 'food_fruit'
  | 'food_veg'
  | 'food_sweet'
  | 'food_grains'
  | 'food_other'
  | 'unexpected'
  /** Legacy kinds may still appear in old stats aggregates */
  | 'rent'
  | 'salary_waiter'
  | 'salary_cook'
  | 'salary_hostess'
  | 'salary_cleaner'
  | 'salary_manager'
  | 'salary_dj'
  | 'salary_decorator'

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

export interface Employee {
  id: number
  name: string
  role: EmployeeRole
  role_display?: string
  phone: string | null
  birth_date: string | null
  notes?: string
  is_active?: boolean
  created_at?: string
  updated_at?: string
}

export interface EmployeeWrite {
  name: string
  role: EmployeeRole
  phone?: string | null
  birth_date?: string | null
  notes?: string
  is_active?: boolean
}

export interface EmployeeBrief {
  id: number
  name: string
  role: EmployeeRole
  role_display?: string
  is_active?: boolean
}

/** Per-event payment to a named employee (`EventStaffPayment`). */
export interface EventStaffPayment {
  id: number
  event: number
  employee: number
  employee_detail: EmployeeBrief | null
  amount: number
  comment?: string
}

export interface EventStaffPaymentWrite {
  employee: number
  amount: number
  comment?: string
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
  deposit_amount: number | null
  deposit_paid_at: string | null
  amount_paid: number | null
  is_fully_paid: boolean
  revenue_mode: RevenueMode
  revenue: number
  expenses_total: number
  staff_payments_total?: number
  profit: number
  source: EventSource
  notes: string
  categories: string[]
  expense_lines?: ExpenseLine[]
  staff_payments?: EventStaffPayment[]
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
  deposit_amount?: number | null
  deposit_paid_at?: string | null
  amount_paid?: number | null
  is_fully_paid?: boolean
  revenue_mode?: RevenueMode
  notes?: string
  categories?: string[]
  staff_payments?: EventStaffPaymentWrite[]
}

/** Monthly hall rent — `/api/hall-rents/` */
export interface MonthlyHallRent {
  id: number
  year: number
  month: number
  amount: number
  comment?: string
}

export interface MonthlyHallRentWrite {
  year: number
  month: number
  amount: number
  comment?: string
}

export interface StatsForecastBlock {
  description?: string
  statuses_included?: string[]
  events_count?: number
  expected_revenue: number
  event_expenses: number
  staff_payments: number
  hall_rent: number
  theory_net_profit: number
}

export interface StatsSplitBlock {
  description?: string
  events_booked?: number
  revenue_total?: number
  expenses_total?: number
  staff_payments_total?: number
  hall_rent_total?: number
  profit_total?: number
  expected_revenue?: number
  event_expenses?: number
  staff_payments?: number
  hall_rent?: number
  theory_net_profit?: number
}

export interface StatsSummary {
  period: { from: string; to: string }
  events_booked: number
  events_draft: number
  events_cancelled: number
  revenue_total: number
  expenses_total: number
  staff_payments_total?: number
  hall_rent_total?: number
  profit_total: number
  expenses_by_kind: Partial<Record<ExpenseKind, number>>
  forecast?: StatsForecastBlock
  realized?: StatsSplitBlock
  upcoming?: StatsSplitBlock
  include_drafts?: boolean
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
