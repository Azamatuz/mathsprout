#!/bin/sh
# Container start: apply migrations, make sure the cache table exists, run gunicorn.
set -e
python manage.py migrate --noinput
python manage.py createcachetable
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-3}" \
  --timeout 30 \
  --access-logfile -
