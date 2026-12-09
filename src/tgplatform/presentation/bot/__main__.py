"""bot app entrypoint — polling yoki webhook (BOT_UPDATE_MODE).

Polling: ``python3 -m tgplatform.presentation.bot``
Webhook: ``BOT_UPDATE_MODE=webhook python3 -m tgplatform.presentation.bot`` yoki ``run-api.sh``
"""

from __future__ import annotations

import asyncio
import logging

import sqlalchemy as sa
from aiogram import Bot, Dispatcher

from tgplatform.modules.linked_accounts.presentation.bot import handlers as linked_accounts
from tgplatform.presentation.bot.handlers import (
    ai_config,
    billing,
    billing_view,
    business,
    content,
    crm,
    customer,
    fallback,
    intent,
    invite,
    language,
    language_inline,
    marketplace,
    menu,
    moderation,
    monitor,
    onboarding,
    platform_setup,
    post,
    refs,
    root,
    signup,
    start,
    workspace,
)
from tgplatform.presentation.bot.middlewares.active_tenant import ActiveTenantMiddleware
from tgplatform.presentation.bot.middlewares.language_gate import LanguageGateMiddleware
from tgplatform.presentation.bot.middlewares.profile import ProfileCaptureMiddleware
from tgplatform.presentation.bot.middlewares.tenant import TenantMiddleware
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.observability.context_aiogram import HandlerLogContext, UpdateLogContext
from tgplatform.shared.observability.heartbeat import heartbeat_loop, ping
from tgplatform.shared.observability.logging import configure_logging
from tgplatform.shared.observability.probes import (
    ReadyState,
    db_ok,
    minute_checks,
    start_probe_server,
    telegram_check,
)
from tgplatform.shared.observability.sentry import init_sentry
from tgplatform.shared.telegram.aiogram_factory import BotRegistry, make_dispatcher
from tgplatform.shared.tenancy import BotKind, TenantBotRepo
from tgplatform.shared.tenancy.models import TenantBot

__all__ = ["build_dispatcher", "main"]

_log = logging.getLogger(__name__)


def build_dispatcher() -> Dispatcher:
    """Router'larni include qilib, tenant middleware'i ulangan Dispatcher quradi."""
    from tgplatform.shared.config import get_settings

    dp = make_dispatcher()
    dp.update.outer_middleware(UpdateLogContext())
    for observer in (
        dp.message,
        dp.callback_query,
        dp.business_message,
        dp.business_connection,
        dp.inline_query,
        dp.chosen_inline_result,
        dp.pre_checkout_query,
    ):
        observer.middleware(HandlerLogContext())
    if get_settings().debug_capture:
        from tgplatform.presentation.bot.middlewares.raw_capture import RawCaptureMiddleware

        dp.update.outer_middleware(RawCaptureMiddleware("data/last_update.json"))
    dp.update.outer_middleware(TenantMiddleware())
    dp.update.outer_middleware(ActiveTenantMiddleware())
    dp.update.outer_middleware(ProfileCaptureMiddleware())
    dp.update.outer_middleware(LanguageGateMiddleware())
    dp.include_router(start.router)
    dp.include_router(platform_setup.router)
    dp.include_router(language.router)
    dp.include_router(language_inline.router)
    dp.include_router(root.router)
    dp.include_router(linked_accounts.router)
    dp.include_router(intent.router)
    dp.include_router(signup.router)
    dp.include_router(invite.router)
    dp.include_router(refs.router)
    dp.include_router(workspace.router)
    dp.include_router(marketplace.router)
    dp.include_router(customer.router)
    dp.include_router(menu.router)
    dp.include_router(onboarding.router)
    dp.include_router(post.router)
    dp.include_router(content.router)
    dp.include_router(ai_config.router)
    dp.include_router(monitor.router)
    dp.include_router(moderation.router)
    dp.include_router(crm.router)
    dp.include_router(billing.router)
    dp.include_router(billing_view.router)
    dp.include_router(business.router)
    dp.include_router(fallback.router)
    return dp


async def _load_bots(registry: BotRegistry) -> list[Bot]:
    from tgplatform.modules.platform_setup.application.setup_mode import needs_platform_setup

    stmt = sa.select(TenantBot).where(
        TenantBot.kind == BotKind.BOT,
        TenantBot.is_active.is_(True),
    )
    bots: list[Bot] = []
    async with session_scope() as session:
        rows = (await session.execute(stmt)).scalars().all()
        for row in rows:
            token = TenantBotRepo.reveal_token(row)
            if token:
                bots.append(registry.register(token))
    if not bots and await needs_platform_setup():
        token = get_settings().master_bot_token.strip()
        if token:
            bots.append(registry.register(token))
    return bots


async def _run_polling() -> None:
    from tgplatform.presentation.bot.application import BotApplication

    settings = get_settings()
    state = ReadyState()
    runner = None
    if settings.probe_port:
        try:
            runner = await start_probe_server(state, settings.probe_port)
        except OSError as error:
            # A busy probe port is an error to log; the bot goes on without the probes.
            logging.getLogger(__name__).error(
                "probe server not started: port %s busy (%s)",
                settings.probe_port,
                type(error).__name__,
            )
    hc_key, hc_slug = settings.hc_ping_key or None, settings.hc_slug
    tg_check = telegram_check(settings.master_bot_token)
    if hc_key and hc_slug:
        await ping(hc_key, hc_slug, "/start")
    # One loop: the checks, then the ping; it runs with or without a key (0008.11c).
    background = [
        asyncio.create_task(
            heartbeat_loop(
                hc_key,
                hc_slug,
                on_tick=lambda: minute_checks(state, db_check=db_ok, telegram_check=tg_check),
            )
        )
    ]
    try:
        await BotApplication().start_polling()
    except Exception:
        if hc_key and hc_slug:
            await ping(hc_key, hc_slug, "/fail")
        raise
    finally:
        for task in background:
            task.cancel()
        if runner is not None:
            await runner.cleanup()


def _run_webhook_server() -> None:
    import uvicorn

    from tgplatform.presentation.bot.dev_reload import _watch_root, uvicorn_reload_enabled

    settings = get_settings()
    reload = uvicorn_reload_enabled()
    _log.info(
        "Webhook rejimi — API server (setWebhook lifespan da): %s%s",
        settings.webhook_base(),
        " [auto-reload]" if reload else "",
    )
    reload_dir = str(_watch_root()) if reload else None
    uvicorn.run(
        "tgplatform.presentation.api.main:create_app",
        factory=True,
        host="0.0.0.0",  # noqa: S104 - container bind; port is published by compose only
        port=8001,
        log_level=settings.log_level.lower(),
        reload=reload,
        reload_dirs=[reload_dir] if reload_dir else None,
    )


def _run_polling_sync() -> None:
    asyncio.run(_run_polling())


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, log_format=settings.log_format)
    init_sentry(settings.sentry_dsn, settings.sentry_environment)
    if settings.is_webhook_mode:
        _run_webhook_server()
        return
    from tgplatform.presentation.bot.dev_reload import maybe_run_with_reload

    maybe_run_with_reload(_run_polling_sync)


if __name__ == "__main__":
    main()
