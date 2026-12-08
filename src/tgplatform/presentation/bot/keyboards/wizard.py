"""Owner wizard klaviaturalari — 5 qadamli sehrgar tugmalari."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.modules.ai.domain.persona import recommended_persona_tone
from tgplatform.shared.i18n import t
from tgplatform.shared.i18n.industry_emojis import industry_ui_icon_id
from tgplatform.shared.templates import PERSONA_TONES, IndustryCode, PersonaTone

ONB_NEXT = "onb:next"
ONB_SKIP = "onb:skip"
ONB_PERSONA_PREFIX = "onb:persona:"
ONB_PERSONA_PAGE_PREFIX = "onb:persona_page:"
ONB_GREETING_DEFAULT = "onb:greeting:default"
ONB_CHANGE_SETUP = "onb:change:setup"

PERSONA_PAGE_SIZE = 5

__all__ = [
    "ONB_CHANGE_SETUP",
    "ONB_GREETING_DEFAULT",
    "ONB_NEXT",
    "ONB_PERSONA_PAGE_PREFIX",
    "ONB_PERSONA_PREFIX",
    "ONB_SKIP",
    "PERSONA_PAGE_SIZE",
    "build_greeting_kb",
    "build_persona_kb",
    "build_skip_only_kb",
    "build_template_kb",
    "persona_page_count",
]


def persona_page_count() -> int:
    return (len(PERSONA_TONES) + PERSONA_PAGE_SIZE - 1) // PERSONA_PAGE_SIZE


def _persona_pages() -> list[list[PersonaTone]]:
    pages: list[list[PersonaTone]] = []
    for i in range(0, len(PERSONA_TONES), PERSONA_PAGE_SIZE):
        pages.append(list(PERSONA_TONES[i : i + PERSONA_PAGE_SIZE]))
    return pages


def _tone_btn(
    tone: PersonaTone,
    lang: str,
    *,
    recommended: PersonaTone,
) -> InlineKeyboardButton:
    icon_key = f"persona_{tone.value}"
    icon_id = industry_ui_icon_id(icon_key)
    style = "primary" if tone == recommended else None
    label = t(f"wizard.persona_btn.{tone.value}", lang)
    if tone == recommended:
        label = t("wizard.persona_recommended_btn", lang, label=label)
    cb = f"{ONB_PERSONA_PREFIX}{tone.value}"
    if icon_id:
        return InlineKeyboardButton(
            text=label,
            callback_data=cb,
            icon_custom_emoji_id=icon_id,
            style=style,
        )
    return InlineKeyboardButton(text=label, callback_data=cb, style=style)


def _page_nav_btn(lang: str, *, direction: str, callback_data: str) -> InlineKeyboardButton:
    icon_key = f"page_{direction}"
    icon_id = industry_ui_icon_id(icon_key)
    label = t(f"wizard.persona_page_{direction}", lang)
    if icon_id:
        return InlineKeyboardButton(
            text=label,
            callback_data=callback_data,
            icon_custom_emoji_id=icon_id,
        )
    return InlineKeyboardButton(text=label, callback_data=callback_data)


def build_template_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("wizard.confirm_btn", lang), callback_data=ONB_NEXT)],
        ]
    )


def build_persona_kb(
    lang: str,
    *,
    industry: str | IndustryCode,
    page: int = 0,
) -> InlineKeyboardMarkup:
    """2/5 — AI ohini; tavsiya etilgan variant primary; 5 ta / sahifa."""
    recommended = recommended_persona_tone(industry)
    pages = _persona_pages()
    page = max(0, min(page, len(pages) - 1))
    rows: list[list[InlineKeyboardButton]] = [
        [_tone_btn(tone, lang, recommended=recommended)] for tone in pages[page]
    ]

    if len(pages) > 1:
        nav: list[InlineKeyboardButton] = []
        if page > 0:
            nav.append(
                _page_nav_btn(
                    lang,
                    direction="prev",
                    callback_data=f"{ONB_PERSONA_PAGE_PREFIX}{page - 1}",
                )
            )
        if page < len(pages) - 1:
            nav.append(
                _page_nav_btn(
                    lang,
                    direction="next",
                    callback_data=f"{ONB_PERSONA_PAGE_PREFIX}{page + 1}",
                )
            )
        if nav:
            rows.append(nav)

    back_icon = industry_ui_icon_id("back")
    back_label = t("wizard.persona_change_setup_btn", lang)
    if back_icon:
        rows.append(
            [
                InlineKeyboardButton(
                    text=back_label,
                    callback_data=ONB_CHANGE_SETUP,
                    icon_custom_emoji_id=back_icon,
                )
            ]
        )
    else:
        rows.append([InlineKeyboardButton(text=back_label, callback_data=ONB_CHANGE_SETUP)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_greeting_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("wizard.greeting.use_default", lang),
                    callback_data=ONB_GREETING_DEFAULT,
                )
            ],
            [InlineKeyboardButton(text=t("wizard.skip_btn", lang), callback_data=ONB_SKIP)],
        ]
    )


def build_skip_only_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("wizard.skip_btn", lang), callback_data=ONB_SKIP)]
        ]
    )
