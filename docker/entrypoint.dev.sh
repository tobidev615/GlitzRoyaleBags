#!/bin/sh
set -eu

echo "Applying database migrations..."
python manage.py migrate --noinput

if [ -f /app/docker/post_migrate.dev.sh ]; then
  echo "Running post-migrate hook..."
  /bin/sh /app/docker/post_migrate.dev.sh
fi

echo "Starting Django development server"
exec "$@"

