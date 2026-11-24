# Деплой CRMBanket на zalcrm.ru

**Сервер:** `91.132.190.170`  
**Домен:** `zalcrm.ru` (и `www`)  
**Клиентам:** `https://zalcrm.ru/demo`

## Файлы

| Файл | Куда на сервере |
| --- | --- |
| [zalcrm.env](./zalcrm.env) | `/opt/crmbanket/.env` — замените `CHANGE_ME_*` |
| [Caddyfile.zalcrm](./Caddyfile.zalcrm) | `/etc/caddy/Caddyfile` |

## Коротко

1. DNS A: `zalcrm.ru` и `www` → `91.132.190.170`
2. Clone (PAT или SSH) в `/opt/crmbanket`, `git checkout main`
3. Скопируйте `zalcrm.env` → `.env`, подставьте секреты
4. В `docker-compose.yml` лучше биндить порты на localhost: `127.0.0.1:18081:80` и `127.0.0.1:18082:8000`
5. `docker compose up --build -d` → при необходимости `seed_demo_showcase --clear`
6. Caddy → HTTPS, firewall: 22, 80, 443

Полный гайд: [../hosting-guide.md](../hosting-guide.md)
