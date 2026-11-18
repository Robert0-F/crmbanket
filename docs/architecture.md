# CRMBanket — MVP Architecture

Banquet-hall CRM for a single admin: calendar of bookings, clients, event finances, Telegram intake, and simple stats. UI language: **Russian**.

**Stack (locked)**

| Layer | Choice |
| --- | --- |
| Backend | Django 5 + Django REST Framework + SQLite (MVP) + django-environ |
| Auth | DRF Token authentication (single admin user) |
| Frontend | React + Vite + TypeScript |
| Telegram | `python-telegram-bot` v21+, long polling for local MVP; webhook documented as optional |

Backend and Frontend implement against this document and `internal/api-contract.json`. No shared runtime coupling beyond the REST contract.

---

## 1. Domain model

### 1.1 Entities (Django apps suggested: `accounts`, `crm`, `telegram_bot`)

```
User (Django auth)
  └── one admin for MVP (is_staff=True); Token via rest_framework.authtoken

Client
  id, full_name, phone, telegram_username?, notes?, created_at, updated_at
  unique soft-key: normalize(phone) when phone present

Event (Booking)
  id, client (FK),
  title?,                          # e.g. "Свадьба", "День рождения"
  starts_at (DateTime), ends_at (DateTime),
  status: draft | booked | cancelled,
  guests (PositiveInt, nullable until known),
  avg_check (Decimal, nullable),   # средний чек на гостя
  banquet_total (Decimal, nullable), # фиксированная сумма банкета
  revenue_mode: banquet_total | avg_check,  # which formula wins
  source: manual | telegram,
  telegram_chat_id?, telegram_message_id?,
  notes?,
  created_at, updated_at

ExpenseLine
  id, event (FK),
  kind: rent | food_meat | food_fruit | food_veg | food_sweet | food_grains | food_other
        | salary_<role_code> | unexpected,
  amount (Decimal >= 0),
  comment (required when kind=unexpected; optional otherwise),
  staff_role (FK nullable; set when kind starts with salary_),
  created_at, updated_at

StaffRole
  id, code (slug, unique), name_ru, is_active, sort_order
  seed MVP: waiter, cook, hostess, cleaner, manager, dj, decorator

Category (optional tags for filtering / reporting)
  id, code, name_ru, kind: event_type | expense_group | other
  Event may M2M Category (event types); ExpenseLine does not need M2M if kind covers food groups
```

### 1.2 Money & time conventions

- Currency: **RUB**, stored as `Decimal` with 2 decimal places; JSON numbers (not strings).
- Timezone: **Europe/Moscow** for display and Telegram parse defaults; store UTC in DB (`USE_TZ=True`).
- Hall capacity / multi-hall: **out of MVP** (one hall implied).

### 1.3 Derived fields (computed in serializers / services, not stored)

| Field | Rule |
| --- | --- |
| `revenue` | If `revenue_mode=banquet_total` → `banquet_total` (0 if null). If `avg_check` → `avg_check * guests` (0 if either null). |
| `expenses_total` | `sum(ExpenseLine.amount)` for the event |
| `profit` | `revenue - expenses_total` |
| `is_busy_on_calendar` | `status == booked` |

---

## 2. Statuses & calendar rules

### 2.1 Status machine

```
        create
          │
          ▼
       draft ──────► booked ──────► cancelled
          │             │                ▲
          └─────────────┴────────────────┘
               (cancel from draft or booked)
```

| Status | Meaning | Calendar |
| --- | --- | --- |
| `draft` | Tentative / incomplete | **Free** (does not block) |
| `booked` | Confirmed booking | **Busy** (blocks overlapping booked) |
| `cancelled` | Cancelled | **Free** |

Transitions allowed via `PATCH /api/events/{id}/` with `{"status": "..."}` or dedicated actions (see API). Telegram create defaults to **`booked`** if datetime + client identity parse successfully; otherwise **`draft`** with a Russian reply listing missing fields.

### 2.2 Free vs busy

- A day/slot is **busy** iff there exists an Event with `status=booked` overlapping the queried interval.
- Overlap rule (half-open): `[starts_at, ends_at)` overlaps `[q_start, q_end)` when `starts_at < q_end AND ends_at > q_start`.
- Creating/updating to `booked` **must fail** with `409 Conflict` if overlap with another `booked` event.
- `draft` and `cancelled` never conflict.
- Default event duration when only a date is given: **starts 18:00, ends 23:00** local (Moscow), overridable later.

### 2.3 Calendar API semantics for Frontend

- Month view: `GET /api/calendar/?from=YYYY-MM-DD&to=YYYY-MM-DD` returns each day with `busy: boolean` and `events: [...]` (all statuses except optionally filter).
- Frontend paints busy days distinctly; clicking opens event list / detail.

---

## 3. REST API contract

Base URL: `/api/`. Content-Type: `application/json`. Auth: header `Authorization: Token <key>` on all endpoints except `POST /api/auth/login/` and `GET /api/health/`.

Error shape (all 4xx/5xx JSON):

```json
{
  "detail": "Человекочитаемое сообщение по-русски",
  "code": "overlap" ,
  "errors": { "field": ["..."] }
}
```

`code` and `errors` optional. Use Russian `detail` for UI toast.

### 3.1 Auth

| Method | Path | Body | Response |
| --- | --- | --- | --- |
| POST | `/api/auth/login/` | `{ "username", "password" }` | `{ "token", "user": { "id", "username" } }` |
| POST | `/api/auth/logout/` | — | `{ "ok": true }` (deletes token) |
| GET | `/api/auth/me/` | — | `{ "id", "username" }` |

Bootstrap: management command or README creates admin + prints token for local Vite `.env`.

### 3.2 Clients

**Client object**

```json
{
  "id": 1,
  "full_name": "Иван Петров",
  "phone": "+79001234567",
  "telegram_username": "ivan_p",
  "notes": "",
  "created_at": "2026-11-18T10:00:00Z",
  "updated_at": "2026-11-18T10:00:00Z"
}
```

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/clients/` | Query: `q` (name/phone), `ordering`, pagination |
| POST | `/api/clients/` | Create |
| GET | `/api/clients/{id}/` | Detail |
| PATCH | `/api/clients/{id}/` | Partial update |
| DELETE | `/api/clients/{id}/` | Soft-delete optional; MVP hard-delete if no `booked` events, else 400 |

### 3.3 Events (bookings)

**Event object (read)**

```json
{
  "id": 10,
  "client": 1,
  "client_detail": {
    "id": 1,
    "full_name": "Иван Петров",
    "phone": "+79001234567"
  },
  "title": "Свадьба",
  "starts_at": "2026-12-05T15:00:00Z",
  "ends_at": "2026-12-05T20:00:00Z",
  "status": "booked",
  "guests": 80,
  "avg_check": 4500.00,
  "banquet_total": null,
  "revenue_mode": "avg_check",
  "revenue": 360000.00,
  "expenses_total": 210000.00,
  "profit": 150000.00,
  "source": "telegram",
  "notes": "",
  "categories": ["wedding"],
  "expense_lines": [],
  "created_at": "...",
  "updated_at": "..."
}
```

On list endpoints, omit nested `expense_lines` (or return counts only) for payload size; detail includes lines.

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/events/` | Filters: `status`, `from`, `to`, `client`, `q` |
| POST | `/api/events/` | Create; overlap check if status=booked |
| GET | `/api/events/{id}/` | Full detail + expenses |
| PATCH | `/api/events/{id}/` | Partial; overlap re-check on booked |
| DELETE | `/api/events/{id}/` | Prefer status→cancelled; hard delete only drafts |
| POST | `/api/events/{id}/cancel/` | Sets `cancelled` |
| POST | `/api/events/{id}/confirm/` | draft→booked with overlap check |

**Create body (minimal)**

```json
{
  "client": 1,
  "title": "Корпоратив",
  "starts_at": "2026-12-20T15:00:00Z",
  "ends_at": "2026-12-20T22:00:00Z",
  "status": "booked",
  "guests": 50,
  "avg_check": 3500,
  "revenue_mode": "avg_check"
}
```

Inline client create allowed:

```json
{
  "client": { "full_name": "Мария", "phone": "+79001112233" },
  "starts_at": "...",
  "ends_at": "...",
  "status": "draft"
}
```

### 3.4 Expense lines

| Method | Path | Body / notes |
| --- | --- | --- |
| GET | `/api/events/{id}/expenses/` | List lines for event |
| POST | `/api/events/{id}/expenses/` | `{ "kind", "amount", "comment?", "staff_role?" }` |
| PATCH | `/api/expenses/{id}/` | Update line |
| DELETE | `/api/expenses/{id}/` | Remove line |

**Expense line object**

```json
{
  "id": 5,
  "event": 10,
  "kind": "food_meat",
  "amount": 45000.00,
  "comment": "",
  "staff_role": null,
  "staff_role_detail": null
}
```

Salary example:

```json
{
  "kind": "salary_waiter",
  "amount": 15000,
  "staff_role": 1
}
```

Validation: `kind` must be one of the enum values; if `kind` starts with `salary_`, `staff_role` required and must match role `code`; if `kind=unexpected`, `comment` min length 3.

### 3.5 Staff roles & categories

| Method | Path |
| --- | --- |
| GET | `/api/staff-roles/` |
| GET | `/api/categories/?kind=event_type` |

Read-only in MVP (seeded). Admin can extend later via Django admin.

### 3.6 Calendar & stats

**GET `/api/calendar/?from=2026-12-01&to=2026-12-31`**

```json
{
  "days": [
    {
      "date": "2026-12-05",
      "busy": true,
      "events": [
        {
          "id": 10,
          "title": "Свадьба",
          "status": "booked",
          "starts_at": "...",
          "ends_at": "...",
          "client_name": "Иван Петров"
        }
      ]
    }
  ]
}
```

**GET `/api/stats/summary/?from=&to=`** (admin dashboard)

```json
{
  "period": { "from": "2026-12-01", "to": "2026-12-31" },
  "events_booked": 4,
  "events_draft": 1,
  "events_cancelled": 1,
  "revenue_total": 980000.00,
  "expenses_total": 540000.00,
  "profit_total": 440000.00,
  "expenses_by_kind": {
    "rent": 120000.00,
    "food_meat": 80000.00,
    "salary_waiter": 30000.00
  }
}
```

Stats include only `status=booked` events by default (document query `include_drafts=true` if needed).

### 3.7 Health

`GET /api/health/` → `{ "ok": true }`

### 3.8 Pagination

DRF page number: `{ "count", "next", "previous", "results": [...] }`. Default page size 20.

### 3.9 CORS / Frontend env

- Vite env: `VITE_API_BASE_URL=http://127.0.0.1:8000`
- Django CORS: allow Vite origin in MVP (`django-cors-headers`)
- Token stored in `localStorage` (acceptable for single-admin local MVP)

Machine-readable stub: [`../internal/api-contract.json`](../internal/api-contract.json).

---

## 4. Finance formulas

```
revenue =
  banquet_total                         if revenue_mode == "banquet_total"
  avg_check * guests                    if revenue_mode == "avg_check"
  0                                     if chosen inputs are null

expenses_total = Σ ExpenseLine.amount for event

profit = revenue - expenses_total
```

### 4.1 Expense kinds (canonical codes)

| Code | Russian label (UI) |
| --- | --- |
| `rent` | Аренда |
| `food_meat` | Еда: мясо |
| `food_fruit` | Еда: фрукты |
| `food_veg` | Еда: овощи |
| `food_sweet` | Еда: сладкое |
| `food_grains` | Еда: крупы |
| `food_other` | Еда: другое |
| `salary_<role>` | Зарплата: {StaffRole.name_ru} |
| `unexpected` | Непредвиденные (+ обязательный comment) |

`salary_<role>` codes mirror `StaffRole.code`, e.g. `salary_waiter`, `salary_cook`. Prefer storing both `kind` and FK `staff_role` for integrity.

### 4.2 Revenue mode UX

- Frontend: radio «Фикс. сумма банкета» vs «Средний чек × гости».
- Switching mode does not clear the other field; only the active mode feeds `revenue`.
- Backend rejects `revenue_mode=banquet_total` without `banquet_total` on confirm (`booked`) with 400; same for avg_check path needing both `avg_check` and `guests`. Drafts may omit money fields.

---

## 5. Telegram → booking flow

Process runs in a **separate Django management command** (or ASGI companion process) using long polling. It calls the same domain services as the API (no duplicate SQL).

```
Telegram update (text)
        │
        ▼
  Auth gate: chat_id ∈ TELEGRAM_ALLOWED_CHAT_IDS
        │ (else reply «Доступ запрещён»)
        ▼
  Parse message → BookingDraft DTO
        │
        ▼
  Validate required fields
        │ fail → reply Russian error + hint format
        ▼
  Upsert Client (by phone, else by full_name+create)
        │
        ▼
  Create or update Event (source=telegram)
        │ conflict booked overlap → reply conflict
        ▼
  Reply success Russian (id, date, client, status)
```

### 5.1 Parse rules (MVP, deterministic — no LLM required)

Accept Russian keyword lines / free text with these keys (case-insensitive):

| Key aliases | Field |
| --- | --- |
| клиент, имя, ФИО | `full_name` |
| телефон, тел, phone | `phone` |
| дата, день | date → `starts_at`/`ends_at` |
| время | optional start time |
| гости, человек, кол-во | `guests` |
| средний чек, чек | `avg_check` |
| сумма, банкет, итог | `banquet_total` → sets `revenue_mode=banquet_total` |
| название, тип, событие | `title` |
| заметка, комментарий | `notes` |
| статус | draft/booked (default booked) |

Date formats accepted: `ДД.ММ.ГГГГ`, `ДД.ММ.ГГ`, `ГГГГ-ММ-ДД`.  
If time omitted → 18:00–23:00 Moscow.  
If both avg_check and banquet_total present → prefer **banquet_total** mode.

Update flow: message starting with `обновить <id>` or `update <id>` patches that event.

### 5.2 Success / error replies (Russian)

Success:

```
✅ Бронь #10 создана
Клиент: Иван Петров
Дата: 05.12.2026 18:00–23:00
Статус: booked
Гостей: 80
```

Errors examples:

- `Не понял сообщение. Пример: ...`
- `Не указаны клиент и дата.`
- `Дата занята другой бронью (#7).`
- `Доступ запрещён.`

### 5.3 Webhook (optional, README only)

Document `TELEGRAM_WEBHOOK_URL` + Django view `POST /telegram/webhook/` for deploy; local MVP uses `python manage.py run_telegram_bot` (long poll).

---

## 6. Example Telegram message formats

### Example A — avg check

```
Клиент: Иван Петров
Телефон: +79001234567
Дата: 05.12.2026
Гости: 80
Средний чек: 4500
Тип: Свадьба
```

### Example B — fixed banquet total

```
имя Мария Сидорова
тел 89001112233
дата 20.12.2026
время 17:00
сумма 250000
событие Корпоратив
гости 40
```

### Example C — update + unexpected note later via API; intake draft

```
обновить 10
гости 85
средний чек 4800
заметка Нужен детский стол
```

---

## 7. Assumptions

1. **Single hall, single admin** — no multi-tenant, no role permissions matrix.
2. **Token auth** chosen over session cookies for simpler Vite SPA; CSRF not required for Token.
3. **No LLM** in Telegram parse for MVP — keyword/line parser; LLM can be a later enhancer.
4. **Overlap** only among `booked` events; drafts never block the calendar.
5. **Default slot** 18:00–23:00 Europe/Moscow when time omitted.
6. **Hard delete** of clients/events restricted; prefer `cancelled`.
7. **SQLite** is fine for MVP concurrency (local/single process); Postgres later without API change.
8. **StaffRole seed** list is fixed at migrate; new roles via Django admin, not SPA.
9. **Stats** default to booked-only events in the date range by `starts_at`.
10. **UI copy** all Russian; API `detail` errors Russian; codes remain English enums.

---

## 8. MVP feature checklist vs TZ

| # | TZ requirement | Architecture coverage | Owner |
| --- | --- | --- | --- |
| 1 | Domain: clients | `Client` model + `/api/clients/` | BE + FE |
| 2 | Domain: events/bookings | `Event` + statuses + `/api/events/` | BE + FE |
| 3 | Domain: expense lines | `ExpenseLine` + kinds enum + nested/collection routes | BE + FE |
| 4 | Domain: staff salary lines | `StaffRole` + `salary_*` kinds | BE (+ FE forms) |
| 5 | Categories | `Category` + M2M on Event; read API | BE + FE filters |
| 6 | Statuses draft / booked / cancelled | Status field + transitions + cancel/confirm | BE + FE |
| 7 | Calendar free vs busy | Busy = booked only; overlap 409; `/api/calendar/` | BE + FE |
| 8 | REST API for SPA | §3 + `internal/api-contract.json` | BE implements / FE consumes |
| 9 | Auth single admin | Token login/logout/me | BE + FE |
| 10 | Revenue = banquet_total OR avg_check×guests | `revenue_mode` + computed `revenue` | BE + FE |
| 11 | Profit = revenue − expenses | Computed on Event + stats | BE + FE |
| 12 | Expense kinds (rent, food_*, salary_*, unexpected+comment) | Canonical kind table §4.1 | BE + FE |
| 13 | Telegram → parse → validate → Client+Event | §5 flow + management command | BE (bot) |
| 14 | Telegram replies RU success/error | §5.2 | BE (bot) |
| 15 | Example message formats | §6 | Docs / bot help command |
| 16 | Admin stats | `/api/stats/summary/` | BE + FE |
| 17 | UI language Russian | FE i18n strings RU; API errors RU | FE (+ BE messages) |
| 18 | Stack Django5+DRF+SQLite+environ | Project layout README (implementers) | BE |
| 19 | React+Vite+TS frontend | SPA pages: login, calendar, clients, event detail, stats | FE |
| 20 | Long polling Telegram; webhook optional in README | §5.3 | BE |
| 21 | Local MVP runnable without waiting | Contract-first; mockable via OpenAPI-ish JSON | BE ∥ FE |

### Suggested SPA routes (Frontend)

| Route | Purpose |
| --- | --- |
| `/login` | Admin login |
| `/` or `/calendar` | Month calendar |
| `/events/:id` | Event detail: money, expenses, status |
| `/clients` | Client list / search |
| `/clients/:id` | Client + their events |
| `/stats` | Period summary |

### Suggested backend layout

```
backend/
  manage.py
  config/          # settings via django-environ
  crm/             # models, serializers, views, services (finance, overlap)
  telegram_bot/    # parser, handlers, run_telegram_bot command
  accounts/        # login views wrapping Token
```

### Parallelism

- **Frontend** can scaffold UI against `api-contract.json` with MSW/fixtures.
- **Backend** implements models → serializers → views matching the same shapes.
- **Telegram** depends only on `crm.services`; can land after Event create API exists.

---

## Open questions (non-blocking for MVP start)

1. Exact seed list of `StaffRole` / event categories beyond the defaults above — confirm with owner if needed.
2. Whether cancelled events should remain visible on the calendar (default **yes**, greyed) or hidden behind a toggle.
3. Phone normalization rules for RU numbers (`8` → `+7`) — recommended yes; confirm.
