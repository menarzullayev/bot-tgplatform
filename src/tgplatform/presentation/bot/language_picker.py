"""Til tanlash Rich Message — qatorlar (detected bold) + inline keyboard."""

from __future__ import annotations

from typing import Any

from aiogram.types import Message

from tgplatform.presentation.bot.keyboards.language import (
    build_language_keyboard,
    order_langs_with_detected_first,
    resolve_auto_lang,
)
from tgplatform.shared.config import get_settings
from tgplatform.shared.i18n import LANG_INFO, t
from tgplatform.shared.i18n.emoji_flags import lang_flag_icon_id, pick_flag_pack
from tgplatform.shared.telegram.message_effects import (
    DEFAULT_PICKER_EFFECT_ID,
    DEFAULT_SELECTED_EFFECT_ID,
    resolve_message_effect_id,
)
from tgplatform.shared.telegram.rich_message import (
    markup_to_api_dict,
    send_rich_message,
)

# Inline qidiruvdan keyin picker xabarini edit qilish uchun.
_picker_message_by_user: dict[int, int] = {}

__all__ = [
    "build_language_picker_html",
    "deliver_language_picker",
    "pop_picker_message_id",
    "remember_picker_message_id",
    "send_language_picker",
]


def remember_picker_message_id(user_id: int, message_id: int) -> None:
    _picker_message_by_user[user_id] = message_id


def pop_picker_message_id(user_id: int) -> int | None:
    return _picker_message_by_user.pop(user_id, None)


def _flag_html(code: str, *, pack_key: str, text_html: str) -> str:
    info = LANG_INFO.get(code)
    alt = info.flag if info else "🏳️"
    icon_id = lang_flag_icon_id(code, pack_key=pack_key)
    flag = f'<tg-emoji emoji-id="{icon_id}">{alt}</tg-emoji>' if icon_id else alt
    return f"{flag} {text_html}"


def _line_html(code: str, *, pack_key: str, detected: str) -> str:
    label = t("lang.choose", code)
    text = f"<b>{label}</b>" if code == detected else label
    return f"<p>{_flag_html(code, pack_key=pack_key, text_html=text)}</p>"


def build_language_picker_html(
    *,
    subject_id: int,
    telegram_lang: str | None,
) -> str:
    """Har til alohida qator — faqat aniqlangan til bold."""
    pack_key = pick_flag_pack(subject_id=subject_id)
    detected, ordered = order_langs_with_detected_first(telegram_lang)
    return "".join(_line_html(c, pack_key=pack_key, detected=detected) for c in ordered)


def _effect_id_picker() -> str | None:
    return resolve_message_effect_id(
        get_settings().lang_picker_message_effect_id,
        default=DEFAULT_PICKER_EFFECT_ID,
    )


def _effect_id_selected() -> str | None:
    return resolve_message_effect_id(
        get_settings().lang_selected_message_effect_id,
        default=DEFAULT_SELECTED_EFFECT_ID,
    )


async def send_language_picker(
    bot_token: str,
    chat_id: int,
    *,
    subject_id: int,
    telegram_lang: str | None,
) -> dict[str, Any]:
    """sendRichMessage — til tanlash matni + keyboard."""
    ui = resolve_auto_lang(telegram_lang)
    html = build_language_picker_html(subject_id=subject_id, telegram_lang=telegram_lang)
    kb = build_language_keyboard(ui, subject_id=subject_id, telegram_lang=telegram_lang)
    markup = markup_to_api_dict(kb)
    result = await send_rich_message(
        bot_token,
        chat_id,
        html,
        reply_markup=markup,
        message_effect_id=_effect_id_picker(),
    )
    remember_picker_message_id(subject_id, int(result.get("message_id", 0)))
    return result


async def deliver_language_picker(message: Message, *, telegram_lang: str | None) -> None:
    if message.from_user is None or message.bot is None:
        return
    await send_language_picker(
        message.bot.token,
        message.chat.id,
        subject_id=message.from_user.id,
        telegram_lang=telegram_lang,
    )


def selected_message_effect_id() -> str | None:
    """Til tanlanganda sendRichMessage effekti (🎉 default)."""
    return _effect_id_selected()
