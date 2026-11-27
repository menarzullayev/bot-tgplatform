"""Til tanlash klaviaturasi — top tillar tugmalari (+ kelajakda 🔎 qidiruv).

100+ til bo'lsa ham 100 tugma EMAS: core/top tillar ko'rsatiladi, qolgani qidiruv
orqali (callback `lang:set:<code>`).
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.core.i18n import CORE_LANGS, DEFAULT_LANG, LANG_INFO, available_langs, t
from tgplatform.core.i18n.emoji_flags import (
    SEARCH_ICON_ALT,
    lang_flag_icon_id,
    pick_flag_pack,
    search_flag_icon_id,
)

LANG_SET_PREFIX = "lang:set:"

# Sarlavha — 4 ta core til.
PICKER_HEADER_LANGS = CORE_LANGS


def resolve_auto_lang(telegram_lang: str | None) -> str:
    """Telegram `language_code` → core til (masalan en-US → en)."""
    if not telegram_lang:
        return DEFAULT_LANG
    if telegram_lang in CORE_LANGS:
        return telegram_lang
    base = telegram_lang.split("-", 1)[0]
    if base in CORE_LANGS:
        return base
    return DEFAULT_LANG


def order_langs_with_detected_first(telegram_lang: str | None) -> tuple[str, list[str]]:
    """Aniqlangan til birinchi, qolganlari CORE_LANGS tartibida."""
    detected = resolve_auto_lang(telegram_lang)
    rest = [c for c in _base_lang_order() if c != detected]
    return detected, [detected, *rest]


def _base_lang_order() -> list[str]:
    langs = available_langs() or list(CORE_LANGS)
    return [c for c in CORE_LANGS if c in langs] + [c for c in langs if c not in CORE_LANGS]


def _lang_button(
    code: str,
    *,
    pack_key: str,
    highlighted: bool = False,
) -> InlineKeyboardButton:
    info = LANG_INFO.get(code)
    icon_id = lang_flag_icon_id(code, pack_key=pack_key)
    style = "primary" if highlighted else None
    if info and icon_id:
        return InlineKeyboardButton(
            text=info.native,
            callback_data=f"{LANG_SET_PREFIX}{code}",
            icon_custom_emoji_id=icon_id,
            style=style,
        )
    label = f"{info.flag} {info.native}" if info else code
    return InlineKeyboardButton(
        text=label,
        callback_data=f"{LANG_SET_PREFIX}{code}",
        style=style,
    )


def _search_button(*, ui_lang: str, pack_key: str) -> InlineKeyboardButton:
    icon_id = search_flag_icon_id(pack_key=pack_key)
    label = t("common.search_lang", ui_lang)
    if icon_id:
        label = label.replace(SEARCH_ICON_ALT, "", 1).strip()
        return InlineKeyboardButton(
            text=label,
            switch_inline_query_current_chat="lang ",
            icon_custom_emoji_id=icon_id,
        )
    return InlineKeyboardButton(
        text=label,
        switch_inline_query_current_chat="lang ",
    )


def build_language_keyboard(
    ui_lang: str = "en",
    *,
    subject_id: int | None = None,
    telegram_lang: str | None = None,
) -> InlineKeyboardMarkup:
    """Top tillar tugmalari — aniqlangan til birinchi (primary style)."""
    pack_key = pick_flag_pack(subject_id=subject_id or 0)
    detected, ordered = order_langs_with_detected_first(telegram_lang)

    buttons = [
        _lang_button(code, pack_key=pack_key, highlighted=(code == detected))
        for code in ordered
    ]
    rows: list[list[InlineKeyboardButton]] = [
        buttons[i : i + 2] for i in range(0, len(buttons), 2)
    ]
    rows.append([_search_button(ui_lang=ui_lang, pack_key=pack_key)])
    return InlineKeyboardMarkup(inline_keyboard=rows)
