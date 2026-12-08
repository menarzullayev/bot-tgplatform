"""sessions moduli: userbot rozilik-asosli kuzatuv jadvallari.

Userbot session string'lari tenancy.TenantBot(kind=userbot)da SHIFRLANGAN holda
saqlanadi — bu yerda takrorlanmaydi. Bu yerdagi jadvallar faqat kuzatuv targetlari,
ularning holati va story hodisalarini saqlaydi.

Reuse: project01/osint_bot/core/story_targets_repo.py (story_targets / story_monitor_state
/ story_events sxemasi shu yerda tenant-scoped + DB-agnostik qilib qayta yozilgan).
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.db.types import BigIntPK, TelegramId, TimestampMixin, str_enum
from tgplatform.shared.tenancy.mixins import TenantScopedMixin


class MonitorStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class MonitorTarget(TimestampMixin, TenantScopedMixin, Base):
    """Kuzatiladigan target — ID/username kanonik kaliti bilan, rozilik attestatsiyasi."""

    __tablename__ = "monitor_targets"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "target_key"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    target_key: Mapped[str] = mapped_column(sa.String(96), nullable=False)
    target_id: Mapped[int | None] = mapped_column(TelegramId, nullable=True)
    target_username: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    status: Mapped[MonitorStatus] = mapped_column(
        str_enum(MonitorStatus), default=MonitorStatus.ACTIVE, nullable=False
    )
    added_by: Mapped[int | None] = mapped_column(TelegramId, nullable=True)
    consent_attested: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    attested_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)


class MonitorState(TimestampMixin, TenantScopedMixin, Base):
    """Target bo'yicha kuzatuv holati: thread va oxirgi ko'rilgan story."""

    __tablename__ = "monitor_states"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "target_key"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    target_key: Mapped[str] = mapped_column(sa.String(96), nullable=False)
    message_thread_id: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    last_story_id: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)


class StoryEvent(TimestampMixin, TenantScopedMixin, Base):
    """Aniqlangan story hodisasi — yuklangan/yuklanmagan holati bilan."""

    __tablename__ = "story_events"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "target_key", "story_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    target_key: Mapped[str] = mapped_column(sa.String(96), nullable=False)
    story_id: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    uploaded: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)


class MonitorTargetRepo(BaseRepository[MonitorTarget]):
    model = MonitorTarget

    async def add_target(
        self,
        *,
        target_key: str,
        target_id: int | None = None,
        target_username: str | None = None,
        added_by: int | None = None,
        consent_attested: bool = False,
        attested_at: datetime | None = None,
    ) -> MonitorTarget:
        return await self.add(
            target_key=target_key,
            target_id=target_id,
            target_username=target_username,
            status=MonitorStatus.ACTIVE,
            added_by=added_by,
            consent_attested=consent_attested,
            attested_at=attested_at,
        )

    async def get_by_key(self, target_key: str) -> MonitorTarget | None:
        rows = await self.find(MonitorTarget.target_key == target_key, limit=1)
        return rows[0] if rows else None

    async def list_active(self) -> list[MonitorTarget]:
        return list(await self.find(MonitorTarget.status == MonitorStatus.ACTIVE))


class MonitorStateRepo(BaseRepository[MonitorState]):
    model = MonitorState

    async def get_by_key(self, target_key: str) -> MonitorState | None:
        rows = await self.find(MonitorState.target_key == target_key, limit=1)
        return rows[0] if rows else None


class StoryEventRepo(BaseRepository[StoryEvent]):
    model = StoryEvent

    async def get_event(self, target_key: str, story_id: int) -> StoryEvent | None:
        rows = await self.find(
            StoryEvent.target_key == target_key,
            StoryEvent.story_id == story_id,
            limit=1,
        )
        return rows[0] if rows else None
