# CRMBanket на сервере — zalcrm.ru

**Сервер:** `91.132.190.170`  
**Домен:** `zalcrm.ru`  
**Клиентам:** `https://zalcrm.ru/demo`

Делайте по порядку по SSH. Ничего кроме `.env`, Docker и Caddy.

---

## 0. DNS (один раз)

В панели домена:

| Тип | Имя | Значение |
| --- | --- | --- |
| A | `@` | `91.132.190.170` |
| A | `www` | `91.132.190.170` |

Проверка с ПК: `nslookup zalcrm.ru`

---

## 1. Зайти на сервер

```bash
ssh root@91.132.190.170
```

Нужны: Docker + Docker Compose, Caddy (или поставьте ниже).

```bash
docker --version
docker compose version
```

---

## 2. Клон репозитория

GitHub **не принимает пароль** — только PAT или SSH.

```bash
mkdir -p /opt/crmbanket
cd /opt/crmbanket

# если папка уже клонирована — пропустите clone, сделайте:
git fetch origin
git checkout main
git pull origin main

# свежий клон (если пусто):
# git clone https://github.com/Robert0-F/crmbanket.git .
# Username: Robert0-F
# Password: Personal Access Token (не пароль сайта)
```

Проверка ветки:

```bash
git branch --show-current   # должно быть: main
git rev-parse --short HEAD
```

---

## 3. Файл `.env` (только он)

В корне `/opt/crmbanket` создайте **именно** `.env` (не `zalcrm.env`).

```bash
cd /opt/crmbanket
nano .env
```

Вставьте целиком (потом замените две строки `CHANGE_ME`):

```env
DJANGO_SECRET_KEY=CHANGE_ME_LONG_RANDOM_SECRET_KEY
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=zalcrm.ru,www.zalcrm.ru,91.132.190.170,localhost,127.0.0.1

CORS_ALLOW_ALL_ORIGINS=0
CORS_ALLOWED_ORIGINS=https://zalcrm.ru,https://www.zalcrm.ru
CSRF_TRUSTED_ORIGINS=https://zalcrm.ru,https://www.zalcrm.ru

TELEGRAM_BOT_TOKEN=
TELEGRAM_ALLOWED_CHAT_IDS=

VITE_API_BASE_URL=

DEMO_SHOWCASE_ENABLED=1
DEMO_CONTACT_URL=
DEMO_CONTACT_LABEL=Запросить персональный ключ
DEMO_SANDBOX_SECRET=CHANGE_ME_SANDBOX_SECRET
DEMO_SANDBOX_TTL_HOURS=48
DEMO_SANDBOX_MAX=20
```

Сохраните в nano: `Ctrl+O`, Enter, `Ctrl+X`.

Секретный ключ можно сгенерировать так:

```bash
openssl rand -hex 32
```

Вставьте результат в `DJANGO_SECRET_KEY=` и в `DEMO_SANDBOX_SECRET=` (можно два разных).

Файл `.env` в git **не** коммитится — только на сервере.

---

## 4. Порты Docker только на localhost

Откройте compose:

```bash
nano /opt/crmbanket/docker-compose.yml
```

У frontend и backend в `ports` должно быть так (не открывать `18081` наружу):

```yaml
    ports:
      - "127.0.0.1:18081:80"
```

```yaml
    ports:
      - "127.0.0.1:18082:8000"
```

(Имена сервисов как в файле — правьте только строки `ports`.)

---

## 5. Запуск Docker

```bash
cd /opt/crmbanket
docker compose up --build -d
docker compose ps
curl -sI http://127.0.0.1:18081/demo
```

Ожидается ответ с `200` или редирект SPA. При необходимости перезалить демо-данные:

```bash
docker compose exec backend python manage.py seed_demo_showcase --clear
```

---

## 6. Caddy (HTTPS)

```bash
# если Caddy ещё нет (Debian/Ubuntu):
# sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
# curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
# curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
# sudo apt update && sudo apt install caddy

sudo nano /etc/caddy/Caddyfile
```

Содержимое **целиком**:

```
zalcrm.ru, www.zalcrm.ru {
	encode gzip
	reverse_proxy 127.0.0.1:18081
}
```

```bash
sudo systemctl enable --now caddy
sudo systemctl reload caddy
sudo systemctl status caddy
```

---

## 7. Firewall

Открыты снаружи только `22`, `80`, `443` (не `18081`/`18082`).

```bash
# ufw пример:
sudo ufw allow OpenSSH
sudo ufw allow 80
sudo ufw allow 443
sudo ufw enable
sudo ufw status
```

---

## 8. Проверка

С вашего ПК или телефона:

- https://zalcrm.ru/demo — календарь **без** логина  
- https://zalcrm.ru/login — только для вас (владелец)

---

## Обновить код позже

```bash
ssh root@91.132.190.170
cd /opt/crmbanket
git checkout main
git pull origin main
docker compose up --build -d
```

`.env` при `git pull` не трогается.

---

## Если что-то не так

| Симптом | Что проверить |
| --- | --- |
| `git pull` → already up to date, нет новых файлов | `git checkout main && git pull origin main` |
| Clone: Password authentication not supported | В Password вставить **PAT**, не пароль GitHub |
| Сайт не открывается по HTTPS | DNS на `91.132.190.170`, Caddy status, порты 80/443 |
| CSRF / 403 после логина | В `.env` есть `CSRF_TRUSTED_ORIGINS=https://zalcrm.ru,...` и перезапуск compose |
| Пустой календарь | `docker compose exec backend python manage.py seed_demo_showcase --clear` |
