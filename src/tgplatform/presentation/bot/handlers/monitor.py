"""Monitor moduli — rozilik-asosli kuzatuv boshqaruvi (BOT tomoni / UI).

Buyruqlar (Saved Messages uslubidagi nuqta-buyruqlar, bu yerda bot chatida):

    * ``.add <user_id|@username>`` — targetni qo'shish **niyati**; haqiqiy qo'shish
      inline "Rozilik bor — tasdiqlash" tugmasi bosilmaguncha amalga oshmaydi.
      Tasdiqlangach target ``consent_attested=True`` bilan yoziladi.
    * ``.remove <user_id|@username>`` — targetni (id/username dublikatlari bilan)
      ``INACTIVE`` qiladi.
    * ``.list`` — faol targetlar ro'yxati.
    * ``.status <user_id|@username>`` — bitta target holati (rozilik, thread,
      oxirgi story id).

Har bir mutatsiya ``AuditLog`` ga audit qoldiradi (``bot.monitor.*``).

MUHIM: bu BOT tomoni — faqat boshqaruv UI. Haqiqiy story sync userbot'da
(:mod:`tgplatform.runtime.userbot.handlers.consent`) bo'ladi. Shuning uchun bu yerda
Telegram orqali username -> id kanonlashtirish YO'Q: target xom holda
(``id:<id>`` yoki ``username:<name>``) saqlanadi. Userbot keyinchalik
kanonlashtiradi.

Reuse: project01/osint_bot/userbot_listener.py + core/story_commands.py va
loyihaning :mod:`tgplatform.runtime.userbot.handlers.consent` modulidagi sof tahlil
(``parse_target_arg`` / ``_alias_keys``) mantiqi.

Dizayn qoidalari:
- Import paytida HECH QANDAY tarmoq/DB/Telegram chaqiruvi YO'Q.
- Buyruq tahlili sof Python (regex), I/O faqat handler ichida.
- mypy --strict toza, to'liq type-hint.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.states.monitor import MonitorAdd
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.sessions import (
    MonitorStateRepo,
    MonitorStatus,
    MonitorTargetRepo,
)
from tgplatform.shared.tenancy import TenantContext
from tgplatform.shared.tenancy.models import AuditLog

__all__ = ["router"]

router = Router(name="monitor")

#: ``.<cmd> [arg]`` — case-insensitive, faqat to'rt buyruq.
_COMMAND_RE = re.compile(r"^\.(add|remove|list|status)(?:\s+(.+))?$", re.IGNORECASE)

#: Rozilik attestatsiyasini tasdiqlovchi inline tugma callback-data'si.
_CONSENT_CONFIRM = "monitor:consent:confirm"
_CONSENT_CANCEL = "monitor:consent:cancel"

#: FSM-data kalitlari (``.add`` -> tasdiqlash oralig'ida kutilayotgan target).
_FSM_KEY = "target_key"
_FSM_ID = "target_id"
_FSM_USERNAME = "target_username"
_FSM_LABEL = "target_label"


# ───────────────────────────── sof tahlil ─────────────────────────────
@dataclass(frozen=True, slots=True)
class _TargetRef:
    """Kanonik target — ``id:<id>`` kaliti afzal (split-brain bug oldini oladi)."""

    target_key: str
    target_id: int | None
    target_username: str | None


def _parse_target_arg(arg: str) -> _TargetRef:
    """``@username`` yoki raqamli ``user_id`` ni ``_TargetRef`` ga aylantiradi."""
    arg = arg.strip()
    if arg.startswith("@"):
        username = arg.lstrip("@").lower()
        if not username:
            raise ValueError("Bo'sh username.")
        return _TargetRef(
            target_key=f"username:{username}",
            target_id=None,
            target_username=username,
        )
    if arg.isdigit():
        target_id = int(arg)
        return _TargetRef(
            target_key=f"id:{target_id}",
            target_id=target_id,
            target_username=None,
        )
    raise ValueError("Target `@username` yoki raqamli `user_id` bo'lishi kerak.")


def _label(target_id: int | None, target_username: str | None) -> str:
    return f"@{target_username}" if target_username else str(target_id)


def _alias_keys(target: _TargetRef) -> list[str]:
    """``target_key`` + ``id:``/``username:`` dublikat kalitlari (tartib saqlangan)."""
    keys = [target.target_key]
    if target.target_id is not None:
        keys.append(f"id:{target.target_id}")
    if target.target_username:
        keys.append(f"username:{target.target_username.lower()}")
    return list(dict.fromkeys(keys))


def _consent_keyboard() -> InlineKeyboardMarkup:
    """``.add`` uchun rozilik-attestatsiya tugmalari."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Rozilik bor — tasdiqlash",
                    callback_data=_CONSENT_CONFIRM,
                )
            ],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=_CONSENT_CANCEL)],
        ]
    )


async def _audit(
    session: AsyncSession,
    tenant: TenantContext,
    action: str,
    payload: dict[str, object],
) -> None:
    """Tenant-scoped ``AuditLog`` yozuvi qoldiradi."""
    session.add(
        AuditLog(
            tenant_id=tenant.tenant_id,
            actor_id=tenant.user_id,
            action=action,
            payload=payload,
        )
    )


# ───────────────────────────── .add (niyat) ─────────────────────────────
@router.message(F.text.regexp(r"(?i)^\.add(?:\s|$)"))
async def handle_add(message: Message, tenant: TenantContext, state: FSMContext) -> None:
    """``.add <target>`` — niyatni qabul qiladi va rozilik tasdiqini so'raydi.

    Target shu bosqichda DB'ga **yozilmaydi**; faqat FSM-data'da saqlanadi va
    inline tasdiqlash tugmasi ko'rsatiladi.
    """
    match = _COMMAND_RE.match((message.text or "").strip())
    if match is None or match.group(1).lower() != "add":
        return  # regexp filtri kafolatlaydi, lekin himoya uchun
    raw_arg = (match.group(2) or "").strip()
    if not raw_arg:
        await message.answer("Foydalanish: `.add <user_id|@username>`")
        return

    try:
        target = _parse_target_arg(raw_arg)
    except ValueError as exc:
        await message.answer(f"❌ {exc}")
        return

    label = _label(target.target_id, target.target_username)
    await state.set_state(MonitorAdd.confirming)
    await state.update_data(
        {
            _FSM_KEY: target.target_key,
            _FSM_ID: target.target_id,
            _FSM_USERNAME: target.target_username,
            _FSM_LABEL: label,
        }
    )
    await message.answer(
        f"⚠️ {label} ni kuzatuvga qo'shmoqchisiz.\n\n"
        "Kuzatuv faqat aniq ROZILIK bilan qonuniy. Targetning roziligi borligini "
        "tasdiqlang — aks holda bekor qiling.",
        reply_markup=_consent_keyboard(),
    )


@router.callback_query(MonitorAdd.confirming, F.data == _CONSENT_CONFIRM)
async def handle_consent_confirm(
    callback: CallbackQuery, tenant: TenantContext, state: FSMContext
) -> None:
    """Rozilik tasdiqlandi — targetni ``consent_attested=True`` bilan qo'shadi."""
    data = await state.get_data()
    await state.clear()

    target_key = data.get(_FSM_KEY)
    if not isinstance(target_key, str):
        await callback.answer("Sessiya muddati tugadi — `.add` ni qayta yuboring.", show_alert=True)
        return
    target_id = data.get(_FSM_ID)
    target_username = data.get(_FSM_USERNAME)
    label = data.get(_FSM_LABEL)
    target_id = target_id if isinstance(target_id, int) else None
    target_username = target_username if isinstance(target_username, str) else None
    label = label if isinstance(label, str) else _label(target_id, target_username)

    now = datetime.now(UTC)
    async with session_scope() as session:
        repo = MonitorTargetRepo(session, tenant_id=tenant.tenant_id)
        existing = await repo.get_by_key(target_key)
        if existing is None:
            await repo.add_target(
                target_key=target_key,
                target_id=target_id,
                target_username=target_username,
                added_by=tenant.user_id,
                consent_attested=True,
                attested_at=now,
            )
        else:
            existing.status = MonitorStatus.ACTIVE
            existing.consent_attested = True
            existing.attested_at = now
            if target_id is not None:
                existing.target_id = target_id
            if target_username is not None:
                existing.target_username = target_username
            await session.flush()
        await _audit(
            session,
            tenant,
            "bot.monitor.add",
            {"target_key": target_key, "consent_attested": True},
        )

    await callback.answer("Qo'shildi.")
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            f"✅ {label} kuzatuv ro'yxatiga qo'shildi (rozilik tasdiqlandi)."
        )


@router.callback_query(MonitorAdd.confirming, F.data == _CONSENT_CANCEL)
async def handle_consent_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Rozilik tasdiqlanmadi — niyat bekor qilinadi (DB'ga hech narsa yozilmaydi)."""
    await state.clear()
    await callback.answer("Bekor qilindi.")
    if isinstance(callback.message, Message):
        await callback.message.edit_text("❌ Bekor qilindi — target qo'shilmadi.")


# ───────────────────────────── .remove ─────────────────────────────
@router.message(F.text.regexp(r"(?i)^\.remove(?:\s|$)"))
async def handle_remove(message: Message, tenant: TenantContext) -> None:
    """``.remove <target>`` — target va id/username dublikatlarini ``INACTIVE`` qiladi."""
    match = _COMMAND_RE.match((message.text or "").strip())
    if match is None or match.group(1).lower() != "remove":
        return
    raw_arg = (match.group(2) or "").strip()
    if not raw_arg:
        await message.answer("Foydalanish: `.remove <user_id|@username>`")
        return
    try:
        target = _parse_target_arg(raw_arg)
    except ValueError as exc:
        await message.answer(f"❌ {exc}")
        return

    removed = 0
    async with session_scope() as session:
        repo = MonitorTargetRepo(session, tenant_id=tenant.tenant_id)
        for key in _alias_keys(target):
            row = await repo.get_by_key(key)
            if row is not None and row.status == MonitorStatus.ACTIVE:
                row.status = MonitorStatus.INACTIVE
                removed += 1
        if removed:
            await session.flush()
            await _audit(
                session,
                tenant,
                "bot.monitor.remove",
                {"target_key": target.target_key, "removed": removed},
            )

    if not removed:
        await message.answer("❌ Target topilmadi yoki allaqachon o'chirilgan.")
        return
    label = _label(target.target_id, target.target_username)
    await message.answer(f"✅ {label} kuzatuvdan olib tashlandi ({removed} ta yozuv).")


# ───────────────────────────── .list ─────────────────────────────
@router.message(F.text.regexp(r"(?i)^\.list\s*$"))
async def handle_list(message: Message, tenant: TenantContext) -> None:
    """``.list`` — faol targetlar ro'yxatini chiqaradi."""
    async with session_scope() as session:
        repo = MonitorTargetRepo(session, tenant_id=tenant.tenant_id)
        targets = await repo.list_active()
    if not targets:
        await message.answer("📭 Faol targetlar yo'q.")
        return
    lines = ["📋 Faol targetlar:"]
    for item in targets:
        label = _label(item.target_id, item.target_username)
        lines.append(f"• {label} ({item.target_key})")
    await message.answer("\n".join(lines))


# ───────────────────────────── .status ─────────────────────────────
@router.message(F.text.regexp(r"(?i)^\.status(?:\s|$)"))
async def handle_status(message: Message, tenant: TenantContext) -> None:
    """``.status <target>`` — bitta target holatini ko'rsatadi."""
    match = _COMMAND_RE.match((message.text or "").strip())
    if match is None or match.group(1).lower() != "status":
        return
    raw_arg = (match.group(2) or "").strip()
    if not raw_arg:
        await message.answer("Foydalanish: `.status <user_id|@username>`")
        return
    try:
        target = _parse_target_arg(raw_arg)
    except ValueError as exc:
        await message.answer(f"❌ {exc}")
        return

    async with session_scope() as session:
        target_repo = MonitorTargetRepo(session, tenant_id=tenant.tenant_id)
        row = await target_repo.get_by_key(target.target_key)
        if row is None:
            await message.answer("❌ Target topilmadi.")
            return
        state_repo = MonitorStateRepo(session, tenant_id=tenant.tenant_id)
        st = await state_repo.get_by_key(target.target_key)

    label = _label(row.target_id, row.target_username)
    thread = st.message_thread_id if st is not None else None
    last_story = st.last_story_id if st is not None else 0
    await message.answer(
        f"📊 {label}\n"
        f"Status: {row.status.value}\n"
        f"Rozilik: {'ha' if row.consent_attested else 'yo`q'}\n"
        f"Topic thread: {thread if thread is not None else '—'}\n"
        f"Last story id: {last_story}"
    )
