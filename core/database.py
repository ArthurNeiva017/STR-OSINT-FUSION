"""
core/database.py — Configuração do SQLite com SQLAlchemy (modo assíncrono).

Fornece:
  - engine assíncrono (aiosqlite)
  - sessão assíncrona
  - função init_db() para criar as tabelas
  - get_db() para injeção de dependência no FastAPI
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.models import Base

logger = logging.getLogger(__name__)

# Caminho do banco de dados (relativo à raiz do projeto)
_DB_PATH = Path("data") / "osint_fusion.db"
_DB_URL = f"sqlite+aiosqlite:///{_DB_PATH}"

# Engine e factory de sessão (singleton — inicializado em init_db)
_engine = None
_SessionFactory: async_sessionmaker | None = None


def _get_engine():
    """Retorna ou cria o engine assíncrono."""
    global _engine
    if _engine is None:
        _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _engine = create_async_engine(
            _DB_URL,
            echo=False,
            connect_args={"check_same_thread": False},
        )
    return _engine


def _get_session_factory() -> async_sessionmaker:
    """Retorna ou cria a factory de sessões."""
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = async_sessionmaker(
            bind=_get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
    return _SessionFactory


async def init_db() -> None:
    """Cria todas as tabelas no banco de dados (se não existirem)."""
    engine = _get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Banco de dados inicializado em: %s", _DB_PATH.resolve())


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Gerador de sessão para injeção de dependência no FastAPI.

    Exemplo::

        @router.get("/investigations")
        async def list_investigations(db: AsyncSession = Depends(get_db)):
            ...
    """
    factory = _get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def close_db() -> None:
    """Fecha o engine (chamado no encerramento da aplicação)."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        logger.info("Conexão com o banco de dados encerrada.")
