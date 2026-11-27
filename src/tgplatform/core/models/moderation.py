"""Moderation modeli — guruh moderatsiyasi (modbot mantig'i, multi-tenant).

modbot DB schemasidan ko'chirilgan: groups/group_settings/bans/warns/whitelist/
scam_messages. Bu yerda hammasi tenant-scoped va DB-agnostik (SQLite/PG/MySQL).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.core.db.base import Base
from tgplatform.core.db.repository import BaseRepository
from tgplatform.core.db.types import BigIntPK, TelegramId, TimestampMixin
from tgplatform.core.tenancy.mixins import TenantScopedMixin


class ModGroup(TimestampMixin, TenantScopedMixin, Base):
    """Moderatsiya yoqilgan guruh (modbot `groups`)."""

    __tablename__ = "mod_group"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "chat_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    title: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    enabled: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)


class GroupSetting(TimestampMixin, TenantScopedMixin, Base):
    """Guruhga oid sozlama key/value (modbot `group_settings`)."""

    __tablename__ = "mod_group_setting"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "group_id", "key"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    group_id: Mapped[int] = mapped_column(
        sa.ForeignKey("mod_group.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    key: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    value: Mapped[str] = mapped_column(sa.String(255), nullable=False)


class Ban(TimestampMixin, TenantScopedMixin, Base):
    """Ban tarixi yozuvi (modbot `bans`)."""

    __tablename__ = "mod_ban"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    uid: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    reason: Mapped[str | None] = mapped_column(sa.String(255), nullable=True)


class Warn(TimestampMixin, TenantScopedMixin, Base):
    """Foydalanuvchi ogohlantirishlari sanog'i (modbot `warns`)."""

    __tablename__ = "mod_warn"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "chat_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    user_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)


class Whitelist(TimestampMixin, TenantScopedMixin, Base):
    """Moderatsiyadan ozod foydalanuvchilar (modbot `whitelist`)."""

    __tablename__ = "mod_whitelist"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "uid"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    uid: Mapped[int] = mapped_column(TelegramId, nullable=False)


class ScamFingerprint(TimestampMixin, TenantScopedMixin, Base):
    """Scam matn fingerprint yozuvi — takror spam aniqlash (modbot `scam_messages`)."""

    __tablename__ = "mod_scam_fingerprint"
    __table_args__ = (
        sa.Index("ix_mod_scam_fp_lookup", "tenant_id", "chat_id", "user_id", "fp"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    user_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    fp: Mapped[str] = mapped_column(sa.String(64), nullable=False)


# ─── repolar ───
class ModGroupRepo(BaseRepository[ModGroup]):
    model = ModGroup

    async def get_by_chat_id(self, chat_id: int) -> ModGroup | None:
        rows = await self.find(ModGroup.chat_id == chat_id, limit=1)
        return rows[0] if rows else None


class GroupSettingRepo(BaseRepository[GroupSetting]):
    model = GroupSetting

    async def get_by_key(self, group_id: int, key: str) -> GroupSetting | None:
        rows = await self.find(
            GroupSetting.group_id == group_id,
            GroupSetting.key == key,
            limit=1,
        )
        return rows[0] if rows else None


class BanRepo(BaseRepository[Ban]):
    model = Ban

    async def get_by_uid(self, uid: int) -> Ban | None:
        rows = await self.find(Ban.uid == uid, limit=1)
        return rows[0] if rows else None


class WarnRepo(BaseRepository[Warn]):
    model = Warn

    async def get_by_user(self, chat_id: int, user_id: int) -> Warn | None:
        rows = await self.find(
            Warn.chat_id == chat_id,
            Warn.user_id == user_id,
            limit=1,
        )
        return rows[0] if rows else None


class WhitelistRepo(BaseRepository[Whitelist]):
    model = Whitelist

    async def get_by_uid(self, uid: int) -> Whitelist | None:
        rows = await self.find(Whitelist.uid == uid, limit=1)
        return rows[0] if rows else None


class ScamFingerprintRepo(BaseRepository[ScamFingerprint]):
    model = ScamFingerprint

    async def get_by_fp(
        self, chat_id: int, user_id: int, fp: str
    ) -> ScamFingerprint | None:
        rows = await self.find(
            ScamFingerprint.chat_id == chat_id,
            ScamFingerprint.user_id == user_id,
            ScamFingerprint.fp == fp,
            limit=1,
        )
        return rows[0] if rows else None
