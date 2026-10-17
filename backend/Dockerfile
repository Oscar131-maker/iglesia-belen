FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Solo deps del sistema necesarias: fpdf2 genera PDFs en Python puro,
# asyncpg/psycopg no requieren toolchain en imagen slim.
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir .

COPY alembic ./alembic
COPY alembic.ini ./
COPY scripts ./scripts
COPY docker ./docker

EXPOSE 8000

CMD ["sh", "docker/start.sh"]
