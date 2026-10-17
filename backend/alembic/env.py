from __future__ import annotations

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context
from app.core import audit as core_audit  # noqa: F401
from app.core import outbox as core_outbox  # noqa: F401
from app.core.config import get_settings
from app.core.db import Base
from app.modules.asistencia import models as asistencia_models  # noqa: F401
from app.modules.campos import models as campos_models  # noqa: F401
from app.modules.cargos import models as cargos_models  # noqa: F401
from app.modules.catalogos import models as catalogos_models  # noqa: F401
from app.modules.comprobantes import models as comprobantes_models  # noqa: F401
from app.modules.documentos import models as documentos_models  # noqa: F401
from app.modules.escuela_dominical import models as escuela_dominical_models  # noqa: F401

# Importar models de cada modulo para que Alembic los detecte en
# target_metadata. Cada modulo nuevo debe agregarse aqui.
from app.modules.beneficios import models as beneficios_models  # noqa: F401
from app.modules.iam import models as iam_models  # noqa: F401
from app.modules.justificaciones import models as justificaciones_models  # noqa: F401
from app.modules.membresia import models as membresia_models  # noqa: F401
from app.modules.registros_varios import models as registros_varios_models  # noqa: F401
from app.modules.parametros import models as parametros_models  # noqa: F401
from app.modules.personas import models as personas_models  # noqa: F401
from app.modules.voz_voto import models as voz_voto_models  # noqa: F401

config = context.config
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
