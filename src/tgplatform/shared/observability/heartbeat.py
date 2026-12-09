"""Healthchecks.io heartbeat (0008.11): ping with ?create=1, /start and /fail variants."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import aiohttp
import structlog

HC_BASE = "https://hc-ping.com"
_log = structlog.get_logger(__name__)


def ping_url(key: str, slug: str, suffix: str = "", *, base: str = HC_BASE) -> str:
    return f"{base}/{key}/{slug}{suffix}?create=1"


async def ping(key: str, slug: str, suffix: str = "", *, base: str = HC_BASE) -> bool:
    """One ping; never raises (a failed ping must not stop the bot)."""
    if not key or not slug:
        return False
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with (
            aiohttp.ClientSession(timeout=timeout) as session,
            session.get(ping_url(key, slug, suffix, base=base)) as resp,
        ):
            return resp.status < 300
    except (aiohttp.ClientError, TimeoutError) as exc:
        _log.warning("heartbeat_ping_failed", suffix=suffix, error=type(exc).__name__)
        return False


async def heartbeat_loop(
    key: str | None,
    slug: str,
    is_ready: Callable[[], bool],
    interval_s: float = 60.0,
) -> None:
    """Once per interval: `ok` while ready, `/fail` when not. No key: checks, sends nothing."""
    while True:
        ready = is_ready()
        if key:
            await ping(key, slug, "" if ready else "/fail")
        await asyncio.sleep(interval_s)
