# CRMBanket MVP — QA acceptance report

**Date:** 2026-11-18  
**Environment:** Windows local — backend `127.0.0.1:8001`, frontend Vite `127.0.0.1:5173` (`VITE_API_BASE_URL=http://127.0.0.1:8001`), demo `admin` / `admin123`  
**Verifier:** QA worker (CRM-6)

## Verdict

MVP is **usable for local demo** against architecture §8. Core API + SPA routes work. One datetime serialization bug was **fixed** on branch `cursor/qa-datetime-z-fix-566d` (no `origin` remote — not pushed). Live Telegram bot not exercised (empty `TELEGRAM_BOT_TOKEN`); parser covered by unit tests + dry-run.

---

## Scenario results

| # | Scenario | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Admin login → workspace | **PASS** | `POST /api/auth/login/` → token; `GET /api/auth/me/` → `admin`. FE `/login` serves; routes `/calendar`, `/clients`, `/stats`, `/events/:id` present. CORS `Access-Control-Allow-Origin: http://127.0.0.1:5173`. |
| 2 | Calendar mobile-ish + desktop: busy days, click → details | **PASS** (API + UI structure) | `GET /api/calendar/?from=&to=` returns `busy` only for `booked`. Dec 2026 has busy day after QA create. FE: `MonthCalendar` + `DaySheet` (sheet mobile / panel desktop), 44px day cells, busy washes in CSS. Browser click-path not automated here; API + component wiring verified. |
| 3 | Create/edit event + guests, contacts, revenue, expenses | **PASS** | Created booked event #6 inline client «QA Клиент», guests/avg_check, categories `corporate`. Expenses: rent, food_meat, food_fruit, salary_waiter, unexpected+comment. PATCH guests 55→60; revenue/profit recomputed. Unexpected without comment → **400** RU validation. Overlap → **409** `code=overlap`. |
| 4 | Stats for a period | **PASS** with caveats | `GET /api/stats/summary/` returns revenue, expenses, profit, event counts, `expenses_by_kind`. FE MetricStrip also shows «Средний чек» (= revenue / booked count, **not** guest avg_check) and «Загрузка» (calendar: busy days %; stats page: booked share of statuses — weak proxy). No event-type category breakdown in stats API (arch §3.6 does not require it). |
| 5 | Clients list + history | **PASS** | List/search API + Clients/ClientDetail pages. History via `GET /api/events/?client=`. Note: FE sends `ordering=-starts_at` but Event API **ignores** ordering (default `starts_at` asc) — history still loads. |
| 6 | Telegram parser → booked event | **PASS** (tests + dry-run) | `manage.py test` — 12/12 then 10/10 after fix OK. Dry-run `process_text` Russian sample → `✅ Бронь #7`, status `booked`, source `telegram`, Moscow default 18:00–23:00 (UTC 15:00). **`TELEGRAM_BOT_TOKEN` empty** — live `run_telegram_bot` / webhook not run. |

---

## Architecture checklist (§8) — TZ gaps

| # | Requirement | Status | Gap |
| --- | --- | --- | --- |
| 1 | Clients | OK | — |
| 2 | Events / bookings | OK | — |
| 3 | Expense lines | OK | — |
| 4 | Staff salary lines | OK | — |
| 5 | Categories | **Partial** | BE seeded + API + M2M works. **FE EventPage has no category picker** (create via API only). |
| 6 | draft / booked / cancelled | OK | cancel/confirm actions present |
| 7 | Calendar free vs busy | OK | overlap 409 OK |
| 8 | REST for SPA | OK | — |
| 9 | Auth single admin | OK | — |
| 10 | Revenue modes | OK | — |
| 11 | Profit | OK | — |
| 12 | Expense kinds | OK | FE groups food / staff / unexpected (+ rent) |
| 13–15 | Telegram parse / RU replies / examples | OK (offline) | Token missing for live poll |
| 16 | Admin stats | OK | see scenario 4 caveats |
| 17 | UI Russian | OK | — |
| 18–19 | Stack + SPA | OK | README still mentions port **8000**; local run uses **8001** (FE `.env` correct) |
| 20 | Long poll / webhook docs | OK | command + README; token unset |
| 21 | Local runnable | OK | Backend was already on 8001; Vite must bind `127.0.0.1` (IPv4) — plain `npm run dev` on this machine bound `::1` only until restarted with `--host 127.0.0.1` |

Nothing from the checklist is **silently missing** as an unimplemented domain slice except **FE category editing** and **live Telegram** (documented token gap).

---

## Bugs found / fixed

### Fixed during QA

**False `Z` on datetimes (display +3h risk)**  
`REST_FRAMEWORK["DATETIME_FORMAT"] = "%Y-%m-%dT%H:%M:%SZ"` localized to Europe/Moscow then appended literal `Z`. DB stored correct UTC (`15:00+00` for 18:00 MSK) but JSON said `18:00:00Z`. FE `new Date(...)` then showed wrong local time.  

**Fix:** `DATETIME_FORMAT: "iso-8601"` + regression test `test_datetime_json_round_trips_instant`.  
**Branch:** `cursor/qa-datetime-z-fix-566d` @ `9914117` (local only — no git `origin`).

### Not fixed (repro / residual)

1. **Event `ordering` ignored** — `ClientDetailPage` requests `-starts_at`; BE EventViewSet has no ordering param (Clients do). Repro: compare `?client=1&ordering=-starts_at` vs without — same order.  
2. **FE cannot set event categories** — no UI control on `EventPage`.  
3. **Stats «Средний чек» / «Загрузка» semantics** diverge from banquet avg_check and true hall occupancy.  
4. **Vite host on Windows** — without `--host 127.0.0.1`, may listen on `::1` only; IPv4 clients fail. Prefer documenting `npx vite --host 127.0.0.1 --port 5173` or lock host in `vite.config.ts` to `127.0.0.1`.  
5. **README port 8000** vs this machine’s 8001.

---

## Residual risks

- Default admin password and weak `DJANGO_SECRET_KEY` in `.env`.  
- SQLite single-writer; fine for one admin, not multi-user concurrent writes.  
- No automated E2E browser suite — calendar/day-sheet UX judged from code + API.  
- Telegram allow-list empty = allow all chats once token is set (by design); tighten before real use.  
- After datetime fix, operators should hard-refresh SPA so cached responses are not used.

---

## Must-fix before real use

1. Change admin password; set a strong `DJANGO_SECRET_KEY`.  
2. Confirm SPA shows correct event times after the ISO-8601 fix (hard refresh).  
3. Set `TELEGRAM_BOT_TOKEN` + `TELEGRAM_ALLOWED_CHAT_IDS`; smoke `run_telegram_bot` with a real chat.  
4. Decide whether FE category tags are required for ops; if yes, add picker.  
5. Align README / run instructions to the port you actually use (8000 vs 8001) and Vite IPv4 host.  
6. Backup `backend/db.sqlite3` before production-like use.

---

## How to reproduce local smoke

```powershell
# Backend (already migrates + seed_demo)
cd d:\crmbanket\backend
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001

# Frontend
cd d:\crmbanket\frontend
$env:VITE_API_BASE_URL='http://127.0.0.1:8001'
npx vite --host 127.0.0.1 --port 5173

# Tests
cd d:\crmbanket\backend
.\.venv\Scripts\python.exe manage.py test crm.tests telegram_bot -v 2
```
