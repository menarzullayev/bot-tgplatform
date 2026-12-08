"""Async engine fabrikasi — DATABASE_URL drayv qiladi, dialektga qarab pool/PRAGMA.

"Bir bosishda DB swap" shu yerda: yagona URL → SQLite/Postgres/MySQL. App kodi
o'zgarmaydi. Pool argumentlari va SQLite PRAGMA'lari dialektga qarab qo'llaniladi.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from tgplatform.shared.config import get_settings


def make_engine(database_url: str | None = None, *, echo: bool = False) -> AsyncEngine:
    url = database_url or get_settings().database_url
    kwargs: dict[str, object] = {"echo": echo, "future": True}

    if url.startswith("sqlite"):
        # In-memory yoki test uchun yagona ulanish (StaticPool); fayl SQLite oddiy pool.
        if ":memory:" in url or url.endswith("://") or url.endswith(":///:memory:"):
            kwargs["poolclass"] = StaticPool
            kwargs["connect_args"] = {"check_same_thread": False}
    else:
        # Postgres/MySQL — real connection pool.
        kwargs["pool_size"] = 10
        kwargs["max_overflow"] = 20
        kwargs["pool_pre_ping"] = True

    engine = create_async_engine(url, **kwargs)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine.sync_engine, "connect")
        def _sqlite_pragmas(dbapi_conn, _record):  # type: ignore[no-untyped-def]
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA busy_timeout=5000")
            cur.close()

    if engine.dialect.name == "mysql":

        @event.listens_for(engine.sync_engine, "connect")
        def _mysql_sql_mode(dbapi_conn: Any, _record: object) -> None:
            # id=0 is the setup placeholder tenant (FK target). Without this MySQL
            # turns an explicit 0 into AUTO_INCREMENT; PG and SQLite keep it as 0.
            cur = dbapi_conn.cursor()
            cur.execute("SET SESSION sql_mode = CONCAT(@@sql_mode, ',NO_AUTO_VALUE_ON_ZERO')")
            cur.close()

    return engine


def make_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
