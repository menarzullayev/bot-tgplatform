"""Birlashgan analitika — FAQAT metadata (kontentsiz, privacy-by-default).

modbot/main.py'dagi `events`/`daily`/`membership` sxemasi shu yerga ko'chirildi va
multi-tenant + DB-agnostik foundation kontraktiga moslashtirildi. Hech qachon xom
matn/kontent saqlanmaydi — faqat kim/qachon/qaysi guruh/tur/uzunlik metadatasi.

Jadvallar:
- EventLog       — har bir xabar hodisasi (chat_id, user_id, ts, mtype, mlen)
- DailyAggregate — kunlik agregat (chat_id, day, user_id, msgs) — uzoq muddatli
- Membership     — a'zolik harakatlari (kelish/ketish)
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.core.db.base import Base
from tgplatform.core.db.repository import BaseRepository
from tgplatform.core.db.types import BigIntPK, TelegramId, TimestampMixin, str_enum
from tgplatform.core.tenancy.mixins import TenantScopedMixin


class MembershipAction(StrEnum):
    """A'zolik harakati turi — `action` ustuni uchun."""

    JOIN = "join"
    LEAVE = "leave"


# ─────────────────────────── models ───────────────────────────


class EventLog(TimestampMixin, TenantScopedMixin, Base):
    """Xom hodisa oqimi — har bir xabar uchun bitta qator (faqat metadata)."""

    __tablename__ = "event_log"
    __table_args__ = (sa.Index("ix_event_log_chat_ts", "tenant_id", "chat_id", "ts"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    user_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    ts: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), index=True, nullable=False)
    #: Xabar turi — masalan "text", "photo", "video", "voice", "sticker".
    mtype: Mapped[str] = mapped_column(sa.String(16), nullable=False)
    #: Xabar uzunligi (matn belgilar soni yoki media uchun 0) — kontent EMAS.
    mlen: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)


class DailyAggregate(TimestampMixin, TenantScopedMixin, Base):
    """Kunlik agregat — xom hodisalar tozalangach ham qoladigan uzoq muddatli xulosalar."""

    __tablename__ = "daily_aggregate"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "chat_id", "day", "user_id"),
        sa.Index("ix_daily_aggregate_chat_day", "tenant_id", "chat_id", "day"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    #: ISO sana — "YYYY-MM-DD".
    day: Mapped[str] = mapped_column(sa.String(10), nullable=False)
    user_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    msgs: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)


class Membership(TimestampMixin, TenantScopedMixin, Base):
    """A'zolik o'sishi — kelish/ketish hodisalari (uzoq muddatli)."""

    __tablename__ = "membership"
    __table_args__ = (sa.Index("ix_membership_chat_ts", "tenant_id", "chat_id", "ts"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    user_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    ts: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), index=True, nullable=False)
    action: Mapped[MembershipAction] = mapped_column(
        str_enum(MembershipAction), nullable=False
    )


# ─────────────────────────── repos ───────────────────────────


class EventLogRepo(BaseRepository[EventLog]):
    model = EventLog

    async def log_event(
        self, *, chat_id: int, user_id: int, ts: datetime, mtype: str, mlen: int = 0
    ) -> EventLog:
        """Bitta xabar hodisasini yozadi (tenant_id avtomatik stamp qilinadi)."""
        return await self.add(
            chat_id=chat_id, user_id=user_id, ts=ts, mtype=mtype, mlen=mlen
        )


class DailyAggregateRepo(BaseRepository[DailyAggregate]):
    model = DailyAggregate

    async def bump(self, *, chat_id: int, day: str, user_id: int, msgs: int = 1) -> None:
        """Kunlik hisoblagichni oshiradi — DB-agnostik upsert (tenant kalitga kiradi)."""
        await self.upsert(
            {"chat_id": chat_id, "day": day, "user_id": user_id, "msgs": msgs},
            index_elements=["chat_id", "day", "user_id"],
            update_cols=["msgs"],
        )


class MembershipRepo(BaseRepository[Membership]):
    model = Membership

    async def record(
        self, *, chat_id: int, user_id: int, ts: datetime, action: MembershipAction
    ) -> Membership:
        """A'zolik harakatini (join/leave) yozadi."""
        return await self.add(chat_id=chat_id, user_id=user_id, ts=ts, action=action)
