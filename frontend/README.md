# Банкет CRM — Frontend

React + Vite + TypeScript admin workspace for CRMBanket. Russian UI. Talks to Django REST at `VITE_API_BASE_URL` (Token auth).

Visual system: **«Вечерний зал»** — bottle green `#1B4332`, sage-stone canvas, brass accents, fonts **Onest** + **Unbounded** (see project design-system).

## Screens

| Route | Purpose |
| --- | --- |
| `/login` | Admin login |
| `/calendar` | Month calendar, busy days, day sheet, period metrics |
| `/events/:id` | Event detail / edit, revenue modes, expenses |
| `/events/new` | Create event (`?date=YYYY-MM-DD`) |
| `/clients` | Client list + create |
| `/clients/:id` | Client detail, notes, event history |
| `/stats` | Period summary (month / half-year / custom) |

## Setup

```bash
cd frontend
npm install
cp .env.example .env   # if needed
npm run dev
```

App: [http://127.0.0.1:5173](http://127.0.0.1:5173)

### Env

```
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Token is stored in `localStorage` (`crmbanket_token`).

## Run with backend

1. Start Django (from repo `backend/`): migrate, create admin/token as in backend README, then:

   ```bash
   python manage.py runserver 127.0.0.1:8000
   ```

2. CORS: allow Vite origin `http://127.0.0.1:5173` (and `http://localhost:5173`) via `django-cors-headers` — required for browser calls.

3. Start frontend: `npm run dev`.

4. Log in with the admin username/password from backend bootstrap.

If the API is down, the UI shows Russian network/error banners and empty states; typed client matches `docs/architecture.md` + `internal/api-contract.json`.

## Build

```bash
npm run build
npm run preview
```

## API alignment (MVP)

- Auth: `POST /api/auth/login/`, logout, me — `Authorization: Token <key>`
- Calendar: `GET /api/calendar/?from=&to=` — busy = `booked`; **cancelled** events still listed and shown greyed
- Events / expenses / clients / `GET /api/stats/summary/?from=&to=`
- Phones displayed as normalized `+7 …` when possible
- Expense kinds: rent, food_*, salary_*, unexpected (+ comment)

## Motions

1. Day sheet slide-up (`--duration-sheet`)
2. Month cell stagger fade on month change
3. Metric strip fade/translate on period refresh
