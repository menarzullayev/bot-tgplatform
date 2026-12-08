"""Marketplace klaviaturasi — ref'siz keladigan foydalanuvchiga discoverable tenant'lar ro'yxati."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from tgplatform.shared.i18n import t
from tgplatform.shared.tenancy.models import Tenant

MKT_ENTER_PREFIX = "mkt:enter:"


def build_marketplace_kb(tenants: list[Tenant], lang: str) -> InlineKeyboardMarkup:
    """Discoverable tenant'lar ro'yxati + 'workspace ochaman' havola."""
    rows: list[list[InlineKeyboardButton]] = []
    for ten in tenants:
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"🏪 {ten.name}", callback_data=f"{MKT_ENTER_PREFIX}{ten.id}"
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(
                text=t("marketplace.open_own_btn", lang), callback_data="intent:owner"
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
