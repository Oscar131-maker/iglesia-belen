# Iglesia Bautista Belén — Sistema de Gestión

Sistema de gestión de membresía, asistencia, Escuela Dominical, cargos,
voz y voto, registros varios, beneficios, reportes y auditoría.

## Capturas

![Vista 1](docs/shot-1.png)
![Vista 2](docs/shot-2.png)


Monorepo con backend FastAPI (Python 3.12) y frontend React 19 +
TypeScript. Ver `../ARQUITECTURA.md` para el detalle completo.

## Iniciar backend

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000 --host 127.0.0.1
```

## Iniciar frontend

```powershell
cd frontend
npm run dev
```

## Estado actual

Todos los módulos funcionan end-to-end (verificados con
`backend/scripts/smoke_e2e.py`, 67 checks contra el API en vivo):

- `iam`: usuarios, roles, permisos, auditoría de cambios (diffs
  serializados en `audit_log`).
- `personas`: CRUD, código de miembro autoincrementado, familia,
  fusión de duplicados, foto de perfil.
- `membresia`: motor de estados con inasistencias consecutivas y
  porcentaje de asistencia real, historial, bajas/restauración,
  constancia y carta de traslado en PDF (fpdf2).
- `asistencia`: cultos, registro (miembro o nombre nuevo), comprobantes
  PDF, exportar XLSX, nombres únicos acumulados.
- `escuela_dominical`: clases, registro por tiempo/clase, comprobantes
  y exportación.
- `justificaciones`: rangos de fechas con motivo, cuentan como
  asistencia para membresía y voz y voto.
- `cargos`: tipos, asignaciones, suspensión automática al iniciar
  restauración (evento `RestauracionIniciada`).
- `voz_voto`: evaluación con motivos por hermano, congelado al cerrar.
- `registros_varios`: bautismo, matrimonio, presentación, quinceaños,
  aceptación/reconciliación, noviazgo, otro.
- `beneficios`: ayuda económica y escolar con beneficiarios.
- `reportes`: dashboard, matrices mensual/anual de asistencia,
  liderazgo, alertas por semanas sin asistir, resumen de membresía
  (barrio/año/sociedad/edad) y visitantes.
- `documentos`: exportaciones async vía Celery + URLs firmadas HMAC.

## Requisitos

- Python 3.12+, Node.js 22+, PostgreSQL 16 (ext. `pg_trgm`, `unaccent`),
  Redis (Celery)
- Docker y Docker Compose (opcional)

## Arranque en desarrollo (sin Docker)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[dev]"
copy .env.example .env          # ajustar credenciales si aplica
alembic upgrade head             # requiere Postgres corriendo
python -m scripts.seed           # catálogos, permisos y roles iniciales
uvicorn app.main:app --reload --port 8000
```

### Celery (worker + beat en un proceso)

```bash
cd backend
celery -A app.core.celery_app worker -B --loglevel=info
```

### Frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173, proxy /api/v1 -> :8000
```

## Arranque con Docker Compose

```bash
docker compose up --build
```

- Frontend + proxy API: `http://localhost`
- API directa: `http://localhost:8000`
- Documentación OpenAPI: `http://localhost:8000/docs`

## Despliegue en Railway

Servicios del proyecto (monorepo — cada servicio apunta a su
directorio raíz):

| Servicio | Origen | Config |
|---|---|---|
| Postgres | Plugin "Database → PostgreSQL" | — |
| Redis | Plugin "Database → Redis" | — |
| `api` | GitHub repo, Root Directory `backend` | Dockerfile detectado; `railway.toml` ya trae start/healthcheck |
| `worker` | mismo repo, Root Directory `backend` | Misma imagen; start command: `celery -A app.core.celery_app worker -B --loglevel=info` |
| `frontend` | mismo repo, Root Directory `frontend` | Dockerfile (nginx); env `API_URL` |

### Variables de entorno

**api** y **worker**:

```env
DATABASE_URL=${{Postgres.DATABASE_URL}}   # postgres://... se normaliza a +asyncpg automáticamente
REDIS_URL=${{Redis.REDIS_URL}}
JWT_SECRET_KEY=<generar-seguro>
SIGNED_URL_SECRET=<generar-seguro>
ADMIN_EMAIL=admin@iglesiabelen.org        # primer acceso (wildcard *)
ADMIN_PASSWORD=<clave-inicial>
CORS_ORIGINS=["https://<dominio-frontend>.up.railway.app"]
STORAGE_PATH=/app/storage                  # opcional: montar Volume
```

**frontend**: `API_URL=http://api.railway.internal:8000` (o la URL
privada del servicio `api`). El nginx del frontend proxifica `/api/v1`,
así que el navegador siempre habla con el mismo dominio del frontend.

Al arrancar, `api` ejecuta `docker/start.sh`: `alembic upgrade head` +
`scripts/seed.py` (idempotente) + gunicorn. El primer despliegue queda
listo para entrar con `ADMIN_EMAIL`/`ADMIN_PASSWORD` — cambie la clave o
cree usuarios por `/usuarios` y luego vacíe esas variables.

## Pruebas

```bash
# Backend
cd backend && pytest                    # lógica pura (motor, eventos, pdf)
python -m scripts.smoke_e2e             # 67 checks contra API en vivo

# Frontend
cd frontend && npm run test
```
