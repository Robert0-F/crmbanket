# CRMBanket Backend

Django 5 + DRF + SQLite API for banquet-hall CRM. Contract: project `docs/architecture.md` + `internal/api-contract.json` (wave 2 extensions below).

## Requirements

- Python 3.11+ (tested on 3.13)
- Windows / macOS / Linux

## Setup

```powershell
cd d:\crmbanket\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# edit .env — set DJANGO_SECRET_KEY, optional TELEGRAM_*
python manage.py migrate
python manage.py seed_demo
# Prefer 8001 if 8000 is busy on this machine
python manage.py runserver 127.0.0.1:8001
```

`seed_demo` creates:

- owner `admin` / `admin123` (`role=owner`; override `--username` / `--password`)
- manager `manager` / `manager123` (`role=manager`; override `--manager-username` / `--manager-password`)
- prints API **Tokens** for both
- StaffRole + Category + HallSettings seeds
- Employees, monthly hall rent, sample clients / events (incl. hold) / expenses / staff payouts / deposits

Only seed dictionaries + users:

```powershell
python manage.py seed_demo --no-demo
```

Hold expiry (Wave 3):

```powershell
python manage.py expire_holds
```

Schedule every 5–15 minutes in production; Docker entrypoint also runs it once on start.

## Environment variables

| Variable | Description |
| --- | --- |
| `DJANGO_SECRET_KEY` | Django secret |
| `DJANGO_DEBUG` | `1` / `0` (default 1) |
| `DJANGO_ALLOWED_HOSTS` | comma-separated |
| `CORS_ALLOWED_ORIGINS` | default Vite `http://localhost:5173`, `http://127.0.0.1:5173` |
| `TELEGRAM_BOT_TOKEN` | BotFather token |
| `TELEGRAM_ALLOWED_CHAT_IDS` | optional allow-list (comma-separated). Empty = allow all |
| `TELEGRAM_WEBHOOK_URL` | optional; document only for deploy |

Frontend Vite env: `VITE_API_BASE_URL=http://127.0.0.1:8001`

## Auth

```powershell
curl -X POST http://127.0.0.1:8001/api/auth/login/ -H "Content-Type: application/json" -d "{\"username\":\"admin\",\"password\":\"admin123\"}"
```

Login returns `token`, `role` (`owner`|`manager`), and `user` profile.  
Use header: `Authorization: Token <token>`

## Wave 3 roles / hold / warnings / share

See project store handoff `internal/backend-wave3-handoff.md` for the full FE contract.

| Area | Endpoints |
| --- | --- |
| Managers (owner) | `GET/POST /api/users/managers/`, `PATCH .../{id}/`, `POST .../{id}/reset-password/` |
| Staff days (owner) | `GET /api/reports/staff-days/?from=&to=&role=` |
| Hall settings | `GET/PATCH /api/hall-settings/` (PATCH owner-only) |
| Availability share | `POST/GET/DELETE /api/availability-shares/`, public `GET /api/public/availability/{token}/` |
| Hold | Event `status=hold` + `hold_expires_at`; command `expire_holds` |
| Warnings | Event write responses include `warnings[{code,message_ru}]`; booked∩booked still 409 |

Manager Token gets **403** on stats, hall-rents, expenses, staff-days, managers admin. Event detail omits P&L fields.

## Wave 2 finance changes

### Employees

`CRUD /api/employees/` — filter `?role=cook|waiter|manager`, `?is_active=true`, `?q=`.

Roles (Russian labels): `cook` Повар, `waiter` Официант, `manager` Менеджер.

### Event staff payouts (not anonymous role salaries)

- Model `EventStaffPayment`: `event`, `employee`, `amount`, `comment?`
- Nested: `GET/POST /api/events/{id}/staff-payments/`
- Top-level: `PATCH/DELETE /api/staff-payments/{id}/`
- On create/update event, optional `staff_payments: [{employee, amount, comment?}]` **replaces** the set
- Event read fields: `staff_payments` (detail), `staff_payments_total`, `profit = revenue − expenses_total − staff_payments_total`

### Expense kinds (per event)

Kept: `food_*`, `unexpected` (comment ≥ 3 chars).

**Removed:**

- `rent` — use monthly hall rent API
- `salary_*` — use `EventStaffPayment` with a concrete employee

Migration `0002_wave2_employees_rent_deposits` **deletes** old `rent` / `salary_*` expense lines (cannot map anonymous role salaries to employees). Re-enter payouts via staff payments; rent via `/api/hall-rents/`.

### Monthly hall rent

`CRUD /api/hall-rents/` — fields `year`, `month` (1–12), `amount`, `comment?`. Unique `(year, month)`. Filters `?year=&month=`.

Included in `/api/stats/summary/` as `hall_rent_total` for months overlapping `from`/`to`.

### Deposits / payment on Event

| Field | Meaning |
| --- | --- |
| `banquet_total` | Полная стоимость (when `revenue_mode=banquet_total`) |
| `deposit_amount` | Предоплата |
| `deposit_paid_at` | Дата внесения предоплаты (optional) |
| `amount_paid` | Сколько внесено всего, включая предоплату |
| `is_fully_paid` | Checkbox; auto-set `true` when `amount_paid >= revenue` on save |

### Stats / forecast

`GET /api/stats/summary/?from=&to=&include_drafts=`

| Field | Meaning |
| --- | --- |
| `revenue_total` / `expenses_total` / `staff_payments_total` / `hall_rent_total` / `profit_total` | Booked events in period + overlapping monthly rents |
| `forecast.*` | Theory from bookings (`expected_revenue`, `event_expenses`, `staff_payments`, `hall_rent`, `theory_net_profit`) — not ML |
| `realized.*` | Past booked (`starts_at <= now`) + rents for months already started |
| `upcoming.*` | Future booked + rents for remaining months |

`include_drafts=true` adds draft events into `forecast` only.

## Sample API calls

```powershell
$H = @{ Authorization = "Token <token>"; "Content-Type" = "application/json" }
$base = "http://127.0.0.1:8001"

Invoke-RestMethod "$base/api/employees/" -Headers $H
Invoke-RestMethod "$base/api/hall-rents/" -Method POST -Headers $H -Body '{"year":2026,"month":12,"amount":120000}'
Invoke-RestMethod "$base/api/events/1/staff-payments/" -Method POST -Headers $H -Body '{"employee":1,"amount":15000}'
Invoke-RestMethod "$base/api/stats/summary/?from=2026-11-01&to=2026-12-31" -Headers $H
Invoke-RestMethod "$base/api/events/1/expenses/" -Method POST -Headers $H -Body '{"kind":"food_meat","amount":10000}'
```

## Telegram bot (long polling)

```powershell
python manage.py run_telegram_bot
```

Phone `8…` is normalized to `+7…` for Client upsert matching.

### Optional webhook (deploy)

`POST /telegram/webhook/` — set webhook via Bot API to your public URL. Local MVP uses long polling.

## App layout

```
backend/
  config/           # django-environ settings
  accounts/         # login / logout / me
  crm/              # models, API, services, seed_demo
  telegram_bot/     # parser, long poll, webhook
```

## Tests

```powershell
python manage.py test crm accounts telegram_bot
```

## Residual risks

- SQLite + single process: fine for local MVP; concurrent writes under load need Postgres later.
- Overlap check is application-level (race possible under parallel requests).
- Webhook view returns JSON reply text but does not itself call Telegram `sendMessage` (use long polling locally).
- Token in localStorage on SPA is acceptable only for single-admin local MVP.
- Legacy rent/salary expense rows are dropped on migrate — restore manually if needed.
