"""Asosiy menyu inline-klaviaturasi — botda navigatsiya (Mini App'siz to'liq UX).

11 modul tugmalari (claudeDesign sidebar bilan bir xil). Callback sxema: "nav:<key>".
Sof funksiyalar — import paytida tarmoq yo'q.
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

#: (callback key, ko'rinadigan label) — claudeDesign sidebar bilan mos.
MODULES: list[tuple[str, str]] = [
    ("overview", "📊 Boshqaruv paneli"),
    ("content", "📝 Kontent"),
    ("ai", "🤖 AI Chatbot"),
    ("inbox", "💬 Inbox"),
    ("moderation", "🛡 Moderatsiya"),
    ("analytics", "📈 Analitika"),
    ("monitor", "🛰 Kuzatuv"),
    ("crm", "👥 CRM"),
    ("billing", "⭐️ Billing"),
    ("settings", "⚙️ Sozlamalar"),
    ("onboarding", "🚀 Onboarding sehrgari"),
]

NAV_PREFIX = "nav:"


def build_main_menu() -> InlineKeyboardMarkup:
    """11 modulni 2-ustunli grid sifatida chiqaradi."""
    rows: list[list[InlineKeyboardButton]] = []
    buttons = [
        InlineKeyboardButton(text=label, callback_data=f"{NAV_PREFIX}{key}")
        for key, label in MODULES
    ]
    for i in range(0, len(buttons), 2):
        rows.append(buttons[i : i + 2])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_back_button() -> InlineKeyboardMarkup:
    """Asosiy menyuga qaytish tugmasi."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"{NAV_PREFIX}home")]
        ]
    )
