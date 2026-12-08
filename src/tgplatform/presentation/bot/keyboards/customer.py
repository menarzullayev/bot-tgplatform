"""Mijoz va owner-onboarding klaviaturalari (i18n)."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.shared.i18n import t


def build_customer_kb(lang: str) -> InlineKeyboardMarkup:
    """Mijoz xizmat tugmalari: savol berish / operator / katalog."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("customer.ask", lang), callback_data="cust:ask")],
            [
                InlineKeyboardButton(
                    text=t("customer.operator", lang), callback_data="cust:operator"
                ),
                InlineKeyboardButton(
                    text=t("customer.catalog", lang), callback_data="cust:catalog"
                ),
            ],
        ]
    )


def build_onboarding_offer_kb(lang: str) -> InlineKeyboardMarkup:
    """Owner setup tugamagan: sozlashni boshlash / boshqaruv menyu."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t("owner.setup_btn", lang), callback_data="onb:start")],
            [InlineKeyboardButton(text=t("owner.menu_btn", lang), callback_data="nav:home")],
        ]
    )


def build_checklist_kb(lang: str) -> InlineKeyboardMarkup:
    """Progress checklist: sozlashni davom ettirish (onboarding sehrgarini boshlaydi)."""
    btn = InlineKeyboardButton(text=t("checklist.continue_btn", lang), callback_data="onb:start")
    return InlineKeyboardMarkup(inline_keyboard=[[btn]])
