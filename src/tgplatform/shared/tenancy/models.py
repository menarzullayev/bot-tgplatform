"""Foundation jadvallar: tenants, tenant_users, tenant_bots, audit_log."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.types import BigIntPK, JSONType, TelegramId, TimestampMixin, str_enum
from tgplatform.shared.tenancy.context import UserRole
from tgplatform.shared.tenancy.mixins import TenantScopedMixin


class TenantStatus(StrEnum):
    TRIAL = "trial"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class BotKind(StrEnum):
    BOT = "bot"
    BUSINESS = "business"
    USERBOT = "userbot"


class Tenant(TimestampMixin, Base):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    slug: Mapped[str] = mapped_column(sa.String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    plan: Mapped[str] = mapped_column(sa.String(32), default="free", nullable=False)
    status: Mapped[TenantStatus] = mapped_column(
        str_enum(TenantStatus), default=TenantStatus.TRIAL, nullable=False
    )
    settings: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    # Marketplace: ref'siz /start uchun ko'rinadigan tenant'lar (egasi yoqadi).
    discoverable: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    public_description: Mapped[str | None] = mapped_column(sa.String(256))


class TenantUser(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "tenant_users"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "telegram_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(sa.String(64))
    role: Mapped[UserRole] = mapped_column(
        str_enum(UserRole), default=UserRole.OPERATOR, nullable=False
    )


class TenantBot(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "tenant_bots"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    kind: Mapped[BotKind] = mapped_column(str_enum(BotKind), nullable=False)
    # Sirlar shifrlangan saqlanadi (crypto.encrypt_secret) — repo qatlami boshqaradi.
    bot_token_enc: Mapped[str | None] = mapped_column(sa.Text)
    business_connection_id: Mapped[str | None] = mapped_column(sa.String(64), index=True)
    session_string_enc: Mapped[str | None] = mapped_column(sa.Text)
    bot_user_id: Mapped[int | None] = mapped_column(TelegramId, index=True)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)


class AuditLog(TenantScopedMixin, Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(TelegramId)
    action: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True
    )
