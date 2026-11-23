import { apiRequest, optionalApi } from './client'
import type {
  AvailabilityShare,
  AvailabilityShareWrite,
  CalendarResponse,
  Category,
  Client,
  ClientWrite,
  Employee,
  EmployeeRole,
  EmployeeWrite,
  Event,
  EventStaffPayment,
  EventStaffPaymentWrite,
  EventWrite,
  ExpenseLine,
  ExpenseLineWrite,
  HallSettings,
  HallSettingsWrite,
  DemoSandboxInfo,
  DemoSandboxMintResponse,
  DemoSessionResponse,
  LoginResponse,
  ManagerCreate,
  ManagerResetPassword,
  ManagerUpdate,
  ManagerUser,
  MonthlyHallRent,
  MonthlyHallRentWrite,
  Paginated,
  PublicAvailability,
  StaffDaysEmployeeDetail,
  StaffDaysOverviewDay,
  StaffDaysRow,
  StaffRole,
  StatsSummary,
  UserBrief,
} from './types'

export * from './types'
export {
  ApiError,
  getToken,
  setToken,
  getSandboxToken,
  setSandboxToken,
  getStoredDemoMode,
  setStoredDemoMode,
  getApiBaseUrl,
  isNotFound,
  optionalApi,
} from './client'

function asList<T>(data: Paginated<T> | T[]): T[] {
  return Array.isArray(data) ? data : data.results ?? []
}

export const api = {
  health: () => apiRequest<{ ok: boolean }>('/api/health/', { auth: false }),

  login: (username: string, password: string) =>
    apiRequest<LoginResponse>('/api/auth/login/', {
      method: 'POST',
      auth: false,
      body: { username, password },
    }),

  logout: () => apiRequest<{ ok: boolean }>('/api/auth/logout/', { method: 'POST' }),

  me: () => apiRequest<UserBrief>('/api/auth/me/'),

  demoSession: () =>
    apiRequest<DemoSessionResponse>('/api/demo/session/', { auth: false }),

  demoSandboxInfo: (token: string) =>
    apiRequest<DemoSandboxInfo>(`/api/demo/sandbox/${token}/`, { auth: false }),

  mintSandbox: (body?: { label?: string; ttl_hours?: number }, secret?: string) =>
    apiRequest<DemoSandboxMintResponse>('/api/demo/sandbox/', {
      method: 'POST',
      body: body ?? {},
      headers: secret ? { 'X-Demo-Sandbox-Secret': secret } : undefined,
    }),

  listClients: (params?: { q?: string; ordering?: string; page?: number }) =>
    apiRequest<Paginated<Client>>('/api/clients/', { query: params }),

  getClient: (id: number) => apiRequest<Client>(`/api/clients/${id}/`),

  createClient: (body: ClientWrite) =>
    apiRequest<Client>('/api/clients/', { method: 'POST', body }),

  updateClient: (id: number, body: Partial<ClientWrite>) =>
    apiRequest<Client>(`/api/clients/${id}/`, { method: 'PATCH', body }),

  deleteClient: (id: number) =>
    apiRequest<void>(`/api/clients/${id}/`, { method: 'DELETE' }),

  listEvents: (params?: {
    status?: string
    from?: string
    to?: string
    client?: number
    q?: string
    page?: number
    ordering?: string
  }) => apiRequest<Paginated<Event>>('/api/events/', { query: params }),

  getEvent: (id: number) => apiRequest<Event>(`/api/events/${id}/`),

  createEvent: (body: EventWrite) =>
    apiRequest<Event>('/api/events/', { method: 'POST', body }),

  updateEvent: (id: number, body: Partial<EventWrite>) =>
    apiRequest<Event>(`/api/events/${id}/`, { method: 'PATCH', body }),

  deleteEvent: (id: number) =>
    apiRequest<void>(`/api/events/${id}/`, { method: 'DELETE' }),

  cancelEvent: (id: number) =>
    apiRequest<Event>(`/api/events/${id}/cancel/`, { method: 'POST' }),

  confirmEvent: (id: number) =>
    apiRequest<Event>(`/api/events/${id}/confirm/`, { method: 'POST' }),

  listExpenses: (eventId: number) =>
    apiRequest<ExpenseLine[]>(`/api/events/${eventId}/expenses/`),

  createExpense: (eventId: number, body: ExpenseLineWrite) =>
    apiRequest<ExpenseLine>(`/api/events/${eventId}/expenses/`, {
      method: 'POST',
      body,
    }),

  updateExpense: (id: number, body: Partial<ExpenseLineWrite>) =>
    apiRequest<ExpenseLine>(`/api/expenses/${id}/`, { method: 'PATCH', body }),

  deleteExpense: (id: number) =>
    apiRequest<void>(`/api/expenses/${id}/`, { method: 'DELETE' }),

  staffRoles: () => apiRequest<StaffRole[]>('/api/staff-roles/'),

  categories: (kind?: string) =>
    apiRequest<Category[]>('/api/categories/', { query: { kind } }),

  calendar: (from: string, to: string) =>
    apiRequest<CalendarResponse>('/api/calendar/', { query: { from, to } }),

  statsSummary: (from: string, to: string, include_drafts?: boolean) =>
    apiRequest<StatsSummary>('/api/stats/summary/', {
      query: { from, to, include_drafts },
    }),

  // ——— Wave 2: employees ———

  listEmployees: async (params?: {
    role?: EmployeeRole | ''
    q?: string
    page?: number
    is_active?: boolean
  }) => {
    const data = await optionalApi(
      () =>
        apiRequest<Paginated<Employee> | Employee[]>('/api/employees/', {
          query: {
            role: params?.role || undefined,
            q: params?.q,
            page: params?.page,
            is_active: params?.is_active,
          },
        }),
      [] as Employee[],
    )
    return asList(data)
  },

  createEmployee: (body: EmployeeWrite) =>
    apiRequest<Employee>('/api/employees/', { method: 'POST', body }),

  updateEmployee: (id: number, body: Partial<EmployeeWrite>) =>
    apiRequest<Employee>(`/api/employees/${id}/`, { method: 'PATCH', body }),

  deleteEmployee: (id: number) =>
    apiRequest<void>(`/api/employees/${id}/`, { method: 'DELETE' }),

  // ——— Wave 2: event staff payments ———

  listStaffPayments: (eventId: number) =>
    apiRequest<EventStaffPayment[]>(`/api/events/${eventId}/staff-payments/`),

  createStaffPayment: (eventId: number, body: EventStaffPaymentWrite) =>
    apiRequest<EventStaffPayment>(`/api/events/${eventId}/staff-payments/`, {
      method: 'POST',
      body,
    }),

  updateStaffPayment: (id: number, body: Partial<EventStaffPaymentWrite>) =>
    apiRequest<EventStaffPayment>(`/api/staff-payments/${id}/`, {
      method: 'PATCH',
      body,
    }),

  deleteStaffPayment: (id: number) =>
    apiRequest<void>(`/api/staff-payments/${id}/`, { method: 'DELETE' }),

  // ——— Wave 2: monthly hall rent ———

  listHallRents: async (params?: { year?: number; month?: number }) => {
    const data = await optionalApi(
      () =>
        apiRequest<MonthlyHallRent[] | Paginated<MonthlyHallRent>>('/api/hall-rents/', {
          query: params,
        }),
      [] as MonthlyHallRent[],
    )
    return asList(data)
  },

  getHallRent: async (year: number, month: number) => {
    const list = await api.listHallRents({ year, month })
    return list.find((r) => r.year === year && r.month === month) ?? null
  },

  upsertHallRent: async (body: MonthlyHallRentWrite) => {
    const existing = await api.getHallRent(body.year, body.month)
    if (existing) {
      return apiRequest<MonthlyHallRent>(`/api/hall-rents/${existing.id}/`, {
        method: 'PATCH',
        body: { amount: body.amount, comment: body.comment },
      })
    }
    return apiRequest<MonthlyHallRent>('/api/hall-rents/', { method: 'POST', body })
  },

  // ——— Wave 3: managers ———

  listManagers: async () => {
    const data = await apiRequest<Paginated<ManagerUser> | ManagerUser[]>('/api/users/managers/')
    return asList(data)
  },

  createManager: (body: ManagerCreate) =>
    apiRequest<ManagerUser>('/api/users/managers/', { method: 'POST', body }),

  updateManager: (id: number, body: ManagerUpdate) =>
    apiRequest<ManagerUser>(`/api/users/managers/${id}/`, { method: 'PATCH', body }),

  resetManagerPassword: (id: number, body: ManagerResetPassword) =>
    apiRequest<{ ok: boolean }>(`/api/users/managers/${id}/reset-password/`, {
      method: 'POST',
      body,
    }),

  // ——— Wave 3 / UX polish: staff days report ———

  staffDays: async (params: { from: string; to: string; role?: EmployeeRole | '' }) => {
    return optionalApi(
      () =>
        apiRequest<StaffDaysRow[]>('/api/reports/staff-days/', {
          query: {
            from: params.from,
            to: params.to,
            role: params.role || undefined,
          },
        }),
      [] as StaffDaysRow[],
    )
  },

  staffDaysOverview: async (params: { from: string; to: string; role?: EmployeeRole | '' }) => {
    return apiRequest<StaffDaysOverviewDay[]>('/api/reports/staff-days/overview/', {
      query: {
        from: params.from,
        to: params.to,
        role: params.role || undefined,
      },
    })
  },

  staffDaysEmployee: async (
    employeeId: number,
    params: { from: string; to: string },
  ) => {
    return apiRequest<StaffDaysEmployeeDetail>(
      `/api/reports/staff-days/employee/${employeeId}/`,
      { query: { from: params.from, to: params.to } },
    )
  },

  // ——— Wave 3: hall settings ———

  getHallSettings: () =>
    optionalApi(
      () => apiRequest<HallSettings>('/api/hall-settings/'),
      null as HallSettings | null,
    ),

  updateHallSettings: (body: HallSettingsWrite) =>
    apiRequest<HallSettings>('/api/hall-settings/', { method: 'PATCH', body }),

  // ——— Wave 3: availability shares ———

  listAvailabilityShares: async () => {
    const data = await optionalApi(
      () =>
        apiRequest<Paginated<AvailabilityShare> | AvailabilityShare[]>(
          '/api/availability-shares/',
        ),
      [] as AvailabilityShare[],
    )
    return asList(data)
  },

  createAvailabilityShare: (body: AvailabilityShareWrite) =>
    apiRequest<AvailabilityShare>('/api/availability-shares/', { method: 'POST', body }),

  revokeAvailabilityShare: (id: number) =>
    apiRequest<void>(`/api/availability-shares/${id}/`, { method: 'DELETE' }),

  publicAvailability: (token: string, password?: string) =>
    apiRequest<PublicAvailability>(`/api/public/availability/${token}/`, {
      auth: false,
      query: { password: password || undefined },
    }),
}
