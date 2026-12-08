"""Fallback handler — hali ulanmagan ('reja') buyruqlar uchun "tez orada" javobi.

build_dispatcher'da ENG OXIRGI include qilinadi — faqat boshqa hech bir handler
ushlamagan "/buyruq" shu yerga tushadi (jim qolish o'rniga muloyim javob).
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="fallback")


@router.message(F.text.startswith("/"))
async def handle_unknown_command(message: Message, tenant: TenantContext) -> None:
    await message.answer(
        "🔜 Bu buyruq hali ulanmagan — tez orada qo'shiladi.\n"
        "Hozircha /menu orqali mavjud modullardan foydalaning."
    )
