"""Test fixtures — per-test schema on the database from DATABASE_URL (default: SQLite).

CI's db-matrix sets DATABASE_URL per leg (PostgreSQL 18, MySQL 8.4, SQLite). Without it
the tests run on an in-memory SQLite database (0008.43). Every test creates the schema at
start and drops it at the end, so legs and tests never share state.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from hypothesis import HealthCheck
from hypothesis import settings as hypothesis_settings
from sqlalchemy.ext.asyncio import AsyncSession

import tgplatform.shared.db.registry  # noqa: F401  (Base.metadata'ni to'ldiradi)
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.base import Base
from tgplatform.shared.db.session import get_sessionmaker, init_engine
from tgplatform.shared.i18n.catalog import reset_catalog
from tgplatform.shared.tenancy.crypto import _cipher

DEFAULT_TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(autouse=True)
def _isolated_settings() -> Iterator[None]:
    """Settings built under one test's ENV must not reach the next test (cached settings and cipher)."""
    get_settings.cache_clear()
    _cipher.cache_clear()
    yield
    get_settings.cache_clear()
    _cipher.cache_clear()


@pytest.fixture(autouse=True)
def _fresh_translations() -> Iterator[None]:
    """Translations loaded by one test must not reach the next one."""
    reset_catalog()
    yield
    reset_catalog()


#: Databases whose schema exists in this run (0008.111 B variant: created once, cleared per test).
_SCHEMA_READY: set[str] = set()


@pytest_asyncio.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Schema once per database per run; every test starts from empty tables (DELETE in reverse dependency order).

    In-memory SQLite is a separate database per connection, so it keeps the schema build per test.
    """
    url = os.environ.get("DATABASE_URL") or DEFAULT_TEST_DATABASE_URL
    engine = init_engine(url)
    persistent = ":memory:" not in url
    if persistent and url in _SCHEMA_READY:
        async with engine.begin() as conn:
            for table in reversed(Base.metadata.sorted_tables):
                await conn.execute(table.delete())
    else:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        if persistent:
            _SCHEMA_READY.add(url)
    sm = get_sessionmaker()
    try:
        async with sm() as s:
            yield s
    finally:
        await engine.dispose()


hypothesis_settings.register_profile(
    "ci",
    max_examples=50,
    deadline=None,
    derandomize=True,
    suppress_health_check=[HealthCheck.too_slow],
)
hypothesis_settings.load_profile("ci")
