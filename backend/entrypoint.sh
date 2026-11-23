#!/bin/sh
set -e

mkdir -p "$(dirname "${DJANGO_DB_PATH:-/data/db.sqlite3}")"

python manage.py migrate --noinput
python manage.py collectstatic --noinput
# Public sales showcase (Nov/Dec busy calendar). Use seed_demo_showcase --clear to reseed.
python manage.py seed_demo_showcase
# Wave 3: clear overdue holds once on boot; schedule expire_holds every 5–15m in prod.
python manage.py expire_holds

exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-2}" \
  --timeout 60
