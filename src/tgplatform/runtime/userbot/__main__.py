"""Userbot worker — bitta tenant uchun rozilik-asosli story kuzatuvchi.

Oqim (``main()`` ICHIDA, faqat ``__main__`` da):

1. DB engine'ni init qiladi,
2. tenant'ning USERBOT sessiyasini :class:`SessionPool` orqali oladi
   (DB'dan shifrlangan session_string'ni ochib, kurigram Client quradi),
3. Saved Messages rozilik-handlerini ulaydi (``register_consent_handlers``),
4. client'ni ``start()`` qiladi,
5. story monitor loop'ni AVTOMATIK fon-taskda ishga tushiradi
   (osint'dagi "faqat buyruqda yonadi" bug'ini takrorlamaydi),
6. ``idle()`` bilan kutadi, so'ng toza yopadi.

QAT'IY: import paytida HECH QANDAY start/polling/connect YO'Q. App obyektlari ham bu
yerda yaratilmaydi — hammasi ``main()`` ichida. kurigram untyped/lazy (``Any``).

Konfiguratsiya (muhit o'zgaruvchilari orqali — secrets settings'da/DB'da):
    USERBOT_TENANT_ID       — majburiy, kuzatiladigan tenant id (int).
    USERBOT_TOPIC_CHAT_ID   — majburiy, story'lar yuboriladigan forum-group chat id.
    USERBOT_OWNER_ID        — ixtiyoriy, audit uchun actor (egasi) telegram id.
    USERBOT_POLL_INTERVAL   — ixtiyoriy, sync interval (sekund, default 300).
    USERBOT_UPLOAD_ENABLED  — ixtiyoriy, "0"/"false" bo'lsa faqat aniqlash (upload yo'q).
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import logging
import os
from collections.abc import Awaitable, Callable
from typing import Any

from tgplatform.runtime.userbot.handlers.consent import register_consent_handlers
from tgplatform.runtime.userbot.handlers.story_monitor import StoryMonitor
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine
from tgplatform.shared.observability.heartbeat import heartbeat_loop, ping
from tgplatform.shared.observability.logging import configure_logging
from tgplatform.shared.observability.probes import (
    TELEGRAM_TIMEOUT_S,
    ReadyState,
    db_ok,
    minute_checks,
    start_probe_server,
)
from tgplatform.shared.observability.sentry import init_sentry
from tgplatform.shared.telegram.session_pool import SessionPool
from tgplatform.shared.tenancy.context import TenantContext, UserRole

logger = logging.getLogger(__name__)


def _env_int(name: str) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        raise RuntimeError(f"{name} muhit o'zgaruvchisi majburiy.")
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} butun son bo'lishi kerak, berildi: {raw!r}") from exc


def _env_bool(name: str, *, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() not in ("0", "false", "no", "off")


def _userbot_check(app: Any) -> Callable[[], Awaitable[bool]]:
    """get_me through the userbot session: the only Telegram call of the readiness loop."""

    async def check() -> bool:
        try:
            async with asyncio.timeout(TELEGRAM_TIMEOUT_S):
                await app.get_me()
        except Exception:  # any RPC, network or timeout error means "not ready" for this round
            return False
        return True

    return check


async def start_userbot_probes(state: ReadyState, port: int) -> Any:
    """Probes on 127.0.0.1. A busy port is logged as an error; the userbot goes on without them."""
    try:
        return await start_probe_server(state, port)
    except OSError as error:
        logger.error("probe server not started: port %s busy (%s)", port, type(error).__name__)
        return None


async def start_userbot_heartbeat(
    app: Any,
    state: ReadyState,
    *,
    key: str | None,
    slug: str,
    db_check: Callable[[], Awaitable[bool]],
    interval_s: float = 60.0,
) -> asyncio.Task[None]:
    """Called after app.start(): the start ping, then the one loop (checks, then the ping).

    Before app.start() the Telegram call fails, so the first signal would be /fail. Without a key
    the loop still runs and sends nothing.
    """
    if key and slug:
        await ping(key, slug, "/start")
    telegram = _userbot_check(app)
    return asyncio.create_task(
        heartbeat_loop(
            key,
            slug,
            on_tick=lambda: minute_checks(state, db_check=db_check, telegram_check=telegram),
            interval_s=interval_s,
        )
    )


async def run() -> None:
    """Workerning to'liq hayot-sikli. Faqat ``main()`` dan chaqiriladi."""
    settings = get_settings()
    tenant_id = _env_int("USERBOT_TENANT_ID")
    topic_chat_id = _env_int("USERBOT_TOPIC_CHAT_ID")
    poll_interval = int(os.environ.get("USERBOT_POLL_INTERVAL", "300"))
    upload_enabled = _env_bool("USERBOT_UPLOAD_ENABLED", default=True)
    owner_raw = os.environ.get("USERBOT_OWNER_ID")
    owner_id = int(owner_raw) if owner_raw and owner_raw.strip() else None

    init_engine(settings.database_url)

    ctx = TenantContext(tenant_id=tenant_id, user_id=owner_id, role=UserRole.OWNER)

    # Tenant userbot sessiyasini DB'dan (lazy, shifrlangan) olamiz.
    pool = SessionPool(tenant_id=tenant_id)
    loaded = await pool.load()
    if loaded == 0:
        raise RuntimeError(
            f"tenant {tenant_id} uchun faol USERBOT sessiyasi yo'q — avval session qo'shing."
        )
    app, bot_id = await pool.acquire()
    logger.info("Userbot sessiya tanlandi: tenant=%s bot_id=%s", tenant_id, bot_id)

    # Saved Messages rozilik-buyruqlarini ulaymiz (start'dan OLDIN handler ulanadi).
    register_consent_handlers(app, ctx)

    monitor = StoryMonitor(
        ctx,
        topic_chat_id=topic_chat_id,
        poll_interval_sec=poll_interval,
        upload_enabled=upload_enabled,
    )

    monitor_task: asyncio.Task[None] | None = None
    beat: asyncio.Task[None] | None = None
    state = ReadyState()
    runner = await start_userbot_probes(state, settings.probe_port) if settings.probe_port else None
    try:
        await app.start()
        logger.info("Userbot ulandi (tenant=%s, bot_id=%s).", tenant_id, bot_id)
        hc_slug = f"{settings.hc_slug}-userbot" if settings.hc_slug else ""
        beat = await start_userbot_heartbeat(
            app,
            state,
            key=settings.hc_ping_key or None,
            slug=hc_slug,
            db_check=db_ok,
        )

        # Monitorni AVTOMATIK ishga tushiramiz — buyruqqa bog'liq emas (restart-safe).
        monitor_task = asyncio.create_task(monitor.run_loop(app))
        logger.info("Story monitor loop avtomatik ishga tushdi.")

        # kurigram `idle()` — to'xtatish signaligacha kutadi (pyrogram untyped/lazy).
        idle: Any = importlib.import_module("pyrogram").idle
        await idle()
    finally:
        if beat is not None:
            beat.cancel()
        if runner is not None:
            await runner.cleanup()
        monitor.stop()
        if monitor_task is not None:
            monitor_task.cancel()
            # Yopishda istalgan xato (cancel ham) yutiladi — best-effort.
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await monitor_task
        await pool.aclose()
        logger.info("Userbot worker to'xtadi (tenant=%s).", tenant_id)


def main() -> None:
    """Sinxron kirish nuqtasi — log sozlaydi va event loop'ni boshqaradi."""
    settings = get_settings()
    configure_logging(settings.log_level, log_format=settings.log_format)
    init_sentry(settings.sentry_dsn, settings.sentry_environment)
    # pyrogram INFO toshqinini bo'g'amiz — journal toza qoladi.
    logging.getLogger("pyrogram").setLevel(logging.WARNING)
    asyncio.run(run())


if __name__ == "__main__":
    main()
