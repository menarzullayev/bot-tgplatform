"""Platform setup FSM."""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["PlatformSetup"]


class PlatformSetup(StatesGroup):
    owner = State()
    owner_id = State()
    slug = State()
    name = State()
    industry = State()
    industry_confirm = State()
