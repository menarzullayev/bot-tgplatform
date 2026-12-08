"""Moderatsiya boshqaruv handlerlari — guruh sozlamalari + qo'lda jazo.

Buyruqlar (faqat ADMIN+ rolida):
    * ``/threshold <0..1>`` — joriy guruh uchun NSFW chegarasini o'rnatadi.
    * ``/whitelist <user_id>`` — foydalanuvchini moderatsiyadan ozod qiladi.
    * ``/ban <user_id> [sabab]`` — foydalanuvchini guruhdan chetlatadi va
      ban tarixiga yozadi.
    * ``/modstats`` — joriy guruh sozlamalari va whitelist/ban sanog'i.
    * ``/modsettings`` — inline panel (threshold, warn limit) FSM bilan.

Sozlamalar :class:`GroupSetting` da key/value (``threshold``, ``warn_limit``)
ko'rinishida saqlanadi — modbot ``group_settings`` mantig'i, lekin tenant-scoped
va DB-agnostik (``upsert``). Har bir guruh avtomatik :class:`ModGroup` sifatida
ro'yxatga olinadi (chat_id bo'yicha get-or-create).

Reuse: ``modbot/main.py`` admin buyruqlari (``cmd`` — threshold clamp,
``set_group``/``get_group`` defaultlar, ``wl_add``, manual ban). pyrogram global
state o'rniga bu yerda aiogram 3 DI + tenant-scoped repolar ishlatiladi.

Import paytida tarmoq/DB chaqiruvi YO'Q — barcha I/O handler ichida, ``Bot`` va
``TenantContext`` aiogram DI / ``TenantMiddleware`` orqali inject qilinadi.
"""

from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from tgplatform.presentation.bot.states.moderation import ModSettingsState
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.moderation import (
    BanRepo,
    GroupSetting,
    GroupSettingRepo,
    ModGroup,
    ModGroupRepo,
    Whitelist,
    WhitelistRepo,
)
from tgplatform.shared.tenancy import TenantContext, UserRole

__all__ = ["router"]

_log = logging.getLogger(__name__)
router = Router(name="moderation")

# Sozlama kalitlari va defaultlari (modbot DEFAULTS bilan mos).
_KEY_THRESHOLD: str = "threshold"
_KEY_WARN_LIMIT: str = "warn_limit"
_DEFAULT_THRESHOLD: float = 0.75
_DEFAULT_WARN_LIMIT: int = 3

# Inline panel callback prefiksi.
_CB_PREFIX: str = "modset:"
_CB_THRESHOLD: str = f"{_CB_PREFIX}threshold"
_CB_WARN_LIMIT: str = f"{_CB_PREFIX}warn_limit"


def _clamp01(value: float) -> float:
    """Qiymatni ``[0.0, 1.0]`` oralig'iga qisadi (modbot threshold clamp)."""
    return max(0.0, min(1.0, value))


async def _ensure_group(repo: ModGroupRepo, *, chat_id: int, title: str) -> ModGroup:
    """Joriy chat uchun :class:`ModGroup` ni qaytaradi yoki yaratadi (get-or-create)."""
    existing = await repo.get_by_chat_id(chat_id)
    if existing is not None:
        return existing
    return await repo.add(chat_id=chat_id, title=title or str(chat_id), enabled=True)


async def _set_setting(repo: GroupSettingRepo, *, group_id: int, key: str, value: str) -> None:
    """Guruh sozlamasini upsert qiladi (tenant_id + group_id + key konflikt kaliti)."""
    await repo.upsert(
        {"group_id": group_id, "key": key, "value": value},
        index_elements=["group_id", "key"],
        update_cols=["value"],
    )


async def _get_setting(repo: GroupSettingRepo, *, group_id: int, key: str, default: str) -> str:
    """Guruh sozlamasini o'qiydi; topilmasa ``default`` qaytadi."""
    row: GroupSetting | None = await repo.get_by_key(group_id, key)
    return row.value if row is not None else default


def _settings_keyboard() -> InlineKeyboardMarkup:
    """Inline sozlama paneli klaviaturasi (threshold / warn limit)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎚 Threshold", callback_data=_CB_THRESHOLD)],
            [InlineKeyboardButton(text="⚠️ Warn limit", callback_data=_CB_WARN_LIMIT)],
        ]
    )


def _require_admin(tenant: TenantContext) -> bool:
    """ADMIN+ rolini tekshiradi (OWNER/ADMIN ruxsat etiladi)."""
    return tenant.has_at_least(UserRole.ADMIN)


# ─── komandalar ───
@router.message(Command(_KEY_THRESHOLD))
async def handle_threshold(
    message: Message,
    command: CommandObject,
    tenant: TenantContext,
) -> None:
    """``/threshold <0..1>`` — joriy guruh NSFW chegarasini o'rnatadi."""
    if not _require_admin(tenant):
        await message.answer("⛔️ Bu buyruq faqat adminlar uchun.")
        return

    raw = (command.args or "").strip()
    try:
        value = _clamp01(float(raw))
    except ValueError:
        await message.answer("Foydalanish: /threshold <0..1>")
        return

    async with session_scope() as session:
        group_repo = ModGroupRepo(session, tenant_id=tenant.tenant_id)
        setting_repo = GroupSettingRepo(session, tenant_id=tenant.tenant_id)
        group = await _ensure_group(
            group_repo, chat_id=message.chat.id, title=message.chat.title or ""
        )
        await _set_setting(
            setting_repo,
            group_id=group.id,
            key=_KEY_THRESHOLD,
            value=f"{value:.3f}",
        )

    await message.answer(f"✅ threshold = {value:.3f}")


@router.message(Command("whitelist"))
async def handle_whitelist(
    message: Message,
    command: CommandObject,
    tenant: TenantContext,
) -> None:
    """``/whitelist <user_id>`` — foydalanuvchini moderatsiyadan ozod qiladi."""
    if not _require_admin(tenant):
        await message.answer("⛔️ Bu buyruq faqat adminlar uchun.")
        return

    raw = (command.args or "").strip()
    try:
        uid = int(raw)
    except ValueError:
        await message.answer("Foydalanish: /whitelist <user_id>")
        return

    async with session_scope() as session:
        repo = WhitelistRepo(session, tenant_id=tenant.tenant_id)
        existing: Whitelist | None = await repo.get_by_uid(uid)
        if existing is None:
            await repo.add(uid=uid)

    await message.answer(f"✅ whitelist + <code>{uid}</code>")


@router.message(Command("ban"))
async def handle_ban(
    message: Message,
    command: CommandObject,
    bot: Bot,
    tenant: TenantContext,
) -> None:
    """``/ban <user_id> [sabab]`` — guruhdan chetlatadi va ban tarixiga yozadi."""
    if not _require_admin(tenant):
        await message.answer("⛔️ Bu buyruq faqat adminlar uchun.")
        return

    parts = (command.args or "").split(maxsplit=1)
    if not parts:
        await message.answer("Foydalanish: /ban <user_id> [sabab]")
        return
    try:
        uid = int(parts[0])
    except ValueError:
        await message.answer("Foydalanish: /ban <user_id> [sabab]")
        return
    reason = parts[1].strip() if len(parts) > 1 else None

    # Whitelist'dagi foydalanuvchini bloklamaymiz (modbot himoyasi).
    async with session_scope() as session:
        wl_repo = WhitelistRepo(session, tenant_id=tenant.tenant_id)
        if await wl_repo.get_by_uid(uid) is not None:
            await message.answer("⚠️ Bu foydalanuvchi whitelist'da — ban qilinmadi.")
            return

    try:
        await bot.ban_chat_member(chat_id=message.chat.id, user_id=uid)
    except Exception:
        _log.warning("ban_chat_member failed for %s", uid, exc_info=True)
        await message.answer("⚠️ Telegram orqali chetlatib bo'lmadi (huquq yetarli emas?).")
        return

    try:
        async with session_scope() as session:
            ban_repo = BanRepo(session, tenant_id=tenant.tenant_id)
            await ban_repo.add(uid=uid, username=None, reason=reason)
    except Exception:
        _log.error("ban DB write failed uid=%s", uid, exc_info=True)
        await message.answer(
            f"⚠️ <code>{uid}</code> Telegram'dan chetlatildi, lekin DB yozuvi xato."
        )
        return

    suffix = f" — sabab: {reason}" if reason else ""
    await message.answer(f"🔨 <code>{uid}</code> chetlatildi{suffix}.")


@router.message(Command("modstats"))
async def handle_modstats(message: Message, tenant: TenantContext) -> None:
    """``/modstats`` — joriy guruh sozlamalari + whitelist/ban sanog'i."""
    async with session_scope() as session:
        group_repo = ModGroupRepo(session, tenant_id=tenant.tenant_id)
        setting_repo = GroupSettingRepo(session, tenant_id=tenant.tenant_id)
        wl_repo = WhitelistRepo(session, tenant_id=tenant.tenant_id)
        ban_repo = BanRepo(session, tenant_id=tenant.tenant_id)

        group = await group_repo.get_by_chat_id(message.chat.id)
        if group is None:
            threshold = f"{_DEFAULT_THRESHOLD:.3f}"
            warn_limit = str(_DEFAULT_WARN_LIMIT)
        else:
            threshold = await _get_setting(
                setting_repo,
                group_id=group.id,
                key=_KEY_THRESHOLD,
                default=f"{_DEFAULT_THRESHOLD:.3f}",
            )
            warn_limit = await _get_setting(
                setting_repo,
                group_id=group.id,
                key=_KEY_WARN_LIMIT,
                default=str(_DEFAULT_WARN_LIMIT),
            )

        whitelisted = len(await wl_repo.find())
        bans = len(await ban_repo.find())

    await message.answer(
        "📊 <b>Moderatsiya statistikasi</b>\n"
        f"• threshold = {threshold}\n"
        f"• warn limit = {warn_limit}\n"
        f"• whitelist: {whitelisted}\n"
        f"• banlar: {bans}"
    )


@router.message(Command("modsettings"))
async def handle_modsettings(message: Message, tenant: TenantContext) -> None:
    """``/modsettings`` — inline sozlama panelini ochadi (threshold / warn limit)."""
    if not _require_admin(tenant):
        await message.answer("⛔️ Bu buyruq faqat adminlar uchun.")
        return
    await message.answer(
        "⚙️ <b>Moderatsiya sozlamalari</b>\nO'zgartirish uchun tugmani tanlang:",
        reply_markup=_settings_keyboard(),
    )


# ─── inline panel (FSM) ───
@router.callback_query(F.data == _CB_THRESHOLD)
async def cb_threshold(
    callback: CallbackQuery,
    state: FSMContext,
    tenant: TenantContext,
) -> None:
    """Threshold tugmasi — yangi qiymatni so'rab FSM holatiga o'tadi."""
    if not _require_admin(tenant):
        await callback.answer("⛔️ Faqat adminlar uchun.", show_alert=True)
        return
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await state.set_state(ModSettingsState.waiting_threshold)
    await callback.answer()
    await callback.message.answer("Yangi threshold qiymatini yuboring (0..1):")


@router.callback_query(F.data == _CB_WARN_LIMIT)
async def cb_warn_limit(
    callback: CallbackQuery,
    state: FSMContext,
    tenant: TenantContext,
) -> None:
    """Warn limit tugmasi — yangi qiymatni so'rab FSM holatiga o'tadi."""
    if not _require_admin(tenant):
        await callback.answer("⛔️ Faqat adminlar uchun.", show_alert=True)
        return
    if not isinstance(callback.message, Message):
        await callback.answer()
        return
    await state.set_state(ModSettingsState.waiting_warn_limit)
    await callback.answer()
    await callback.message.answer("Yangi warn limit qiymatini yuboring (butun son):")


@router.message(ModSettingsState.waiting_threshold)
async def fsm_set_threshold(
    message: Message,
    state: FSMContext,
    tenant: TenantContext,
) -> None:
    """FSM — yuborilgan matnni threshold sifatida saqlaydi."""
    try:
        value = _clamp01(float((message.text or "").strip()))
    except ValueError:
        await message.answer("❌ Noto'g'ri qiymat. 0..1 oralig'ida son yuboring.")
        return

    async with session_scope() as session:
        group_repo = ModGroupRepo(session, tenant_id=tenant.tenant_id)
        setting_repo = GroupSettingRepo(session, tenant_id=tenant.tenant_id)
        group = await _ensure_group(
            group_repo, chat_id=message.chat.id, title=message.chat.title or ""
        )
        await _set_setting(
            setting_repo,
            group_id=group.id,
            key=_KEY_THRESHOLD,
            value=f"{value:.3f}",
        )

    await state.clear()
    await message.answer(f"✅ threshold = {value:.3f}")


@router.message(ModSettingsState.waiting_warn_limit)
async def fsm_set_warn_limit(
    message: Message,
    state: FSMContext,
    tenant: TenantContext,
) -> None:
    """FSM — yuborilgan matnni warn limit sifatida saqlaydi."""
    try:
        value = int((message.text or "").strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri qiymat. Butun son yuboring.")
        return
    if value < 1:
        await message.answer("❌ Warn limit kamida 1 bo'lishi kerak.")
        return

    async with session_scope() as session:
        group_repo = ModGroupRepo(session, tenant_id=tenant.tenant_id)
        setting_repo = GroupSettingRepo(session, tenant_id=tenant.tenant_id)
        group = await _ensure_group(
            group_repo, chat_id=message.chat.id, title=message.chat.title or ""
        )
        await _set_setting(
            setting_repo,
            group_id=group.id,
            key=_KEY_WARN_LIMIT,
            value=str(value),
        )

    await state.clear()
    await message.answer(f"✅ warn limit = {value}")
