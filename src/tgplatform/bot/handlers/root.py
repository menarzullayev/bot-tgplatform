"""ROOT admin bot panel — platform god-mode."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from tgplatform.bot.routing import build_root_home_view
from tgplatform.bot.start_dispatch import deliver_start_view
from tgplatform.core.db.session import session_scope
from tgplatform.core.i18n import get_user_lang
from tgplatform.core.linked_accounts.audit import log_root_action
from tgplatform.core.linked_accounts.repo import UserLinkedAccountRepo
from tgplatform.core.linked_accounts.root import is_root_admin
from tgplatform.core.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="root")

ROOT_PREFIX = "root:"


async def _require_root(callback: CallbackQuery) -> int | None:
    if callback.from_user is None:
        await callback.answer()
        return None
    if not is_root_admin(callback.from_user.id):
        await callback.answer("Faqat ROOT admin", show_alert=True)
        return None
    return callback.from_user.id


def _back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ ROOT panel", callback_data=f"{ROOT_PREFIX}panel")]
        ]
    )


@router.message(Command("root"))
async def cmd_root(message: Message, state: FSMContext, tenant: TenantContext) -> None:
    if message.from_user is None or not is_root_admin(message.from_user.id):
        await message.answer("Bu buyruq faqat ROOT admin uchun.")
        return
    name = message.from_user.first_name or ""
    async with session_scope() as session:
        lang = await get_user_lang(session, tenant.tenant_id, message.from_user.id) or "uz"
        view = await build_root_home_view(session, lang, name)
    await deliver_start_view(message, state, view, tenant.tenant_id)


@router.callback_query(F.data == f"{ROOT_PREFIX}panel")
@router.callback_query(F.data == f"{ROOT_PREFIX}stats")
async def handle_root_panel(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    actor = await _require_root(callback)
    if actor is None or callback.message is None:
        return
    name = callback.from_user.first_name or "" if callback.from_user else ""
    async with session_scope() as session:
        lang = await get_user_lang(session, tenant.tenant_id, actor) or "uz"
        view = await build_root_home_view(session, lang, name)
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.panel",
            payload={"view": "root_home"},
        )
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await deliver_start_view(callback.message, state, view, tenant.tenant_id)


@router.callback_query(F.data == f"{ROOT_PREFIX}owners")
async def handle_root_owners(callback: CallbackQuery) -> None:
    actor = await _require_root(callback)
    if actor is None or not isinstance(callback.message, Message):
        return
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        owners = await repo.list_owner_summaries(limit=30)
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.list_owners",
            payload={"count": len(owners)},
        )
    if not owners:
        await callback.answer()
        await callback.message.answer(
            "👤 Hali hech kim account ulamagan.",
            reply_markup=_back_kb(),
        )
        return
    lines = ["👤 <b>Account egalari</b>\n"]
    buttons: list[list[InlineKeyboardButton]] = []
    for row in owners:
        lines.append(f"• <code>{row.owner_telegram_id}</code> — {row.account_count} ta")
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{row.owner_telegram_id} ({row.account_count})",
                    callback_data=f"{ROOT_PREFIX}owner:{row.owner_telegram_id}",
                )
            ]
        )
    buttons.append([InlineKeyboardButton(text="◀️ ROOT panel", callback_data=f"{ROOT_PREFIX}panel")])
    await callback.answer()
    await callback.message.answer(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data == f"{ROOT_PREFIX}all")
async def handle_root_all_accounts(callback: CallbackQuery) -> None:
    actor = await _require_root(callback)
    if actor is None or not isinstance(callback.message, Message):
        return
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        rows = await repo.list_all(limit=20)
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.list_all",
            payload={"count": len(rows)},
        )
    if not rows:
        await callback.answer()
        await callback.message.answer("📋 Ulangan account yo'q.", reply_markup=_back_kb())
        return
    lines = ["📋 <b>Barcha accountlar</b> (oxirgi 20)\n"]
    buttons: list[list[InlineKeyboardButton]] = []
    for row in rows:
        label = row.phone_masked or row.username or str(row.linked_telegram_id)
        lines.append(f"• #{row.id} owner=<code>{row.owner_telegram_id}</code> {label}")
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"#{row.id} · {label}",
                    callback_data=f"{ROOT_PREFIX}acc:{row.id}",
                )
            ]
        )
    buttons.append([InlineKeyboardButton(text="◀️ ROOT panel", callback_data=f"{ROOT_PREFIX}panel")])
    await callback.answer()
    await callback.message.answer(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith(f"{ROOT_PREFIX}owner:"))
async def handle_root_owner_accounts(callback: CallbackQuery) -> None:
    actor = await _require_root(callback)
    if actor is None or not isinstance(callback.message, Message) or callback.data is None:
        return
    owner_id = int(callback.data.removeprefix(f"{ROOT_PREFIX}owner:"))
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        rows = await repo.list_by_owner(owner_id)
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.owner_accounts",
            payload={"owner_id": owner_id, "count": len(rows)},
        )
    if not rows:
        await callback.answer()
        await callback.message.answer(
            f"Owner <code>{owner_id}</code> da account yo'q.",
            reply_markup=_back_kb(),
        )
        return
    lines = [f"👤 Owner <code>{owner_id}</code> — {len(rows)} ta account\n"]
    buttons: list[list[InlineKeyboardButton]] = []
    for row in rows:
        label = row.phone_masked or row.username or str(row.linked_telegram_id)
        lines.append(f"• #{row.id} {label} {'✅' if row.is_active else '⏸'}")
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"#{row.id} · {label}",
                    callback_data=f"{ROOT_PREFIX}acc:{row.id}",
                )
            ]
        )
    buttons.append([InlineKeyboardButton(text="◀️ ROOT panel", callback_data=f"{ROOT_PREFIX}panel")])
    await callback.answer()
    await callback.message.answer(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith(f"{ROOT_PREFIX}acc:"))
async def handle_root_account_detail(callback: CallbackQuery) -> None:
    actor = await _require_root(callback)
    if actor is None or not isinstance(callback.message, Message) or callback.data is None:
        return
    account_id = int(callback.data.removeprefix(f"{ROOT_PREFIX}acc:"))
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        row = await repo.get(account_id)
        if row is None:
            await callback.answer("Account topilmadi", show_alert=True)
            return
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.account_view",
            payload={"account_id": account_id, "owner_id": row.owner_telegram_id},
        )
    label = row.phone_masked or row.username or str(row.linked_telegram_id)
    text = (
        f"📱 <b>Account #{row.id}</b>\n\n"
        f"Owner: <code>{row.owner_telegram_id}</code>\n"
        f"Linked ID: <code>{row.linked_telegram_id}</code>\n"
        f"Telefon: {row.phone_masked or '—'}\n"
        f"Username: @{row.username or '—'}\n"
        f"Ism: {row.first_name or '—'}\n"
        f"Media: {row.media_chat_username or row.media_chat_id or '—'}\n"
        f"Holat: {'✅ faol' if row.is_active else '⏸ nofaol'}\n"
        f"Premium: {'⭐' if row.is_premium else '—'}"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📤 Session export",
                    callback_data=f"{ROOT_PREFIX}export:{account_id}",
                ),
                InlineKeyboardButton(
                    text="🗑 O'chirish",
                    callback_data=f"{ROOT_PREFIX}del:{account_id}",
                ),
            ],
            [InlineKeyboardButton(text="◀️ ROOT panel", callback_data=f"{ROOT_PREFIX}panel")],
        ]
    )
    await callback.answer()
    await callback.message.answer(text, reply_markup=kb)


@router.callback_query(F.data.startswith(f"{ROOT_PREFIX}export:"))
async def handle_root_export_session(callback: CallbackQuery) -> None:
    actor = await _require_root(callback)
    if actor is None or not isinstance(callback.message, Message) or callback.data is None:
        return
    account_id = int(callback.data.removeprefix(f"{ROOT_PREFIX}export:"))
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        row = await repo.get(account_id)
        if row is None:
            await callback.answer("Account topilmadi", show_alert=True)
            return
        session_string = repo.reveal_session(row)
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.export_session",
            payload={
                "account_id": account_id,
                "owner_id": row.owner_telegram_id,
                "linked_id": row.linked_telegram_id,
            },
        )
    await callback.answer("Session yuborildi (audit yozildi)")
    await callback.message.answer(
        f"📤 <b>Session export</b> — account #{account_id}\n"
        f"<code>{session_string}</code>\n\n"
        f"⚠️ Maxfiy ma'lumot — xavfsiz saqlang.",
        reply_markup=_back_kb(),
    )


@router.callback_query(F.data.startswith(f"{ROOT_PREFIX}del:"))
async def handle_root_delete_account(callback: CallbackQuery) -> None:
    actor = await _require_root(callback)
    if actor is None or not isinstance(callback.message, Message) or callback.data is None:
        return
    account_id = int(callback.data.removeprefix(f"{ROOT_PREFIX}del:"))
    async with session_scope() as session:
        repo = UserLinkedAccountRepo(session)
        row = await repo.get(account_id)
        if row is None:
            await callback.answer("Account topilmadi", show_alert=True)
            return
        owner_id = int(row.owner_telegram_id)
        linked_id = int(row.linked_telegram_id)
        await repo.delete_account_row(row)
        await log_root_action(
            session,
            actor_id=actor,
            action="bot.delete_account",
            payload={"account_id": account_id, "owner_id": owner_id, "linked_id": linked_id},
        )
    await callback.answer("O'chirildi")
    await callback.message.answer(
        f"🗑 Account #{account_id} o'chirildi (owner={owner_id}).",
        reply_markup=_back_kb(),
    )
