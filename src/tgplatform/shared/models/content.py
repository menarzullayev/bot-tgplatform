"""Content moduli: RichText post + multi-kanal tarqatish + scheduling.

Jadvallar:
- Channel     — tenant ulagan Telegram kanal/guruh (chat_id, title, username, kind).
- Post        — RichText post (body + entities + media), holati draft→published.
- PostTarget  — postni qaysi kanalga yuborish + yuborilgan message_id natijasi.
- Schedule    — postni belgilangan vaqtda (yoki takror) yuborish rejasi.

Repolar: ChannelRepo, PostRepo, PostTargetRepo, ScheduleRepo.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.db.types import (
    BigIntPK,
    JSONType,
    TelegramId,
    TimestampMixin,
    str_enum,
)
from tgplatform.shared.tenancy.mixins import TenantScopedMixin


# ─── enums ───
class ChannelKind(StrEnum):
    CHANNEL = "channel"
    GROUP = "group"


class PostStatus(StrEnum):
    DRAFT = "draft"
    REVIEW = "review"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


# ─── models ───
class Channel(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "channels"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "chat_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    title: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    username: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    kind: Mapped[ChannelKind] = mapped_column(
        str_enum(ChannelKind), default=ChannelKind.CHANNEL, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)


class Post(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    title: Mapped[str | None] = mapped_column(sa.String(128), nullable=True)
    body_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    entities: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    media: Mapped[list[Any]] = mapped_column(JSONType, default=list, nullable=False)
    parse_mode: Mapped[str | None] = mapped_column(sa.String(16), nullable=True)
    status: Mapped[PostStatus] = mapped_column(
        str_enum(PostStatus), default=PostStatus.DRAFT, nullable=False, index=True
    )
    author_id: Mapped[int] = mapped_column(TelegramId, nullable=False)


class PostTarget(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "post_targets"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "post_id", "channel_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    post_id: Mapped[int] = mapped_column(
        sa.ForeignKey("posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    channel_id: Mapped[int] = mapped_column(
        sa.ForeignKey("channels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sent_message_id: Mapped[int | None] = mapped_column(TelegramId, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)


class Schedule(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    post_id: Mapped[int] = mapped_column(
        sa.ForeignKey("posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    run_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), nullable=False, index=True)
    timezone: Mapped[str] = mapped_column(sa.String(48), nullable=False)
    recurring_rule: Mapped[str | None] = mapped_column(sa.String(64), nullable=True)
    last_run_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)


# ─── repositories ───
class ChannelRepo(BaseRepository[Channel]):
    model = Channel

    async def get_by_chat_id(self, chat_id: int) -> Channel | None:
        rows = await self.find(Channel.chat_id == chat_id, limit=1)
        return rows[0] if rows else None

    async def active(self) -> Sequence[Channel]:
        return await self.find(Channel.is_active.is_(True))


class PostRepo(BaseRepository[Post]):
    model = Post

    async def by_status(self, status: PostStatus) -> Sequence[Post]:
        return await self.find(Post.status == status)


class PostTargetRepo(BaseRepository[PostTarget]):
    model = PostTarget

    async def for_post(self, post_id: int) -> Sequence[PostTarget]:
        return await self.find(PostTarget.post_id == post_id)


class ScheduleRepo(BaseRepository[Schedule]):
    model = Schedule

    async def for_post(self, post_id: int) -> Sequence[Schedule]:
        return await self.find(Schedule.post_id == post_id)

    async def due(self, now: datetime) -> Sequence[Schedule]:
        return await self.find(Schedule.run_at <= now)
