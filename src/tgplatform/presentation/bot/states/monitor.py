"""Monitor moduli FSM holatlari (bot tomoni — boshqaruv UI).

``.add`` oqimi ikki bosqichli: foydalanuvchi targetni yuboradi, so'ng inline
"Rozilik bor — tasdiqlash" tugmasini bosadi. Tasdiqlashgacha target
qo'shilmaydi. Kutilayotgan target shu holatda (``confirming``) FSM-data'da
saqlanadi.

Bu modul faqat holat (state) e'lon qiladi — import paytida tarmoq/DB chaqiruvi
YO'Q, biznes mantiq handler faylida.
"""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["MonitorAdd"]


class MonitorAdd(StatesGroup):
    """``.add`` rozilik-attestatsiya oqimi."""

    confirming = State()
