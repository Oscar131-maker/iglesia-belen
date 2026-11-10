#!/bin/sh
# Arranque del API: migraciones + seed idempotente + gunicorn.
# El seed es seguro de re-correr (verifica existencia antes de insertar),
# asi el primer deploy queda usable sin pasos manuales.
set -e

alembic upgrade head
python -m scripts.seed

exec gunicorn app.main:app \
  -k uvicorn.workers.UvicornWorker \
  -w "${WEB_CONCURRENCY:-1}" \
  -b "0.0.0.0:${PORT:-8000}" \
  --forwarded-allow-ips "*"
