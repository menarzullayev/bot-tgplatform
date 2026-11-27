"""Workspace switcher — foydalanuvchi a'zo bo'lgan tenant'lar orasida o'tish.

`/workspace` — joriy va boshqa workspace'lar ro'yxati + almashtirish tugmalari.
Tugma bosilgach :func:`set_active_tenant` yangilanadi va keyingi har bir update
:class:`ActiveTenantMiddleware` orqali yangi tenant'ga oqadi.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from tgplatform.bot.routing import resolve_lang, resolve_start_view
from tgplatform.bot.start_dispatch import deliver_start_view
from tgplatform.core.db.session import session_scope
from tgplatform.core.i18n import DEFAULT_LANG, t
from tgplatform.core.models.refs import Membership, list_user_memberships, set_active_tenant
from tgplatform.core.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="workspace")

_SWITCH_PREFIX = "ws:switch:"


def _build_switch_kb(
    memberships: list[Membership], current_id: int, lang: str
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for m in memberships:
        marker = "✅ " if m.tenant_id == current_id else ""
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{marker}{m.tenant_name}",
                    callback_data=f"{_SWITCH_PREFIX}{m.tenant_id}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(Command("workspace"))
async def cmd_workspace(message: Message, tenant: TenantContext) -> None:
    """Foydalanuvchi a'zo bo'lgan workspace'lar ro'yxatini ko'rsatadi."""
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        lang = (
            await resolve_lang(
                session, tenant.tenant_id, uid, message.from_user.language_code
            )
        ) or DEFAULT_LANG
        memberships = await list_user_memberships(session, uid)

    if not memberships:
        await message.answer(t("workspace.no_memberships", lang))
        return
    if len(memberships) == 1:
        await message.answer(
            t("workspace.single", lang, name=memberships[0].tenant_name)
        )
        return

    await message.answer(
        t("workspace.switch_title", lang),
        reply_markup=_build_switch_kb(memberships, tenant.tenant_id, lang),
    )


@router.callback_query(F.data.startswith(_SWITCH_PREFIX))
async def cb_switch(
    callback: CallbackQuery, state: FSMContext, tenant: TenantContext
) -> None:
    """Tanlangan workspace'ga o'tish — active_tenant yangilanadi + landing ko'rinishi."""
    if not isinstance(callback.message, Message) or callback.from_user is None:
        await callback.answer()
        return
    raw = (callback.data or "").removeprefix(_SWITCH_PREFIX)
    if not raw.isdigit():
        await callback.answer()
        return
    target_id = int(raw)
    uid = callback.from_user.id
    name = callback.from_user.first_name or ""

    async with session_scope() as session:
        # Foydalanuvchi haqiqatan ham target tenant'ning a'zosimi?
        memberships = await list_user_memberships(session, uid)
        if target_id not in {m.tenant_id for m in memberships}:
            await callback.answer(
                t("workspace.not_member", DEFAULT_LANG), show_alert=True
            )
            return
        await set_active_tenant(session, telegram_id=uid, tenant_id=target_id)
        lang = (
            await resolve_lang(session, target_id, uid, callback.from_user.language_code)
        ) or DEFAULT_LANG
        view = await resolve_start_view(session, target_id, uid, lang, name)

    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)
    await deliver_start_view(callback.message, state, view, target_id)
