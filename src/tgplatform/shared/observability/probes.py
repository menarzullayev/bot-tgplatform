"""/health, /ready and /metrics on 127.0.0.1 only (0008.22). Never reachable from outside."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiohttp import web
from prometheus_client import CollectorRegistry, Gauge, generate_latest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from tgplatform.shared.db.session import get_engine
from tgplatform.shared.observability.context_aiohttp import aiohttp_log_context

#: Readiness needs a good Telegram call this recently (seconds).
READY_MAX_AGE_S = 300.0

REGISTRY = CollectorRegistry()
DB_TIMEOUT_S = 2.0  # a hung query makes the process not ready, the loop goes on
TELEGRAM_TIMEOUT_S = 10.0  # a hung getMe is abandoned
READY_GAUGE = Gauge("tgplatform_ready", "1 when the readiness checks pass", registry=REGISTRY)


@dataclass
class ReadyState:
    """Values written by the process: DB status and the time of the last good Telegram call."""

    db_ok: bool = False
    last_telegram_ok: float | None = None
    reasons: list[str] = field(default_factory=list)

    def mark_telegram_ok(self, now: float | None = None) -> None:
        self.last_telegram_ok = time.monotonic() if now is None else now

    def check(self, now: float | None = None) -> tuple[bool, list[str]]:
        current = time.monotonic() if now is None else now
        problems: list[str] = []
        if not self.db_ok:
            problems.append("db")
        if self.last_telegram_ok is None or current - self.last_telegram_ok > READY_MAX_AGE_S:
            problems.append("telegram")
        ready = not problems
        READY_GAUGE.set(1 if ready else 0)
        return ready, problems


def make_app(state: ReadyState) -> web.Application:
    async def health(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    async def ready(_request: web.Request) -> web.Response:
        ok, problems = state.check()
        status = 200 if ok else 503
        return web.json_response({"ready": ok, "failing": problems}, status=status)

    async def metrics(_request: web.Request) -> web.Response:
        return web.Response(body=generate_latest(REGISTRY), content_type="text/plain")

    app = web.Application(middlewares=[aiohttp_log_context])
    app.router.add_get("/health", health)
    app.router.add_get("/ready", ready)
    app.router.add_get("/metrics", metrics)
    return app


async def start_probe_server(state: ReadyState, port: int) -> web.AppRunner:
    """Binds 127.0.0.1:<port>; the caller keeps the runner and calls cleanup() on shutdown."""
    runner = web.AppRunner(make_app(state))
    await runner.setup()
    site = web.TCPSite(runner, host="127.0.0.1", port=port)
    await site.start()
    return runner


async def minute_checks(
    state: ReadyState,
    *,
    db_check: Callable[[], Awaitable[bool]],
    telegram_check: Callable[[], Awaitable[bool]],
) -> bool:
    """One minute's checks, written into the state first; returns whether the process is ready."""
    state.db_ok = await db_check()
    if await telegram_check():
        state.mark_telegram_ok()
    return state.check()[0]


async def run_checks(
    state: ReadyState,
    *,
    db_check: Callable[[], Awaitable[bool]],
    telegram_check: Callable[[], Awaitable[bool]],
    interval_s: float = 60.0,
) -> None:
    """Periodic checks written into the state; /ready only reads the stored values."""
    while True:
        state.db_ok = await db_check()
        if await telegram_check():
            state.mark_telegram_ok()
        await asyncio.sleep(interval_s)


async def db_ok() -> bool:
    """Cheap DB round trip used by the readiness loop (not per request)."""
    try:
        async with asyncio.timeout(DB_TIMEOUT_S), get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
    except SQLAlchemyError, TimeoutError:
        return False
    return True


def telegram_check(token: str) -> Callable[[], Awaitable[bool]]:
    """getMe with the master token; the only Telegram call of the readiness loop."""

    async def check() -> bool:
        if not token:
            return False
        bot = Bot(token)
        try:
            await asyncio.wait_for(bot.get_me(), timeout=TELEGRAM_TIMEOUT_S)
        except TelegramAPIError, TimeoutError:
            return False
        finally:
            await bot.session.close()
        return True

    return check
