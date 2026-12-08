"""Mini App klaviatura helperi (build_start_keyboard).

`/start` handler endi `language.py` da (til gate bilan). Bu modul faqat Mini App
tugmasini quruvchi sof funksiyani eksport qiladi — til oqimi shuni ishlatadi.
Import paytida tarmoq/DB chaqiruvi yo'q.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

__all__ = ["build_start_keyboard", "router"]

# Bo'sh router — start moduli endi handler ushlamaydi (til oqimi /start ni boshqaradi).
router = Router(name="start")

# Mini App URL'i odatda tenant settings'idan keladi; bu yerda platforma default'i.
DEFAULT_WEBAPP_URL: str = "https://app.tgplatform.local/"


def build_start_keyboard(webapp_url: str = DEFAULT_WEBAPP_URL) -> InlineKeyboardMarkup:
    """Mini App tugmasi bilan inline klaviatura quradi (tarmoqsiz, sof funksiya)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚀 Boshqaruv paneli",
                    web_app=WebAppInfo(url=webapp_url),
                )
            ]
        ]
    )
