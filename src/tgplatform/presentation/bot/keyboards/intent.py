"""Niyat tanlash (intent chooser) + signup tasdiq klaviaturalari (i18n)."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.shared.i18n import t

INTENT_OWNER = "intent:owner"
INTENT_CUSTOMER = "intent:customer"
SIGNUP_APPLY = "signup:apply"
SIGNUP_APPROVE_PREFIX = "signup:approve:"
SIGNUP_REJECT_PREFIX = "signup:reject:"


def build_intent_kb(lang: str) -> InlineKeyboardMarkup:
    """Roli yo'q foydalanuvchiga: workspace ochish (prospekt) yoki mijoz."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("intent.owner", lang), callback_data=INTENT_OWNER)],
            [InlineKeyboardButton(text=t("intent.customer", lang), callback_data=INTENT_CUSTOMER)],
        ]
    )


def build_signup_review_kb(req_id: int, lang: str) -> InlineKeyboardMarkup:
    """Egasi/adminga signup so'rovini tasdiqlash/rad etish tugmalari."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("signup.approve_btn", lang),
                    callback_data=f"{SIGNUP_APPROVE_PREFIX}{req_id}",
                ),
                InlineKeyboardButton(
                    text=t("signup.reject_btn", lang),
                    callback_data=f"{SIGNUP_REJECT_PREFIX}{req_id}",
                ),
            ]
        ]
    )


def build_signup_reapply_kb(lang: str) -> InlineKeyboardMarkup:
    """Rad etilgan/yo'q so'rov uchun qayta yuborish tugmasi."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("signup.reapply_btn", lang), callback_data=SIGNUP_APPLY)]
        ]
    )
