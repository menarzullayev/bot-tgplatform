"""Moderatsiya inline-sozlama FSM holatlari.

``/modsettings`` inline panelida tugma bosilganda foydalanuvchidan yangi qiymat
(threshold yoki warn limit) so'raladi; javob shu holatlarda kutiladi. Import
paytida tarmoq/DB chaqiruvi YO'Q — faqat deklarativ holat ta'rifi.
"""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["ModSettingsState"]


class ModSettingsState(StatesGroup):
    """Inline sozlama oqimidagi kutish holatlari."""

    waiting_threshold = State()
    waiting_warn_limit = State()
