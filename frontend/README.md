# Банкет CRM — Frontend

React + Vite + TypeScript admin workspace for CRMBanket. Russian UI. Talks to Django REST at `VITE_API_BASE_URL` (Token auth).

Visual system: **«Вечерний зал»** — bottle green `#1B4332`, sage-stone canvas, brass accents, fonts **Onest** + **Unbounded**.

## Screens

| Route | Purpose |
| --- | --- |
| `/login` | Admin login |
| `/calendar` | Month calendar, busy days, day sheet, period metrics |
| `/events/:id` | Event: revenue, payment (`deposit_*` / `amount_paid` / `is_fully_paid`), food expenses + staff payments |
| `/events/new` | Create event (`?date=YYYY-MM-dd`) |
| `/clients` | Client list + create |
| `/clients/:id` | Client detail |
| `/employees` | Staff CRUD (Повар / Официант / Менеджер), filter by role |
| `/stats` | Period summary, monthly hall rent, forecast / realized / upcoming |

## Setup

```bash
cd frontend
npm install
cp .env.example .env   # if needed
npm run dev            # binds 127.0.0.1:5173 (see vite.config.ts)
```

App: [http://127.0.0.1:5173](http://127.0.0.1:5173)

### Env

```
VITE_API_BASE_URL=http://127.0.0.1:8001
```

## Run with backend (wave 2)

```powershell
cd d:\crmbanket\backend
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8001
```

CORS must allow `http://127.0.0.1:5173`. Demo: **admin** / **admin123**.

## Build

```bash
npm run build
npm run preview
```

## API alignment (wave 2)

See `internal/backend-wave2-handoff.md`.

| Area | Contract |
| --- | --- |
| Employees | `/api/employees/` — `name`, `role` (`cook`\|`waiter`\|`manager`), `phone?`, `birth_date?` |
| Hall rent | `/api/hall-rents/` — `year`, `month`, `amount` |
| Event payment | `banquet_total`, `deposit_amount`, `deposit_paid_at`, `amount_paid`, `is_fully_paid` |
| Staff payouts | `/api/events/{id}/staff-payments/`, `/api/staff-payments/{id}/` |
| Expenses | `food_*` + `unexpected` only (no rent / salary_*) |
| Stats | `hall_rent_total`, `staff_payments_total`, `forecast.theory_net_profit`, `realized`, `upcoming` |

## Motions

1. Day sheet slide-up
2. Month cell stagger fade
3. Metric strip fade on period refresh
