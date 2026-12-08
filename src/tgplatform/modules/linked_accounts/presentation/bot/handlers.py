"""Linked accounts — bot menyu (barcha foydalanuvchilar uchun, workspace'siz)."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from tgplatform.modules.linked_accounts.infrastructure.repo import UserLinkedAccountRepo
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import session_scope

__all__ = ["accounts_button_row", "router"]

router = Router(name="linked_accounts")

ACC_PREFIX = "acc:"


def accounts_button_row(count: int) -> list[InlineKeyboardButton]:
    label = f"📱 Akkauntlarim ({count})" if count else "📱 Akkauntlarim"
    return [
        InlineKeyboardButton(
            text=label,
            callback_data=f"{ACC_PREFIX}menu",
        )
    ]


def _webapp_url() -> str:
    base = get_settings().webapp_base_url.rstrip("/")
    return f"{base}/app/accounts"


def _accounts_kb(count: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🌐 Boshqarish (QR / telefon)",
                    web_app=WebAppInfo(url=_webapp_url()),
                )
            ],
            accounts_button_row(count),
        ]
    )


async def _format_list(owner_id: int) -> tuple[str, int]:
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        rows = await repo.list_by_owner(owner_id)
    if not rows:
        return (
            "📱 <b>Akkauntlarim</b>\n\n"
            "Hali ulangan Telegram akkaunt yo'q.\n"
            "QR yoki telefon orqali ulashingiz mumkin.\n\n"
            "Media kanal: o'zingiz yaratgan guruh/kanal ID yoki avtomatik yaratiladi.",
            0,
        )
    lines = ["📱 <b>Akkauntlarim</b>\n"]
    for i, row in enumerate(rows, 1):
        prem = " ⭐" if row.is_premium else ""
        uname = f"@{row.username}" if row.username else "—"
        media = row.media_chat_username or row.media_chat_id or "— (auto keyin)"
        lines.append(
            f"{i}. {row.first_name or '—'}{prem} · {row.phone_masked or uname}\n   Media: {media}"
        )
    lines.append(f"\n<b>Jami:</b> {len(rows)}")
    return "\n".join(lines), len(rows)


@router.callback_query(F.data == f"{ACC_PREFIX}menu")
async def handle_accounts_menu(callback: CallbackQuery) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return
    text, count = await _format_list(callback.from_user.id)
    await callback.answer()
    await callback.message.answer(text, reply_markup=_accounts_kb(count))


@router.message(F.text.regexp(r"^/accounts\b"))
async def handle_accounts_command(message: Message) -> None:
    if message.from_user is None:
        return
    text, count = await _format_list(message.from_user.id)
    await message.answer(text, reply_markup=_accounts_kb(count))
