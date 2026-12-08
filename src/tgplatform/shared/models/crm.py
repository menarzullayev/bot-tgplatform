"""CRM (to'liq, ichki): kontaktlar, teglar, pipeline/stage, deals."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.db.types import BigIntPK, JSONType, TelegramId, TimestampMixin, str_enum
from tgplatform.shared.tenancy.mixins import TenantScopedMixin


class DealStatus(StrEnum):
    OPEN = "open"
    WON = "won"
    LOST = "lost"


class Contact(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "contacts"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "telegram_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(sa.String(64))
    display_name: Mapped[str | None] = mapped_column(sa.String(128))
    # Niyat (routing uchun): "owner" (workspace ochmoqchi) | "customer" (xizmat) | None.
    intent: Mapped[str | None] = mapped_column(sa.String(16))
    ai_summary: Mapped[str | None] = mapped_column(sa.Text)
    msg_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    vip: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    blocked: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)


class Tag(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "crm_tags"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "name"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String(64), nullable=False)


class ContactTag(TenantScopedMixin, Base):
    __tablename__ = "crm_contact_tags"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "contact_id", "tag_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    contact_id: Mapped[int] = mapped_column(
        sa.ForeignKey("contacts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    tag_id: Mapped[int] = mapped_column(
        sa.ForeignKey("crm_tags.id", ondelete="CASCADE"), index=True, nullable=False
    )


class Pipeline(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "crm_pipelines"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    name: Mapped[str] = mapped_column(sa.String(64), nullable=False)


class Stage(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "crm_stages"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    pipeline_id: Mapped[int] = mapped_column(
        sa.ForeignKey("crm_pipelines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    position: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)


class Deal(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "crm_deals"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    contact_id: Mapped[int] = mapped_column(
        sa.ForeignKey("contacts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pipeline_id: Mapped[int] = mapped_column(
        sa.ForeignKey("crm_pipelines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    stage_id: Mapped[int] = mapped_column(
        sa.ForeignKey("crm_stages.id", ondelete="SET NULL"), index=True, nullable=True
    )
    title: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    amount_minor: Mapped[int | None] = mapped_column(sa.BigInteger)
    status: Mapped[DealStatus] = mapped_column(
        str_enum(DealStatus), default=DealStatus.OPEN, nullable=False
    )


class ContactRepo(BaseRepository[Contact]):
    model = Contact

    async def get_by_telegram_id(self, telegram_id: int) -> Contact | None:
        rows = await self.find(Contact.telegram_id == telegram_id, limit=1)
        return rows[0] if rows else None

    async def get_intent(self, telegram_id: int) -> str | None:
        contact = await self.get_by_telegram_id(telegram_id)
        return contact.intent if contact else None

    async def set_intent(self, telegram_id: int, intent: str) -> None:
        """Niyatni saqlaydi (ProfileCapture meta'ni qayta yozsa ham buzilmaydi — alohida ustun)."""
        contact = await self.get_by_telegram_id(telegram_id)
        if contact is not None:
            contact.intent = intent
        else:
            await self.add(telegram_id=telegram_id, intent=intent)

    async def count_all(self) -> int:
        stmt = self._scope(sa.select(sa.func.count()).select_from(Contact))
        return int((await self.session.execute(stmt)).scalar_one() or 0)


class TagRepo(BaseRepository[Tag]):
    model = Tag


class ContactTagRepo(BaseRepository[ContactTag]):
    model = ContactTag


class PipelineRepo(BaseRepository[Pipeline]):
    model = Pipeline


class StageRepo(BaseRepository[Stage]):
    model = Stage


class DealRepo(BaseRepository[Deal]):
    model = Deal
