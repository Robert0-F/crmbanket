# CRMBanket

Banquet-hall CRM (single admin): calendar, clients, finances, Telegram intake.

| Layer | Path |
| --- | --- |
| Backend | [`backend/`](backend/) — Django 5 + DRF + SQLite |
| Frontend | [`frontend/`](frontend/) — React + Vite + TypeScript |
| Architecture | [`docs/architecture.md`](docs/architecture.md) |
| API contract | [`docs/internal/api-contract.json`](docs/internal/api-contract.json) |

## Docker (recommended — PC + phone on same Wi‑Fi)

One public entry: **http://\<host\>:18081** (nginx serves the SPA and proxies `/api` to Django). Optional backend debug port: **18082**. Host ports are non-standard (not 8000 / 5173 / 80 / 3000).

```powershell
cd d:\crmbanket
copy .env.example .env
# edit .env — at least DJANGO_SECRET_KEY
docker compose up --build
```

Then open:

- **This PC:** [http://127.0.0.1:18081](http://127.0.0.1:18081) or [http://localhost:18081](http://localhost:18081)
- **Public sales demo (no password):** [http://127.0.0.1:18081/demo](http://127.0.0.1:18081/demo) — busy Nov/Dec 2026 calendar; Save shows key CTA (no writes on showcase)
- **Publish on VPS + domain (zalcrm.ru):** [docs/hosting-guide.md](./docs/hosting-guide.md) — one sequential SSH guide; create `/opt/crmbanket/.env` on the server only
- **Health:** `curl http://127.0.0.1:18081/api/health/`
- **Owner login (ops only):** `admin` / `admin123` — do **not** share in sales blasts

SQLite lives in the named volume `crm_sqlite` (`DJANGO_DB_PATH=/data/db.sqlite3`). Migrate + `seed_demo_showcase` run in the backend entrypoint.

Share with prospects: `http://<host>:18081/demo`. Optional writable sandbox: set `DEMO_SANDBOX_SECRET` in `.env`, then `POST /api/demo/sandbox/` (see runbook).

The browser calls **relative `/api`** (same host:port as the page). Do **not** bake `127.0.0.1` into `VITE_API_BASE_URL` for the Docker image — that breaks phones (they would call themselves).

### Open from your phone (same Wi‑Fi)

1. On the PC, find the LAN IPv4:

```powershell
ipconfig
```

Look for `IPv4 Address` under your Wi‑Fi / Ethernet adapter (e.g. `192.168.1.42`).

2. Allow inbound TCP **18081** in Windows Firewall (once):

```powershell
New-NetFirewallRule -DisplayName "CRMBanket 18081" -Direction Inbound -Protocol TCP -LocalPort 18081 -Action Allow
```

(Optional debug API:)

```powershell
New-NetFirewallRule -DisplayName "CRMBanket 18082" -Direction Inbound -Protocol TCP -LocalPort 18082 -Action Allow
```

3. On the phone browser open: `http://192.168.x.x:18081` (use your PC’s IPv4).

4. If Django admin complains about CSRF from the LAN origin, add it to `.env`:

```env
CSRF_TRUSTED_ORIGINS=http://localhost:18081,http://127.0.0.1:18081,http://192.168.1.42:18081
```

then `docker compose up -d --force-recreate backend`.

LAN URL hint: replace `192.168.1.42` with your `ipconfig` address → `http://192.168.1.42:18081`.

### Compose ports

| Service | Container | Host publish |
| --- | --- | --- |
| frontend (nginx SPA + `/api` proxy) | `:80` | `0.0.0.0:18081` |
| backend (gunicorn, optional) | `:8000` | `0.0.0.0:18082` |

Stop: `docker compose down`. Wipe DB volume: `docker compose down -v`.

---

## Backend quick start (without Docker)

```powershell
cd d:\crmbanket\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo_showcase
python manage.py runserver 127.0.0.1:18082
```

Default admin after seed: `admin` / `admin123`. Public showcase: open the SPA `/demo` (or `GET /api/demo/session/`). Reseed: `python manage.py seed_demo_showcase --clear`.

Details: [`backend/README.md`](backend/README.md).

## Frontend quick start (without Docker)

```powershell
cd d:\crmbanket\frontend
npm install
# local Vite → API on 18082 (or your runserver port)
# set in frontend/.env: VITE_API_BASE_URL=http://127.0.0.1:18082
npm run dev
```

Details: [`frontend/README.md`](frontend/README.md).
