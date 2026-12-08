"""Invite tokenlar — owner xodimni deep-link orqali workspace'ga taklif qiladi.

Oqim: owner `/invite [role]` yuboradi → token yaratiladi (`secrets.token_urlsafe`),
`t.me/<bot>?start=inv_<token>` havola beriladi → xodim bosadi → :func:`consume_token`
TenantUser yaratadi (token rol bilan), token "ishlatilgan" deb belgilanadi.

Tokenlar tenant-scoped (har tenant'ning o'z tokenlari) va bir martalik
(`used_by` to'ldirilgach qayta ishlatib bo'lmaydi). Default amal qilish muddati 7 kun.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.db.types import BigIntPK, TelegramId, TimestampMixin, str_enum
from tgplatform.shared.models.refs import set_active_tenant
from tgplatform.shared.tenancy import AuditLog, TenantRepo, UserRole
from tgplatform.shared.tenancy.mixins import TenantScopedMixin
from tgplatform.shared.tenancy.models import TenantUser

__all__ = [
    "DEFAULT_TTL_DAYS",
    "TOKEN_PREFIX",
    "ConsumeOutcome",
    "ConsumeResult",
    "InviteToken",
    "InviteTokenRepo",
    "consume_token",
    "create_token",
]

TOKEN_PREFIX = "inv_"  # noqa: S105 - public token prefix, not a secret
DEFAULT_TTL_DAYS = 7


class InviteToken(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "invite_tokens"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "token"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    token: Mapped[str] = mapped_column(sa.String(64), nullable=False, index=True)
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole), nullable=False)
    created_by: Mapped[int] = mapped_column(TelegramId, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    used_by: Mapped[int | None] = mapped_column(TelegramId)
    used_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)


class InviteTokenRepo(BaseRepository[InviteToken]):
    model = InviteToken

    async def find_by_token(self, token: str) -> InviteToken | None:
        rows = await self.find(InviteToken.token == token, limit=1)
        return rows[0] if rows else None

    async def list_active(self) -> list[InviteToken]:
        """Hali ishlatilmagan va bekor qilinmagan tokenlar (eski → yangi)."""
        stmt = (
            self._scope(sa.select(InviteToken))
            .where(InviteToken.used_by.is_(None), InviteToken.revoked.is_(False))
            .order_by(InviteToken.id.desc())
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return list(rows)


# ─── token yaratish / ishlatish ───
class ConsumeOutcome:
    OK = "ok"
    INVALID = "invalid"
    REVOKED = "revoked"
    USED = "used"
    EXPIRED = "expired"
    ALREADY_MEMBER = "already_member"


@dataclass(frozen=True, slots=True)
class ConsumeResult:
    """Token ishlatish natijasi (UI uchun)."""

    outcome: str
    role: UserRole | None = None
    tenant_name: str | None = None


async def create_token(
    session: AsyncSession,
    *,
    tenant_id: int,
    role: UserRole,
    created_by: int,
    ttl_days: int = DEFAULT_TTL_DAYS,
) -> InviteToken:
    """Yangi taklif tokenini ochadi (URL-safe, 24 chars)."""
    raw = secrets.token_urlsafe(18)
    repo = InviteTokenRepo(session, tenant_id=tenant_id)
    return await repo.add(
        token=raw,
        role=role,
        created_by=created_by,
        expires_at=datetime.now(UTC) + timedelta(days=ttl_days),
    )


async def consume_token(
    session: AsyncSession,
    *,
    tenant_id: int,
    token: str,
    user_telegram_id: int,
    user_username: str | None,
) -> ConsumeResult:
    """Tokenni validatsiya qilib, TenantUser yaratadi va tokenni belgilab qo'yadi."""
    repo = InviteTokenRepo(session, tenant_id=tenant_id)
    invite = await repo.find_by_token(token)
    if invite is None:
        return ConsumeResult(ConsumeOutcome.INVALID)
    if invite.revoked:
        return ConsumeResult(ConsumeOutcome.REVOKED)
    if invite.used_by is not None:
        return ConsumeResult(ConsumeOutcome.USED)
    if invite.expires_at is not None and invite.expires_at < datetime.now(UTC):
        return ConsumeResult(ConsumeOutcome.EXPIRED)

    existing = (
        await session.execute(
            sa.select(TenantUser).where(
                TenantUser.tenant_id == tenant_id,
                TenantUser.telegram_id == user_telegram_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        # Allaqachon a'zo — tokenni ishlatib qo'yamiz (qayta ishlatishni to'sish uchun).
        invite.used_by = user_telegram_id
        invite.used_at = datetime.now(UTC)
        tenant = await TenantRepo(session).get(tenant_id)
        await set_active_tenant(session, telegram_id=user_telegram_id, tenant_id=tenant_id)
        return ConsumeResult(
            ConsumeOutcome.ALREADY_MEMBER,
            role=existing.role,
            tenant_name=tenant.name if tenant else None,
        )

    session.add(
        TenantUser(
            tenant_id=tenant_id,
            telegram_id=user_telegram_id,
            username=user_username,
            role=invite.role,
        )
    )
    invite.used_by = user_telegram_id
    invite.used_at = datetime.now(UTC)
    tenant = await TenantRepo(session).get(tenant_id)
    session.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_id=user_telegram_id,
            action="invite.consume",
            payload={"token_id": invite.id, "role": invite.role.value},
        )
    )
    # Yangi staff darhol shu tenant'ning kontekstida tursin (bare /start home'ga olib boradi).
    await set_active_tenant(session, telegram_id=user_telegram_id, tenant_id=tenant_id)
    return ConsumeResult(
        ConsumeOutcome.OK, role=invite.role, tenant_name=tenant.name if tenant else None
    )
