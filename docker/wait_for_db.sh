#!/bin/sh
set -eu

resolve_host() {
  if [ -n "${DB_HOST:-}" ]; then
    echo "$DB_HOST"
    return
  fi

  if [ -n "${MYSQL_HOST:-}" ]; then
    echo "$MYSQL_HOST"
    return
  fi

  if [ -n "${DATABASE_URL:-}" ]; then
    python - <<'PY'
import os
from urllib.parse import urlparse

url = os.environ["DATABASE_URL"]
parsed = urlparse(url)
if parsed.hostname:
    print(parsed.hostname)
PY
    return
  fi

  echo ""; return 1
}

resolve_port() {
  if [ -n "${DB_PORT:-}" ]; then
    echo "$DB_PORT"
    return
  fi

  if [ -n "${MYSQL_PORT:-}" ]; then
    echo "$MYSQL_PORT"
    return
  fi

  if [ -n "${DATABASE_URL:-}" ]; then
    python - <<'PY'
import os
from urllib.parse import urlparse

url = os.environ["DATABASE_URL"]
parsed = urlparse(url)
if parsed.port:
    print(parsed.port)
PY
    return
  fi

  echo ""; return 1
}

HOST=$(resolve_host)
PORT=$(resolve_port)

if [ -z "$HOST" ]; then
  echo "Database host not provided. Set DB_HOST, MYSQL_HOST, or DATABASE_URL." >&2
  exit 1
fi

PORT=${PORT:-3306}

echo "Waiting for database at $HOST:$PORT"
until nc -z "$HOST" "$PORT"; do
  sleep 1
done

echo "Database is available"

