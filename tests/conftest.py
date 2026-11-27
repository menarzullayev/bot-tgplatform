"""Test fixtures — har test uchun toza in-memory SQLite (StaticPool)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

import tgplatform.core.db.registry  # noqa: F401  (Base.metadata'ni to'ldiradi)
from tgplatform.core.db.base import Base
from tgplatform.core.db.session import get_sessionmaker, init_engine


@pytest_asyncio.fixture
async def session() -> AsyncIterator[AsyncSession]:
    engine = init_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sm = get_sessionmaker()
    async with sm() as s:
        yield s
    await engine.dispose()
