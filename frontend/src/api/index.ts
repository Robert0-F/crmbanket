import { apiRequest } from './client'
import type {
  CalendarResponse,
  Category,
  Client,
  ClientWrite,
  Event,
  EventWrite,
  ExpenseLine,
  ExpenseLineWrite,
  LoginResponse,
  Paginated,
  StaffRole,
  StatsSummary,
  UserBrief,
} from './types'

export * from './types'
export { ApiError, getToken, setToken, getApiBaseUrl } from './client'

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
}
