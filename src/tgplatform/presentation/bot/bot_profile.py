"""Master bot profili — tavsif va inline placeholder yo'riqnomasi."""

from __future__ import annotations

import logging

from aiogram import Bot

from tgplatform.shared.i18n import CORE_LANGS, t

_log = logging.getLogger(__name__)

__all__ = ["sync_master_bot_profile"]


async def sync_master_bot_profile(bot: Bot) -> None:
    """Bot profil matnlarini yangilaydi (inline placeholder BotFather orqali)."""
    for lang in CORE_LANGS:
        try:
            await bot.set_my_description(
                t("bot.profile.description", lang),
                language_code=lang,
            )
            await bot.set_my_short_description(
                t("bot.profile.short_description", lang),
                language_code=lang,
            )
        except Exception:
            _log.warning("bot profil sync xato lang=%s", lang, exc_info=True)
