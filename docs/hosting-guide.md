# CRMBanket — публикация демо на сервере и домене

Для соло-оператора: поднять публичную витрину, чтобы клиенты открывали демо в интернете по своей ссылке (без пароля → `/demo`).

**Локально на ПК** по-прежнему порты `18081` / `18082` (см. [demo-runbook.md](./demo-runbook.md)).  
**На VPS** обычно слушают `80`/`443` через reverse proxy; контейнеры внутри могут оставаться на своих портах.

**Продакшен Роберта:** домен `zalcrm.ru`, IP `91.132.190.170`.  
Готовые файлы: [docs/deploy/](./deploy/) (`zalcrm.env`, `Caddyfile.zalcrm`).  
Секреты (`DJANGO_SECRET_KEY`, `DEMO_SANDBOX_SECRET`) в `.env` замените сами — в репозиторий с реальными значениями не коммитьте.

---

## Что понадобится

- VPS / сервер с Docker + Docker Compose
- Домен (или поддомен), DNS A-запись на `<SERVER_IP>`
- Доступ по SSH
- Репозиторий (на выбор):
  - **GitHub (удобно на VPS):** `https://github.com/Robert0-F/crmbanket.git` (private)
  - **Origin:** `https://origin.cursor.com/robertprog/crmbanket.git` (private)

---

## 1. DNS

В панели регистратора домена:

| Тип | Имя | Значение |
| --- | --- | --- |
| A | `demo` (или `@`) | `<SERVER_IP>` |

Подождите распространения DNS (часто минуты, иногда до часа). Проверка с ПК:

```powershell
nslookup demo.example.com
```

---

## 2. Клон на сервере

Репозиторий **private**. GitHub **не принимает пароль аккаунта** для `git clone` — только Personal Access Token (PAT) или SSH. Ошибка `Password authentication is not supported` = ввели пароль от сайта, нужен токен.

```bash
ssh user@<SERVER_IP>
sudo mkdir -p /opt/crmbanket && sudo chown "$USER" /opt/crmbanket
cd /opt/crmbanket
```

### Вариант A — GitHub HTTPS + PAT (чаще всего)

1. GitHub → **Settings** → **Developer settings** → **Personal access tokens**  
   - Classic: scope **`repo`**, или  
   - Fine-grained: репозиторий `crmbanket`, permission **Contents: Read**.
2. На сервере:

```bash
git clone https://github.com/Robert0-F/crmbanket.git .
# Username: Robert0-F
# Password: вставьте PAT (не пароль от GitHub)
```

Токен в чат и в `.env` / git не класть. Для повторных `git pull` удобнее credential helper или SSH.

### Вариант A2 — GitHub SSH

```bash
ssh-keygen -t ed25519 -C "crmbanket-vps" -f ~/.ssh/crmbanket_deploy -N ""
cat ~/.ssh/crmbanket_deploy.pub
# → GitHub → Settings → SSH and GPG keys → New SSH key
# или Deploy key на репозитории Robert0-F/crmbanket (read-only)

git clone git@github.com:Robert0-F/crmbanket.git .
```

### Вариант B — Origin

```bash
# git clone https://origin.cursor.com/robertprog/crmbanket.git .
# учётные данные Cursor / Origin, либо rsync с ПК
```

После клона:

```bash
git checkout main   # или cursor/staff-pay-hosting-33ef
```

---

## 3. Env

```bash
cp .env.example .env
nano .env   # или vim
```

Минимум для публичной витрины:

| Переменная | Значение |
| --- | --- |
| `DJANGO_SECRET_KEY` | длинная случайная строка |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_ALLOWED_HOSTS` | `demo.example.com,localhost` |
| `CSRF_TRUSTED_ORIGINS` | `https://demo.example.com` |
| `DEMO_SHOWCASE_ENABLED` | `1` |
| `DEMO_CONTACT_URL` | ссылка WhatsApp/Telegram (кнопка CTA) |
| `DEMO_CONTACT_LABEL` | например `Запросить персональный ключ` |
| `DEMO_SANDBOX_SECRET` | секрет только для вас (опционально, песочницы) |
| `VITE_API_BASE_URL` | **пусто** (same-origin `/api` через nginx в образе frontend) |

Пароли `admin` / `admin123` в клиентские рассылки **не** класть — только `/demo`.

---

## 4. Docker Compose на сервере

В репозитории compose уже публикует:

- frontend (SPA + proxy `/api`) → хост `18081`
- backend → хост `18082`

На публичном сервере удобнее **не** открывать `18081` наружу, а поставить Caddy/Nginx на `443` и проксировать на `127.0.0.1:18081`.

Пример правки только для сервера (опционально) — в `docker-compose.yml` оставить:

```yaml
ports:
  - "127.0.0.1:18081:80"   # frontend только localhost
  - "127.0.0.1:18082:8000" # backend debug только localhost
```

Запуск:

```bash
cd /opt/crmbanket
docker compose up --build -d
docker compose exec backend python manage.py seed_demo_showcase --clear
docker compose ps
curl -sI http://127.0.0.1:18081/demo
```

Entrypoint сам делает migrate + `seed_demo_showcase` (идемпотентно). `--clear` — когда нужно перезалить витрину «с нуля».

---

## 5. HTTPS (Caddy — самый короткий путь)

Установите [Caddy](https://caddyserver.com/) на хост. `Caddyfile`:

```
demo.example.com {
    reverse_proxy 127.0.0.1:18081
}
```

```bash
sudo systemctl enable --now caddy
# или: caddy run --config /etc/caddy/Caddyfile
```

Caddy сам возьмёт Let's Encrypt, если DNS уже указывает на сервер и порты `80`/`443` свободны снаружи.

**Nginx** (если привычнее): `proxy_pass http://127.0.0.1:18081;` + certbot.

---

## 6. Firewall

Открыть снаружи только:

- `22` (SSH, по возможности ограничить своим IP)
- `80` и `443` (для Caddy/Nginx)

**Не** публиковать `18081`/`18082` в интернет, если уже есть reverse proxy.

```bash
# пример ufw
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

---

## 7. Проверка для клиента

Публичная ссылка:

`https://demo.example.com/demo`

Ожидание:

1. Без логина/пароля → кабинет календаря  
2. Ноябрь/декабрь плотные, отчёты и персонал заполнены  
3. Создать → Сохранить → полноэкранный CTA «запросите ключ у Роберта»  
4. Запись на витрине не сохраняется (`demo_readonly`)

Владельцу зала: `https://demo.example.com/login` (не светить в рассылках).

---

## 8. Обновление с git

```bash
cd /opt/crmbanket
git fetch origin
git checkout <ветка>   # например cursor/staff-pay-hosting-33ef
git pull
docker compose up --build -d
# при необходимости перезалить демо-данные:
docker compose exec backend python manage.py seed_demo_showcase --clear
```

---

## 9. Бэкап SQLite

Данные в Docker volume `crm_sqlite` (`DJANGO_DB_PATH=/data/db.sqlite3`).

```bash
docker compose exec backend ls -la /data/
# скопировать файл с хоста из volume или через docker cp
```

Песочницы (`sandbox_*.sqlite`) — отдельно, TTL задаётся `DEMO_SANDBOX_*`.

---

## Частые проблемы

| Симптом | Что проверить |
| --- | --- |
| `/demo` снова логин | Образ старый — `docker compose up --build`; `DEMO_SHOWCASE_ENABLED=1` |
| 502 от Caddy | Контейнер frontend не слушает `127.0.0.1:18081` |
| CSRF / admin с телефона | `CSRF_TRUSTED_ORIGINS=https://demo.example.com` |
| Пустой календарь | `seed_demo_showcase --clear` |
| Клиенты видят пароли | Убрать `admin` из писем; слать только `/demo` |

---

*Связанное:* [demo-runbook.md](./demo-runbook.md) · [public-demo-strategy.md](./public-demo-strategy.md)
