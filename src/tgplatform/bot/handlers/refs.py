"""Tenant referral havola buyruqlari — `/ref` yaratish, `/refs` ro'yxati.

`/ref [source] [campaign]` — owner/admin yangi mijoz-havolasini ochadi.
``ref_<token>`` deep-link beriladi (mijozlarga ulashish uchun). Attribution
maqsadida har bir source/campaign alohida hisoblanadi (multi-touch tarix).

`/refs` — joriy tenant'ning faol havolalari + hit statistikasi.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from tgplatform.bot.routing import get_user_role, resolve_lang
from tgplatform.core.db.session import session_scope
from tgplatform.core.i18n import DEFAULT_LANG, t
from tgplatform.core.models.refs import (
    DEFAULT_REF_SOURCE,
    REF_PREFIX,
    TenantRefRepo,
    VanityError,
    create_ref,
    create_vanity,
)
from tgplatform.core.tenancy import TenantContext, UserRole

__all__ = ["router"]

router = Router(name="refs")

_GRANT_ROLES: frozenset[UserRole] = frozenset({UserRole.OWNER, UserRole.ADMIN})


def _parse_source_campaign(arg: str | None) -> tuple[str, str | None]:
    """`/ref qr` yoki `/ref instagram winter_sale` — source [campaign]."""
    if not arg:
        return DEFAULT_REF_SOURCE, None
    parts = arg.strip().split(maxsplit=1)
    source = parts[0].lower()[:32] or DEFAULT_REF_SOURCE
    campaign = parts[1].strip()[:64] if len(parts) > 1 else None
    return source, campaign


async def _bot_username(message: Message) -> str:
    if message.bot is None:
        return "bot"
    me = await message.bot.get_me()
    return me.username or "bot"


@router.message(Command("ref"))
async def cmd_ref(message: Message, command: CommandObject, tenant: TenantContext) -> None:
    """Yangi mijoz referral havolasini ochadi (source/campaign teg bilan)."""
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        role = await get_user_role(session, tenant.tenant_id, uid)
        lang = (
            await resolve_lang(
                session, tenant.tenant_id, uid, message.from_user.language_code
            )
        ) or DEFAULT_LANG
    if role not in _GRANT_ROLES:
        await message.answer(t("ref.only_owner", lang))
        return

    source, campaign = _parse_source_campaign(command.args)
    async with session_scope() as session:
        ref = await create_ref(
            session,
            tenant_id=tenant.tenant_id,
            created_by=uid,
            source=source,
            campaign=campaign,
        )
        token = ref.token

    username = await _bot_username(message)
    url = f"https://t.me/{username}?start={REF_PREFIX}{token}"
    body = "\n".join(
        [
            t("ref.created", lang),
            "",
            url,
            "",
            t("ref.source_label", lang, source=source),
            t("ref.campaign_label", lang, campaign=campaign or "—"),
        ]
    )
    await message.answer(body, disable_web_page_preview=True)


@router.message(Command("vanity"))
async def cmd_vanity(message: Message, command: CommandObject, tenant: TenantContext) -> None:
    """Vanity slug claim: `/vanity aliburger` — first-come basis."""
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        role = await get_user_role(session, tenant.tenant_id, uid)
        lang = (
            await resolve_lang(
                session, tenant.tenant_id, uid, message.from_user.language_code
            )
        ) or DEFAULT_LANG
    if role not in _GRANT_ROLES:
        await message.answer(t("ref.only_owner", lang))
        return

    slug = (command.args or "").strip().split(maxsplit=1)[0] if command.args else ""
    if not slug:
        await message.answer(t("vanity.usage", lang))
        return

    async with session_scope() as session:
        result = await create_vanity(
            session, tenant_id=tenant.tenant_id, created_by=uid, slug=slug
        )
    if isinstance(result, VanityError):
        await message.answer(t(f"vanity.{result.value}", lang, slug=slug))
        return

    username = await _bot_username(message)
    url = f"https://t.me/{username}?start={REF_PREFIX}{result.token}"
    body = "\n".join(
        [
            t("vanity.created", lang, slug=slug),
            "",
            url,
            "",
            t("vanity.appeal_hint", lang),
        ]
    )
    await message.answer(body, disable_web_page_preview=True)


@router.message(Command("refs"))
async def cmd_refs(message: Message, tenant: TenantContext) -> None:
    """Faol referral havolalari + hit statistikasi."""
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        role = await get_user_role(session, tenant.tenant_id, uid)
        lang = (
            await resolve_lang(
                session, tenant.tenant_id, uid, message.from_user.language_code
            )
        ) or DEFAULT_LANG
        if role not in _GRANT_ROLES:
            await message.answer(t("ref.only_owner", lang))
            return
        refs = await TenantRefRepo(session, tenant_id=tenant.tenant_id).list_active()

    if not refs:
        await message.answer(t("ref.list_empty", lang))
        return

    username = await _bot_username(message)
    lines = [t("ref.list_title", lang, n=len(refs)), ""]
    for r in refs[:20]:
        url = f"https://t.me/{username}?start={REF_PREFIX}{r.token}"
        camp = f" / {r.campaign}" if r.campaign else ""
        lines.append(f"• <b>{r.source}{camp}</b> · 👥 {r.hits_count}\n  {url}")
    await message.answer("\n".join(lines), disable_web_page_preview=True)
