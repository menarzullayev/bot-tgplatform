"""Process-darajadagi engine/sessionmaker + session context manager."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tgplatform.shared.db.engine import make_engine, make_sessionmaker

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def init_engine(database_url: str | None = None, *, echo: bool = False) -> AsyncEngine:
    """Jarayon boshida bir marta chaqiriladi (yoki test fixture'da)."""
    global _engine, _sessionmaker
    _engine = make_engine(database_url, echo=echo)
    _sessionmaker = make_sessionmaker(_engine)
    return _engine


def get_engine() -> AsyncEngine:
    if _engine is None:
        return init_engine()
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    if _sessionmaker is None:
        init_engine()
    if not (_sessionmaker is not None):
        raise RuntimeError("internal invariant violated")
    return _sessionmaker


@asynccontextmanager
async def session_scope() -> AsyncIterator[AsyncSession]:
    """Tranzaksion session: success'da commit, xatoda rollback."""
    sm = get_sessionmaker()
    async with sm() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
