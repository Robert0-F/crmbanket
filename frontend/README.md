# Банкет CRM — Frontend

React + Vite + TypeScript admin workspace for CRMBanket. Russian UI. Talks to Django REST at `VITE_API_BASE_URL` (Token auth).

Visual system: **«Вечерний зал»** — bottle green `#1B4332`, sage-stone canvas, brass accents, fonts **Onest** + **Unbounded**.

## Roles (Wave 3)

Login `POST /api/auth/login/` returns `role` (`owner` | `manager`) + `user`. The app opens the matching shell:

| Shell | Nav | Notes |
| --- | --- | --- |
| **Owner** | Календарь · Клиенты · Сотрудники · Отчёты · Дни работы · Менеджеры | Metrics strip, P&L, hall rent, user-admin, hold/density settings |
| **Manager** | Календарь / События / Клиенты / Ещё (bottom-nav on mobile) | Calendar-first, create/edit events, clients, staff payments + deposit; **no** stats / forecast / hall-rent / managers / days-worked |

## Screens

| Route | Purpose | Access |
| --- | --- | --- |
| `/login` | Role-aware login | public |
| `/calendar` | Dense month calendar, day sheet, share-link CTA; owner metrics | both |
| `/events` | Event list + filters (hold/booked/…) | both (manager nav) |
| `/events/:id` | Event ops: hold + deadline, deposit, staff payments; owner P&L/expenses | both |
| `/events/new` | Create (`?date=YYYY-MM-dd`) | both |
| `/clients`, `/clients/:id` | Clients | both |
| `/employees` | Staff CRUD | owner |
| `/stats` | P&L, hall rent, forecast | owner |
| `/staff-days` | Unique work-days report | owner |
| `/managers` | Create / deactivate / reset password; hold & density settings | owner |
| `/more` | Manager profile, share link, logout | manager |
| `/public/free-dates/:token` | Public free/busy month (no app chrome, no PII) | public |

## Setup

```bash
cd frontend
npm install
cp .env.example .env   # if needed
npm run dev
```

Prefer non-standard API ports (e.g. `18081` / `18082`). See `.env.example`.

### Env

```
VITE_API_BASE_URL=http://127.0.0.1:18082
```

Empty `VITE_API_BASE_URL` → same-origin `/api` (Docker/nginx).

## Run with backend

```powershell
cd d:\crmbanket\backend
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:18082
```

Docker LAN stack: frontend via `:18081`.

Demo after `seed_demo`:

| Role | Login | Password |
| --- | --- | --- |
| Owner | `admin` | `admin123` |
| Manager | `manager` | `manager123` |

Missing Wave 3 endpoints still degrade to empty states / info banners.

## Build

```bash
npm run build
npm run preview
```

## API alignment (Wave 3)

See plan `docs/wave3-build-plan.md` and `internal/backend-wave3-handoff.md`.

| Area | Contract |
| --- | --- |
| Auth | Login/`me` include `role`; FE shells by role; BE enforces 403 |
| Managers | `/api/users/managers/`, `PATCH`, `…/reset-password/` |
| Staff days | `GET /api/reports/staff-days/?from=&to=&role=` |
| Hold | Event `status=hold`, `hold_expires_at`; settings `default_hold_hours`, `hold_expire_to` |
| Warnings | Soft `warnings[{code,message_ru}]` on write + calendar day; booked∩booked still 409 |
| Density | `max_events_per_day`, `max_guests_per_day` via `/api/hall-settings/` |
| Share | `POST /api/availability-shares/` (`date_from`/`date_to`); public `GET /api/public/availability/{token}/` |

## Motions

1. Day sheet slide-up  
2. Month cell stagger fade  
3. Conflict/warning banner slide-in  
