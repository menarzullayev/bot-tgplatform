"""Industry tanlash klaviaturalari — 6+Ko'proq, custom animated emoji icon."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.core.i18n import t
from tgplatform.core.i18n.industry_emojis import industry_icon_id, industry_ui_icon_id
from tgplatform.core.templates import INDUSTRIES, IndustryCode, get_template

INDUSTRY_PREFIX = "ind:"

# Setup wizard: 6 ta mashhur + qolganlari «Ko'proq» orqali.
POPULAR_INDUSTRIES: tuple[IndustryCode, ...] = (
    IndustryCode.RESTAURANT,
    IndustryCode.ONLINE_STORE,
    IndustryCode.CLINIC,
    IndustryCode.EDUCATION,
    IndustryCode.IT_TECH,
    IndustryCode.OTHER,
)

__all__ = [
    "INDUSTRY_PREFIX",
    "POPULAR_INDUSTRIES",
    "build_industry_confirm_kb",
    "build_industry_kb",
    "build_setup_industry_kb",
]


def _industry_label(code: IndustryCode, lang: str) -> str:
    return t(f"industry.{code.value}", lang)


def _industry_btn(
    code: IndustryCode,
    lang: str,
    *,
    callback_prefix: str,
    style: str | None = None,
) -> InlineKeyboardButton:
    icon_id = industry_icon_id(code)
    label = _industry_label(code, lang)
    cb = f"{callback_prefix}{code.value}"
    if icon_id:
        return InlineKeyboardButton(
            text=label,
            callback_data=cb,
            icon_custom_emoji_id=icon_id,
            style=style,
        )
    tmpl = get_template(code)
    return InlineKeyboardButton(
        text=f"{tmpl.icon} {label}",
        callback_data=cb,
        style=style,
    )


def _ui_btn(
    text: str,
    callback_data: str,
    *,
    icon_key: str | None = None,
    style: str | None = None,
) -> InlineKeyboardButton:
    icon_id = industry_ui_icon_id(icon_key) if icon_key else None
    if icon_id:
        return InlineKeyboardButton(
            text=text,
            callback_data=callback_data,
            icon_custom_emoji_id=icon_id,
            style=style,
        )
    return InlineKeyboardButton(text=text, callback_data=callback_data, style=style)


def build_industry_kb(lang: str) -> InlineKeyboardMarkup:
    """15 ta tarmoq — 2-ustun grid (legacy / onboarding)."""
    return build_setup_industry_kb(lang, callback_prefix=INDUSTRY_PREFIX, expanded=True)


def build_setup_industry_kb(
    lang: str,
    *,
    callback_prefix: str,
    expanded: bool = False,
    more_callback: str | None = None,
    back_callback: str | None = None,
) -> InlineKeyboardMarkup:
    """Setup wizard: 6 mashhur yoki to'liq ro'yxat (+ Ko'proq / Orqaga)."""
    if expanded:
        codes = list(INDUSTRIES)
    else:
        codes = list(POPULAR_INDUSTRIES)

    buttons = [
        _industry_btn(code, lang, callback_prefix=callback_prefix) for code in codes
    ]
    rows: list[list[InlineKeyboardButton]] = [
        buttons[i : i + 2] for i in range(0, len(buttons), 2)
    ]

    nav: list[InlineKeyboardButton] = []
    if not expanded and more_callback:
        nav.append(
            _ui_btn(
                t("platform_setup.industry_more_btn", lang),
                more_callback,
                icon_key="more",
            )
        )
    if expanded and back_callback:
        nav.append(
            _ui_btn(
                t("platform_setup.industry_back_compact_btn", lang),
                back_callback,
                icon_key="back",
            )
        )
    if nav:
        rows.append(nav)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_industry_confirm_kb(
    lang: str,
    *,
    confirm_callback: str,
    back_callback: str,
) -> InlineKeyboardMarkup:
    """Tasdiqlash — primary «Yaratish» + Orqaga."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _ui_btn(
                    t("platform_setup.industry_confirm_btn", lang),
                    confirm_callback,
                    icon_key="confirm",
                    style="primary",
                )
            ],
            [
                _ui_btn(
                    t("platform_setup.industry_back_pick_btn", lang),
                    back_callback,
                    icon_key="back",
                )
            ],
        ]
    )
