"""``/post`` RichText composer FSM holatlari.

Oqim ketma-ketligi:
    matn_kutilmoqda  -> foydalanuvchi post matnini (formatlash bilan) yuboradi
    kanal_tanlash    -> maqsad kanallar multi-select (inline toggle)
    jadval           -> "Hozir" yoki "Rejalashtirish" (sana/vaqt kiritish)
    tasdiqlash       -> preview ko'rsatiladi, "Chop etish" tasdiqlanadi

Bu modul faqat :class:`StatesGroup` e'lon qiladi — import paytida tarmoq/DB yo'q.
"""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["PostFlow"]


class PostFlow(StatesGroup):
    """RichText post composer bosqichlari."""

    matn_kutilmoqda = State()
    kanal_tanlash = State()
    jadval = State()
    tasdiqlash = State()
