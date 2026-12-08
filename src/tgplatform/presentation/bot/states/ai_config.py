"""AI Chatbot sozlamalari uchun FSM holatlari.

Ikki interaktiv oqim mavjud:
  * ``adding_topic`` — foydalanuvchi taqiqlangan mavzu (kalit-so'z) matnini
    kutyapmiz;
  * ``uploading_doc`` — foydalanuvchi bilim bazasi uchun hujjat (fayl)
    yuborishini kutyapmiz.

Holatlar faqat marker — biror tarmoq/DB chaqiruvi import paytida (yoki bu yerda
umuman) sodir bo'lmaydi.
"""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["AiConfigStates"]


class AiConfigStates(StatesGroup):
    """AI sozlamalari panelidagi interaktiv kiritish holatlari."""

    adding_topic = State()
    uploading_doc = State()
