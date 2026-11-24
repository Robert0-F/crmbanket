/** Types aligned with Wave 3 API (roles, hold, warnings, managers, staff-days, shares). */

export type UserRole = 'owner' | 'manager'

export type EventStatus = 'draft' | 'hold' | 'booked' | 'cancelled'
export type RevenueMode = 'banquet_total' | 'avg_check'
export type EventSource = 'manual' | 'telegram'
export type CategoryKind = 'event_type' | 'expense_group' | 'other'
export type HoldExpireTo = 'draft' | 'cancelled'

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
  warnings?: ApiWarning[]
}

export interface ApiWarning {
  code: string
  message_ru: string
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
  role: UserRole
  full_name?: string | null
  is_active?: boolean
  is_demo_readonly?: boolean
}

export interface LoginResponse {
  token: string
  user: UserBrief
  role?: UserRole
}

export interface DemoSessionResponse {
  token: string
  role: UserRole
  user: UserBrief
  readonly: boolean
  banner: string
  cta_label: string
  cta_url: string
  mode: 'showcase' | 'sandbox'
}

export interface DemoSandboxInfo {
  token: string
  auth_token: string
  expires_at: string
  label: string
  mode: 'sandbox'
  readonly: boolean
  banner: string
}

export interface DemoSandboxMintResponse {
  token: string
  auth_token: string
  expires_at: string
  url_path: string
  url: string
  label: string
  ttl_hours: number
  banner: string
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
  hold_expires_at?: string | null
  hold_released_reason?: string | null
  created_by?: number | null
  created_by_name?: string | null
  guests: number | null
  avg_check: number | null
  banquet_total: number | null
  deposit_amount: number | null
  deposit_paid_at: string | null
  amount_paid: number | null
  is_fully_paid: boolean
  revenue_mode: RevenueMode
  /** Owner-only P&L fields — may be absent for manager serializers */
  revenue?: number
  expenses_total?: number
  staff_payments_total?: number
  profit?: number
  source: EventSource
  notes: string
  categories: string[]
  expense_lines?: ExpenseLine[]
  staff_payments?: EventStaffPayment[]
  warnings?: ApiWarning[]
  created_at: string
  updated_at: string
}

export interface EventWrite {
  client: number | ClientWrite
  title?: string | null
  starts_at: string
  ends_at: string
  status?: EventStatus
  hold_expires_at?: string | null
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
  utilities_amount?: number
  comment?: string
}

export interface MonthlyHallRentWrite {
  year: number
  month: number
  amount: number
  utilities_amount?: number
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
  utilities?: number
  theory_net_profit: number
}

export interface StatsSplitBlock {
  description?: string
  events_booked?: number
  revenue_total?: number
  expenses_total?: number
  staff_payments_total?: number
  hall_rent_total?: number
  utilities_total?: number
  profit_total?: number
  expected_revenue?: number
  event_expenses?: number
  staff_payments?: number
  hall_rent?: number
  utilities?: number
  theory_net_profit?: number
}

export interface StatsSummary {
  period: { from: string; to: string }
  events_booked: number
  events_draft: number
  events_cancelled: number
  events_hold?: number
  guests_total?: number
  avg_check_per_guest?: number | null
  revenue_total: number
  expenses_total: number
  staff_payments_total?: number
  hall_rent_total?: number
  utilities_total?: number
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
  hold_expires_at?: string | null
  guests?: number | null
}

export interface CalendarDay {
  date: string
  busy: boolean
  events: CalendarEventBrief[]
  guests_total?: number
  events_count?: number
  has_conflict?: boolean
  has_density_warning?: boolean
  warnings?: ApiWarning[]
}

export interface CalendarResponse {
  days: CalendarDay[]
}

/** Owner user-admin — managers */
export interface ManagerUser {
  id: number
  username: string
  full_name: string
  is_active: boolean
  role: 'manager'
  created_at?: string
}

export interface ManagerCreate {
  username: string
  full_name: string
  password: string
}

export interface ManagerUpdate {
  full_name?: string
  is_active?: boolean
}

export interface ManagerResetPassword {
  password: string
}

/** Staff days report */
export interface StaffDaysRow {
  employee_id: number
  name: string
  role: EmployeeRole
  days_count: number
  dates: string[]
  earnings_total?: number | string
}

export interface StaffDayStaffEntry {
  employee_id: number
  name: string
  role: EmployeeRole
  role_display?: string
  amount: number | string
}

export interface StaffDaysOverviewDay {
  date: string
  staff_count: number
  earnings_total: number | string
  staff: StaffDayStaffEntry[]
}

export interface StaffDaysEmployeeEvent {
  event_id: number
  title: string
  amount: number | string
}

export interface StaffDaysEmployeeDate {
  date: string
  amount: number | string
  events: StaffDaysEmployeeEvent[]
}

export interface StaffDaysEmployeeDetail {
  employee_id: number
  name: string
  role: EmployeeRole
  role_display?: string
  is_active: boolean
  days_count: number
  earnings_total: number | string
  dates: StaffDaysEmployeeDate[]
}

export interface HallSettings {
  default_hold_hours: number
  hold_expire_to: HoldExpireTo
  max_events_per_day: number
  max_guests_per_day: number
}

export interface HallSettingsWrite {
  default_hold_hours?: number
  hold_expire_to?: HoldExpireTo
  max_events_per_day?: number
  max_guests_per_day?: number
}

export interface AvailabilityShare {
  id: number
  token: string
  date_from: string
  date_to: string
  expires_at: string
  has_password?: boolean
  public_path?: string
  public_url?: string
  created_at?: string
  revoked_at?: string | null
}

export interface AvailabilityShareWrite {
  date_from: string
  date_to: string
  ttl_days?: number
  password?: string | null
}

export interface PublicAvailabilityDay {
  date: string
  busy: boolean
}

export interface PublicAvailability {
  from: string
  to: string
  expires_at?: string
  days: PublicAvailabilityDay[]
}
