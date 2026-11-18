# CRMBanket

Banquet-hall CRM (single admin): calendar, clients, finances, Telegram intake.

| Layer | Path |
| --- | --- |
| Backend | [`backend/`](backend/) — Django 5 + DRF + SQLite |
| Frontend | [`frontend/`](frontend/) — React + Vite + TypeScript |
| Architecture | [`docs/architecture.md`](docs/architecture.md) |
| API contract | [`docs/internal/api-contract.json`](docs/internal/api-contract.json) |

## Backend quick start

```powershell
cd d:\crmbanket\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

Default admin after seed: `admin` / `admin123` (token printed by `seed_demo`).

If port 8000 is already in use on this machine, use another port (e.g. `8001`) and set frontend `VITE_API_BASE_URL` accordingly.

Details: [`backend/README.md`](backend/README.md).

## Frontend quick start

```powershell
cd d:\crmbanket\frontend
npm install
npm run dev
```

Details: [`frontend/README.md`](frontend/README.md).
