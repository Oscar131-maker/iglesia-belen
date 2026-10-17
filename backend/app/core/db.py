from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Base declarativa compartida por todos los modulos."""


async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """Entrega la sesion del request. El commit lo hace el middleware
    `db_transaction_middleware` ANTES de enviar la respuesta: FastAPI
    >=0.118 ejecuta el cleanup de dependencias con yield despues de
    mandar los bytes, lo que producia commits post-respuesta (codigo
    200 devuelto antes de saber si el commit funciono, y lecturas de
    follow-up que podian no ver el dato recien escrito)."""
    session = AsyncSessionLocal()
    request.state.db_session = session
    try:
        yield session
    except Exception:
        await session.rollback()
        raise
    finally:
        # El middleware ya comprobo commit/close; el cleanup es defensivo
        # por si el flujo llego aqui sin pasar por el (tests, errores
        # tempranos de middlewares anteriores, etc.).
        if session.is_active:
            await session.rollback()
        await session.close()
