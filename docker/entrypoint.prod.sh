#!/bin/sh
set -eu

export DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE:-config.settings}

if [ -x /app/docker/wait_for_db.sh ]; then
  echo "Waiting for database connection..."
  /app/docker/wait_for_db.sh
fi

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Starting Gunicorn..."
exec "$@"

