"""Owner onboarding wizard FSM (post-approval) — 5 qadam, har biri skip mumkin.

Tasdiqlangan owner uchun chuqur sehrgar: industry template tasdig'i, AI persona
ohangi, mijozga salom xabar, birinchi kanal ulash (skip mumkin), jamoa taklifi
(skip mumkin). Har qadam ``tenant.settings`` ichiga yoziladi.

Eski 2-qadamli ``kanal/modullar`` oqimi 5-qadamga kengaytirildi. ``modullar``
holati endi yo'q — industry template avtomatik modullarni yoqib qo'yadi.
"""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["Onboarding"]


class Onboarding(StatesGroup):
    template = State()  # 1/5 — industry preset tasdig'i (modullar avto)
    persona = State()   # 2/5 — AI ohangi (formal / friendly / concise)
    greeting = State()  # 3/5 — mijozga salom xabarni belgilash
    kanal = State()     # 4/5 — Telegram kanal ulash (skip mumkin)
    invite = State()    # 5/5 — jamoa taklif qilish (skip mumkin)
