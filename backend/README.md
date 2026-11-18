# CRMBanket Backend

Django 5 + DRF + SQLite API for banquet-hall CRM. Contract: project `docs/architecture.md` + `internal/api-contract.json`.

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
python manage.py runserver 127.0.0.1:8000
```

`seed_demo` creates:

- admin user `admin` / `admin123` (override with `--username` / `--password`)
- prints API **Token**
- StaffRole + Category seeds
- sample clients / events / expenses

Only seed dictionaries + admin:

```powershell
python manage.py seed_demo --no-demo
```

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

Frontend Vite env: `VITE_API_BASE_URL=http://127.0.0.1:8000`

## Auth

```powershell
curl -X POST http://127.0.0.1:8000/api/auth/login/ -H "Content-Type: application/json" -d "{\"username\":\"admin\",\"password\":\"admin123\"}"
```

Use header: `Authorization: Token <token>`

```powershell
curl http://127.0.0.1:8000/api/auth/me/ -H "Authorization: Token <token>"
curl -X POST http://127.0.0.1:8000/api/auth/logout/ -H "Authorization: Token <token>"
curl http://127.0.0.1:8000/api/health/
```

## Sample API calls

```powershell
$H = @{ Authorization = "Token <token>"; "Content-Type" = "application/json" }

# Clients
Invoke-RestMethod http://127.0.0.1:8000/api/clients/ -Headers $H
Invoke-RestMethod http://127.0.0.1:8000/api/clients/ -Method POST -Headers $H -Body '{"full_name":"Тест","phone":"89001230000"}'

# Events
Invoke-RestMethod "http://127.0.0.1:8000/api/events/" -Headers $H
Invoke-RestMethod "http://127.0.0.1:8000/api/calendar/?from=2026-11-01&to=2026-12-31" -Headers $H
Invoke-RestMethod "http://127.0.0.1:8000/api/stats/summary/?from=2026-11-01&to=2026-12-31" -Headers $H

# Nested expenses
Invoke-RestMethod "http://127.0.0.1:8000/api/events/1/expenses/" -Method POST -Headers $H -Body '{"kind":"rent","amount":10000}'
```

curl equivalents:

```bash
TOKEN=...
curl -H "Authorization: Token $TOKEN" "http://127.0.0.1:8000/api/stats/summary/?from=2026-11-01&to=2026-12-31"
curl -H "Authorization: Token $TOKEN" "http://127.0.0.1:8000/api/calendar/?from=2026-12-01&to=2026-12-31"
```

## Telegram bot (long polling)

```powershell
# .env must contain TELEGRAM_BOT_TOKEN
python manage.py run_telegram_bot
```

Example message:

```
Клиент: Иван Петров
Телефон: +79001234567
Дата: 05.12.2026
Гости: 80
Средний чек: 4500
Тип: Свадьба
```

Phone `8…` is normalized to `+7…` for Client upsert matching.

Update:

```
обновить 10
гости 85
средний чек 4800
```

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
python manage.py test crm telegram_bot
```

## Residual risks

- SQLite + single process: fine for local MVP; concurrent writes under load need Postgres later.
- Overlap check is application-level (race possible under parallel requests).
- Webhook view returns JSON reply text but does not itself call Telegram `sendMessage` (use long polling locally).
- Token in localStorage on SPA is acceptable only for single-admin local MVP.
