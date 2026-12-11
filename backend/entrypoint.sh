#!/usr/bin/env bash
set -e

# Aguarda o Postgres (se configurado)
if [ -n "$POSTGRES_DB" ]; then
  echo "Aguardando Postgres em ${POSTGRES_HOST:-db}:${POSTGRES_PORT:-5432}..."
  until python -c "import socket,os,sys; s=socket.socket(); s.settimeout(2); \
    s.connect((os.environ.get('POSTGRES_HOST','db'), int(os.environ.get('POSTGRES_PORT','5432')))); s.close()" 2>/dev/null; do
    sleep 1
  done
  echo "Postgres disponível."
fi

# Só o processo web roda migrações/coleta/seed (worker e beat apenas rodam o app).
if [ "$RUN_MIGRATIONS" = "true" ]; then
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput

  if [ "$SEED_ON_START" = "true" ]; then
    echo "Criando administrador inicial e capacidades de exemplo (se vazio)..."
    python manage.py seed_users || true
    python manage.py seed_capacidades --se-vazio || true
  fi
fi

exec "$@"
