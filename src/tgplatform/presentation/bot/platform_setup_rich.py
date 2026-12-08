"""Platform setup wizard — Rich Message (progress + edit oqimi)."""

from __future__ import annotations

import logging
from typing import Any

from aiogram import Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup

from tgplatform.shared.config import get_settings
from tgplatform.shared.i18n import t
from tgplatform.shared.i18n.industry_emojis import industry_icon_id
from tgplatform.shared.i18n.module_labels import format_module_labels_html
from tgplatform.shared.telegram.rich_message import (
    edit_rich_message,
    markup_to_api_dict,
    send_rich_message,
)
from tgplatform.shared.templates import IndustryCode, get_template

_log = logging.getLogger(__name__)

SETUP_MSG_ID_KEY = "setup_wizard_message_id"
SETUP_TOTAL_STEPS = 5

__all__ = [
    "SETUP_MSG_ID_KEY",
    "SETUP_TOTAL_STEPS",
    "build_setup_step_html",
    "industry_confirm_preview",
    "progress_dots",
    "setup_name_preview",
    "show_setup_step",
    "workspace_url_preview",
]


def progress_dots(current: int, total: int = SETUP_TOTAL_STEPS) -> str:
    """●○○○○ — Unicode, custom emoji ID kerak emas."""
    n = max(1, min(current, total))
    return "●" * n + "○" * (total - n)


def workspace_url_preview(slug: str) -> str:
    """Mini App URL ko'rinishi — foydalanuvchiga preview."""
    base = get_settings().webapp_base_url.rstrip("/")
    return f"{base}/{slug}"


def setup_name_preview(name: str, lang: str) -> str:
    """Ko'rinadigan nom qayerda chiqishi — salom matni."""
    return t("platform_setup.name_preview", lang, name=name)


def _industry_display(industry: str, lang: str) -> str:
    """Tasdiq ekrani — faqat matn (emoji tugmada, Rich'da takrorlanmasin)."""
    try:
        code = IndustryCode(industry)
    except ValueError:
        code = IndustryCode.OTHER
    return t(f"industry.{code.value}", lang)


def industry_confirm_preview(
    industry: str,
    lang: str,
    *,
    tenant_name: str,
    slug: str,
    url_preview: str,
    owner_id: int,
) -> str:
    """Tanlangan soha — xulosa, salom snippet, modullar, keyingi qadam."""
    tmpl = get_template(industry)
    industry_label = _industry_display(industry, lang)
    greeting = t(tmpl.greeting_key, lang, business=tenant_name)
    modules_html = format_module_labels_html(tmpl.modules, lang)
    icon_id = industry_icon_id(industry)
    industry_line = (
        f"<p><b>{industry_label}</b></p>"
        if icon_id
        else f"<p>{tmpl.icon} <b>{industry_label}</b></p>"
    )
    recap = t(
        "platform_setup.industry_recap",
        lang,
        name=tenant_name,
        slug=slug,
        url_preview=url_preview,
        owner_id=owner_id,
    )
    return t(
        "platform_setup.industry_preview",
        lang,
        recap=recap,
        industry_line=industry_line,
        greeting=greeting,
        modules_html=modules_html,
        persona_hint=t("platform_setup.industry_persona_hint", lang),
    )


def build_setup_step_html(lang: str, step: int, body_key: str, **fmt: Any) -> str:
    title = t("platform_setup.title", lang)
    body = t(body_key, lang, step=step, **fmt)
    return f"<p>{progress_dots(step)}</p><h2>{title}</h2>{body}"


async def show_setup_step(
    bot: Bot,
    chat_id: int,
    state: FSMContext,
    *,
    lang: str,
    step: int,
    body_key: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    force_message_id: int | None = None,
    **fmt: Any,
) -> int:
    """Bitta wizard xabarini Rich edit qiladi yoki yangi yuboradi."""
    html = build_setup_step_html(lang, step, body_key, **fmt)
    markup = markup_to_api_dict(reply_markup) if reply_markup is not None else None
    token = bot.token
    data = await state.get_data()
    message_id = force_message_id or data.get(SETUP_MSG_ID_KEY)

    if message_id is not None:
        try:
            await edit_rich_message(
                token,
                chat_id,
                int(message_id),
                html,
                reply_markup=markup,
            )
            mid = int(message_id)
            await state.update_data({SETUP_MSG_ID_KEY: mid})
            return mid
        except Exception:
            _log.warning("setup rich edit xato, yangi xabar yuboriladi", exc_info=True)

    result = await send_rich_message(token, chat_id, html, reply_markup=markup)
    mid = int(result.get("message_id", 0))
    if mid:
        await state.update_data({SETUP_MSG_ID_KEY: mid})
    return mid
