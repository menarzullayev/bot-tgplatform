"""Platform setup klaviaturalari — styled + ixtiyoriy custom emoji icon."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.modules.platform_setup.application.setup_mode import (
    DEFAULT_PLATFORM_NAME,
    DEFAULT_PLATFORM_SLUG,
)
from tgplatform.shared.i18n import t
from tgplatform.shared.i18n.emoji_flags import UI_ICON_CUSTOM_EMOJI

SETUP_PREFIX = "setup:"
SETUP_OWNER_ME = f"{SETUP_PREFIX}owner:me"
SETUP_OWNER_ASK = f"{SETUP_PREFIX}owner:ask"
SETUP_SLUG_DEFAULT = f"{SETUP_PREFIX}slug:{DEFAULT_PLATFORM_SLUG}"
SETUP_NAME_DEFAULT = f"{SETUP_PREFIX}name:{DEFAULT_PLATFORM_SLUG}"


def _btn(
    text: str,
    *,
    callback_data: str,
    style: str | None = None,
    icon_key: str | None = None,
) -> InlineKeyboardButton:
    icon_id = UI_ICON_CUSTOM_EMOJI.get(icon_key) if icon_key else None
    if icon_id and style:
        return InlineKeyboardButton(
            text=text,
            callback_data=callback_data,
            icon_custom_emoji_id=icon_id,
            style=style,
        )
    if icon_id:
        return InlineKeyboardButton(
            text=text,
            callback_data=callback_data,
            icon_custom_emoji_id=icon_id,
        )
    if style:
        return InlineKeyboardButton(text=text, callback_data=callback_data, style=style)
    return InlineKeyboardButton(text=text, callback_data=callback_data)


def build_owner_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    t("platform_setup.owner_me_btn", lang),
                    callback_data=SETUP_OWNER_ME,
                    style="primary",
                    icon_key="check",
                )
            ],
            [
                _btn(
                    t("platform_setup.owner_ask_btn", lang),
                    callback_data=SETUP_OWNER_ASK,
                    icon_key="user",
                )
            ],
        ]
    )


def build_slug_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    t("platform_setup.slug_default_btn", lang, slug=DEFAULT_PLATFORM_SLUG),
                    callback_data=SETUP_SLUG_DEFAULT,
                    style="primary",
                )
            ],
        ]
    )


def build_name_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    t("platform_setup.name_default_btn", lang, name=DEFAULT_PLATFORM_NAME),
                    callback_data=SETUP_NAME_DEFAULT,
                    style="primary",
                )
            ],
        ]
    )
