"""Mijoz AI-suhbat FSM holati."""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class CustomerChat(StatesGroup):
    waiting = State()  # mijoz "Savol berish" bosgan — keyingi matn AI'ga boradi
