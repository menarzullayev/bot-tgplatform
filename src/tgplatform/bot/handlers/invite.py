"""Invite (taklif havolasi) — owner/admin xodimni deep-link orqali qo'shadi.

`/invite [role]` — yangi token yaratadi va `t.me/<bot>?start=inv_<token>` havolani
qaytaradi. Standart rol: ``operator``. ``ttl=DEFAULT_TTL_DAYS`` (7 kun).

`/invites` — joriy faol (ishlatilmagan + bekor qilinmagan) takliflarni ro'yxat qiladi.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from tgplatform.bot.routing import get_user_role, resolve_lang
from tgplatform.core.db.session import session_scope
from tgplatform.core.i18n import DEFAULT_LANG, t
from tgplatform.core.models.invite import (
    DEFAULT_TTL_DAYS,
    TOKEN_PREFIX,
    InviteTokenRepo,
    create_token,
)
from tgplatform.core.tenancy import TenantContext, UserRole

__all__ = ["router"]

router = Router(name="invite")

_ALLOWED_ROLES: dict[str, UserRole] = {
    "owner": UserRole.OWNER,
    "admin": UserRole.ADMIN,
    "operator": UserRole.OPERATOR,
    "viewer": UserRole.VIEWER,
}
_GRANT_ROLES: frozenset[UserRole] = frozenset({UserRole.OWNER, UserRole.ADMIN})


def _parse_role(arg: str | None) -> UserRole:
    if not arg:
        return UserRole.OPERATOR
    return _ALLOWED_ROLES.get(arg.strip().lower(), UserRole.OPERATOR)


async def _bot_username(message: Message) -> str:
    """Bot username'ni olish (deep-link uchun)."""
    if message.bot is None:
        return "bot"
    me = await message.bot.get_me()
    return me.username or "bot"


@router.message(Command("invite"))
async def cmd_invite(message: Message, command: CommandObject, tenant: TenantContext) -> None:
    """Owner/admin yangi taklif havolasi yaratadi (default rol: operator)."""
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        actor_role = await get_user_role(session, tenant.tenant_id, uid)
        lang = await resolve_lang(
            session, tenant.tenant_id, uid, message.from_user.language_code
        )
    if actor_role not in _GRANT_ROLES:
        await message.answer(t("invite.only_owner", lang))
        return

    role = _parse_role(command.args)
    if role == UserRole.OWNER:
        # Egasini deep-link orqali ko'paytirishni rad etamiz.
        await message.answer(t("invite.role_owner_blocked", lang))
        return

    async with session_scope() as session:
        invite = await create_token(
            session, tenant_id=tenant.tenant_id, role=role, created_by=uid
        )
        token = invite.token

    username = await _bot_username(message)
    url = f"https://t.me/{username}?start={TOKEN_PREFIX}{token}"
    body = "\n".join(
        [
            t("invite.created", lang),
            "",
            url,
            "",
            t("invite.role_label", lang, role=role.value),
            t("invite.expires_in", lang, days=DEFAULT_TTL_DAYS),
        ]
    )
    await message.answer(body, disable_web_page_preview=True)


@router.message(Command("invites"))
async def cmd_invites(message: Message, tenant: TenantContext) -> None:
    """Faol takliflarni ro'yxat qiladi (ishlatilmagan, bekor qilinmagan)."""
    if message.from_user is None:
        return
    uid = message.from_user.id
    async with session_scope() as session:
        actor_role = await get_user_role(session, tenant.tenant_id, uid)
        lang = await resolve_lang(
            session, tenant.tenant_id, uid, message.from_user.language_code
        ) or DEFAULT_LANG
        if actor_role not in _GRANT_ROLES:
            await message.answer(t("invite.only_owner", lang))
            return
        invites = await InviteTokenRepo(session, tenant_id=tenant.tenant_id).list_active()

    if not invites:
        await message.answer(t("invite.list_empty", lang))
        return

    username = await _bot_username(message)
    lines = [t("invite.list_title", lang, n=len(invites)), ""]
    for inv in invites[:20]:  # ko'pi bilan 20 ta ko'rsatamiz
        url = f"https://t.me/{username}?start={TOKEN_PREFIX}{inv.token}"
        exp = inv.expires_at.strftime("%Y-%m-%d") if inv.expires_at else "—"
        lines.append(f"• <code>{inv.role.value}</code> · {exp}\n  {url}")
    await message.answer("\n".join(lines), disable_web_page_preview=True)
