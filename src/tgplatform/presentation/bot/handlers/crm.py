"""CRM ko'rinish — kontaktlar ro'yxati (paginatsiya) + kontakt profili.

Buyruq/oqim:
  * ``/contacts`` — ``crm.ContactRepo`` dan kontaktlar ro'yxatini sahifalab
    ko'rsatadi. Har sahifa inline tugmalar: kontakt nomlari + oldingi/keyingi
    navigatsiya (callback ``crm:page:<n>``).
  * ``crm:page:<n>`` — sahifani almashtiradi (xabarni ``edit_text`` qiladi).
  * ``crm:contact:<id>`` — bitta kontakt profilini ko'rsatadi: AI-xulosa,
    teglar, VIP/blok holati, xabarlar soni.

``BaseRepository.find`` faqat ``limit`` ni qo'llaydi (offset/order yo'q), shuning
uchun sahifalash uchun tenant filtri bilan aniq ``sa.select`` ishlatiladi —
``Contact.tenant_id == tenant.tenant_id`` qo'lda qo'shilib, cross-tenant sizish
oldi olinadi. Import paytida tarmoq/DB chaqiruvi YO'Q.
"""

from __future__ import annotations

import html
from collections.abc import Sequence

import sqlalchemy as sa
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from tgplatform.shared.db.session import session_scope
from tgplatform.shared.models.crm import (
    Contact,
    ContactRepo,
    ContactTag,
    Tag,
)
from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="crm")

#: Bir sahifadagi kontaktlar soni.
_PAGE_SIZE = 8

_PAGE_PREFIX = "crm:page:"
_CONTACT_PREFIX = "crm:contact:"


# ─────────────────────────── DB yordamchilar ───────────────────────────


async def _count_contacts(repo: ContactRepo) -> int:
    """Tenant uchun kontaktlar umumiy sonini qaytaradi (tenant-scoped)."""
    stmt = (
        sa.select(sa.func.count()).select_from(Contact).where(Contact.tenant_id == repo.tenant_id)
    )
    return int((await repo.session.execute(stmt)).scalar_one())


async def _page_contacts(repo: ContactRepo, page: int) -> Sequence[Contact]:
    """``page`` (0-indeksli) sahifadagi kontaktlarni id bo'yicha tartiblab qaytaradi."""
    stmt = (
        sa.select(Contact)
        .where(Contact.tenant_id == repo.tenant_id)
        .order_by(Contact.id)
        .offset(page * _PAGE_SIZE)
        .limit(_PAGE_SIZE)
    )
    return (await repo.session.execute(stmt)).scalars().all()


async def _contact_tags(repo: ContactRepo, contact_id: int) -> list[str]:
    """Kontaktning teg nomlarini qaytaradi (tenant-scoped join)."""
    stmt = (
        sa.select(Tag.name)
        .join(ContactTag, ContactTag.tag_id == Tag.id)
        .where(
            ContactTag.contact_id == contact_id,
            ContactTag.tenant_id == repo.tenant_id,
            Tag.tenant_id == repo.tenant_id,
        )
        .order_by(Tag.name)
    )
    return list((await repo.session.execute(stmt)).scalars().all())


# ─────────────────────────── ko'rinish/render ───────────────────────────


def _contact_label(contact: Contact) -> str:
    """Ro'yxat tugmasi uchun qisqa yorliq."""
    name = contact.display_name or (
        f"@{contact.username}" if contact.username else str(contact.telegram_id)
    )
    badges = ""
    if contact.vip:
        badges += " ⭐"
    if contact.blocked:
        badges += " ⛔"
    return f"{name}{badges}"


def _build_list_keyboard(
    contacts: Sequence[Contact], page: int, total: int
) -> InlineKeyboardMarkup:
    """Kontaktlar ro'yxati + sahifa navigatsiyasi klaviaturasi."""
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=_contact_label(contact),
                callback_data=f"{_CONTACT_PREFIX}{contact.id}",
            )
        ]
        for contact in contacts
    ]

    last_page = max(0, (total - 1) // _PAGE_SIZE)
    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"{_PAGE_PREFIX}{page - 1}"))
    if total > 0:
        nav.append(
            InlineKeyboardButton(
                text=f"{page + 1}/{last_page + 1}", callback_data=f"{_PAGE_PREFIX}{page}"
            )
        )
    if page < last_page:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"{_PAGE_PREFIX}{page + 1}"))
    if nav:
        rows.append(nav)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def _list_text(total: int) -> str:
    if total == 0:
        return "👥 Kontaktlar\n\nHali kontakt yo'q."
    return f"👥 Kontaktlar — jami {total} ta. Profilni ko'rish uchun tanlang:"


def _profile_text(contact: Contact, tags: Sequence[str]) -> str:
    name = html.escape(contact.display_name or str(contact.telegram_id))
    lines = [f"👤 <b>{name}</b>"]
    if contact.username:
        lines.append(html.escape(f"@{contact.username}"))
    lines.append(f"ID: <code>{contact.telegram_id}</code>")

    status: list[str] = []
    if contact.vip:
        status.append("⭐ VIP")
    if contact.blocked:
        status.append("⛔ Bloklangan")
    if status:
        lines.append(" · ".join(status))

    lines.append(f"💬 Xabarlar: {contact.msg_count}")
    lines.append(f"🏷 Teglar: {', '.join(html.escape(t) for t in tags) if tags else '—'}")
    lines.append("")
    lines.append("🧠 AI-xulosa:")
    lines.append(html.escape(contact.ai_summary) if contact.ai_summary else "—")
    return "\n".join(lines)


def _build_profile_keyboard(page: int) -> InlineKeyboardMarkup:
    """Profil ostidagi 'orqaga ro'yxatga' tugmasi."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Ro'yxat", callback_data=f"{_PAGE_PREFIX}{page}")]
        ]
    )


# ─────────────────────────── handlerlar ───────────────────────────


@router.message(Command("contacts"))
async def handle_contacts(message: Message, tenant: TenantContext) -> None:
    """``/contacts`` — birinchi sahifani ko'rsatadi."""
    async with session_scope() as session:
        repo = ContactRepo(session, tenant_id=tenant.tenant_id)
        total = await _count_contacts(repo)
        contacts = await _page_contacts(repo, 0)

    await message.answer(
        _list_text(total),
        reply_markup=_build_list_keyboard(contacts, 0, total),
    )


@router.callback_query(F.data.startswith(_PAGE_PREFIX))
async def handle_page(callback: CallbackQuery, tenant: TenantContext) -> None:
    """``crm:page:<n>`` — sahifani almashtiradi (yoki profildan ro'yxatga qaytadi)."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    raw = (callback.data or "").removeprefix(_PAGE_PREFIX)
    try:
        page = max(0, int(raw))
    except ValueError:
        await callback.answer("Yaroqsiz sahifa.", show_alert=True)
        return

    async with session_scope() as session:
        repo = ContactRepo(session, tenant_id=tenant.tenant_id)
        total = await _count_contacts(repo)
        contacts = await _page_contacts(repo, page)

    await callback.answer()
    await callback.message.edit_text(
        _list_text(total),
        reply_markup=_build_list_keyboard(contacts, page, total),
    )


@router.callback_query(F.data.startswith(_CONTACT_PREFIX))
async def handle_contact(callback: CallbackQuery, tenant: TenantContext) -> None:
    """``crm:contact:<id>`` — kontakt profilini ko'rsatadi."""
    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    raw = (callback.data or "").removeprefix(_CONTACT_PREFIX)
    try:
        contact_id = int(raw)
    except ValueError:
        await callback.answer("Yaroqsiz kontakt.", show_alert=True)
        return

    async with session_scope() as session:
        repo = ContactRepo(session, tenant_id=tenant.tenant_id)
        contact = await repo.get(contact_id)
        if contact is None:
            await callback.answer("Kontakt topilmadi.", show_alert=True)
            return
        tags = await _contact_tags(repo, contact.id)

    await callback.answer()
    await callback.message.edit_text(
        _profile_text(contact, tags),
        parse_mode="HTML",
        reply_markup=_build_profile_keyboard(page=0),
    )
