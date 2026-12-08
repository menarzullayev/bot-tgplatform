"""Bot runtime — polling va webhook uchun umumiy dispatcher + bot registry."""

from __future__ import annotations

import logging
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.types import Update

from tgplatform.presentation.bot import __main__ as bot_main
from tgplatform.shared.config import Settings, get_settings
from tgplatform.shared.db.bootstrap import ensure_schema
from tgplatform.shared.db.session import init_engine, session_scope
from tgplatform.shared.i18n import load_catalog, seed_translations
from tgplatform.shared.telegram.aiogram_factory import BotRegistry, _bot_id_from_token

_log = logging.getLogger(__name__)

__all__ = ["BotApplication", "get_bot_application", "reset_bot_application"]


class BotApplication:
    """Dispatcher, registry va botlar — polling/webhook uchun yagona runtime."""

    def __init__(self) -> None:
        self.dp: Dispatcher | None = None
        self.registry: BotRegistry | None = None
        self.bots: list[Bot] = []
        self._initialized = False

    async def initialize(self) -> None:
        if self._initialized:
            return
        settings = get_settings()
        ensure_schema()
        init_engine(settings.database_url)

        async with session_scope() as session:
            await seed_translations(session)
            await load_catalog(session)

        self.dp = bot_main.build_dispatcher()
        self.registry = BotRegistry()
        self.bots = await bot_main._load_bots(self.registry)
        if not self.bots:
            raise RuntimeError("Faol bot topilmadi (.env MASTER_BOT_TOKEN yoki DB TenantBot).")
        self._initialized = True
        _log.info("BotApplication tayyor: %d bot", len(self.bots))
        for bot in self.bots:
            try:
                from tgplatform.presentation.bot.bot_profile import sync_master_bot_profile

                await sync_master_bot_profile(bot)
            except Exception:
                _log.warning("bot profil sync o'tkazib yuborildi", exc_info=True)

    async def feed_update(self, bot_id: int, update_data: dict[str, Any]) -> None:
        if not self._initialized or self.dp is None or self.registry is None:
            raise RuntimeError("BotApplication initialize qilinmagan")
        bot = self.registry.get(bot_id)
        if bot is None:
            raise LookupError(f"Bot topilmadi: bot_id={bot_id}")
        update = Update.model_validate(update_data)
        await self.dp.feed_update(bot, update)

    async def start_polling(self) -> None:
        await self.initialize()
        if not (self.dp is not None):
            raise RuntimeError("internal invariant violated")
        for bot in self.bots:
            await bot.delete_webhook(drop_pending_updates=True)
            _log.info("deleteWebhook (polling rejimi) bot_id=%s", _bot_id_from_token(bot.token))
        try:
            await self.dp.start_polling(*self.bots)
        finally:
            if self.registry is not None:
                await self.registry.close()

    async def register_webhooks(self, settings: Settings | None = None) -> list[dict[str, Any]]:
        await self.initialize()
        s = settings or get_settings()
        results: list[dict[str, Any]] = []
        for bot in self.bots:
            bot_id = _bot_id_from_token(bot.token)
            if bot_id is None:
                continue
            url = s.webhook_url_for(bot_id)
            kwargs: dict[str, Any] = {"url": url, "drop_pending_updates": True}
            if s.webhook_secret:
                kwargs["secret_token"] = s.webhook_secret
            info = await bot.set_webhook(**kwargs)
            results.append({"bot_id": bot_id, "url": url, "ok": bool(info)})
            _log.info("setWebhook bot_id=%s url=%s", bot_id, url)
        return results

    async def delete_webhooks(self) -> None:
        if not self._initialized:
            return
        for bot in self.bots:
            try:
                await bot.delete_webhook(drop_pending_updates=False)
            except Exception:
                _log.warning(
                    "deleteWebhook xato bot_id=%s", _bot_id_from_token(bot.token), exc_info=True
                )

    async def webhook_info(self) -> list[dict[str, Any]]:
        await self.initialize()
        out: list[dict[str, Any]] = []
        for bot in self.bots:
            bot_id = _bot_id_from_token(bot.token)
            wh = await bot.get_webhook_info()
            out.append(
                {
                    "bot_id": bot_id,
                    "url": wh.url,
                    "pending_update_count": wh.pending_update_count,
                    "last_error_message": wh.last_error_message,
                }
            )
        return out

    async def shutdown(self) -> None:
        if self.registry is not None:
            await self.registry.close()
        self._initialized = False
        self.dp = None
        self.registry = None
        self.bots = []


_app: BotApplication | None = None


async def get_bot_application() -> BotApplication:
    global _app
    if _app is None:
        _app = BotApplication()
        await _app.initialize()
    return _app


def reset_bot_application() -> None:
    global _app
    _app = None
