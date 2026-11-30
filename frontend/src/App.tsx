import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { OwnerRoute, ProtectedRoute } from './components/ProtectedRoute'
import { CalendarPage } from './pages/CalendarPage'
import { ClientDetailPage } from './pages/ClientDetailPage'
import { ClientsPage } from './pages/ClientsPage'
import { DemoBootPage, SandboxBootPage } from './pages/DemoBootPage'
import { EmployeesPage } from './pages/EmployeesPage'
import { EventPage } from './pages/EventPage'
import { EventsPage } from './pages/EventsPage'
import { LoginPage } from './pages/LoginPage'
import { ManagersPage } from './pages/ManagersPage'
import { MorePage } from './pages/MorePage'
import { PublicAvailabilityPage } from './pages/PublicAvailabilityPage'
import { RobertScratchpadPage } from './pages/RobertScratchpadPage'
import { StaffDaysPage } from './pages/StaffDaysPage'
import { StatsPage } from './pages/StatsPage'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/demo" element={<DemoBootPage />} />
      <Route path="/sandbox/:token" element={<SandboxBootPage />} />
      <Route path="/public/free-dates/:token" element={<PublicAvailabilityPage />} />
      <Route path="/public/availability/:token" element={<PublicAvailabilityPage />} />
      <Route path="/robert-2026-11-30" element={<RobertScratchpadPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route path="/" element={<Navigate to="/calendar" replace />} />
          <Route path="/calendar" element={<CalendarPage />} />
          <Route path="/events" element={<EventsPage />} />
          <Route path="/events/:id" element={<EventPage />} />
          <Route path="/clients" element={<ClientsPage />} />
          <Route path="/clients/:id" element={<ClientDetailPage />} />
          <Route path="/more" element={<MorePage />} />

          <Route element={<OwnerRoute />}>
            <Route path="/employees" element={<EmployeesPage />} />
            <Route path="/stats" element={<StatsPage />} />
            <Route path="/staff-days" element={<StaffDaysPage />} />
            <Route path="/managers" element={<ManagersPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/calendar" replace />} />
    </Routes>
  )
}
