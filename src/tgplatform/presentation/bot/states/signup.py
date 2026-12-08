"""Workspace signup (B2B) FSM holatlari — biznes nomi → industry → tasdiq."""

from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup

__all__ = ["Signup"]


class Signup(StatesGroup):
    business_name = State()  # "Workspace ochaman" tanlangach — biznes nomi kutilmoqda
    industry = State()  # nom kelgach — tarmoq tanlash (15 dan biri)
