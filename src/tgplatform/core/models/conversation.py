"""Conversation modul — chat suhbat + handoff (eskalatsiya).

Jadvallar:
- Conversation: bir peer bilan ochiq/pauza/yopiq suhbat seansi (kanal turi, oxirgi
  xabar vaqti, qisqa xulosa).
- Message: suhbatdagi har bir xabar (user/assistant/operator), turi va token soni.
- Escalation: handoff jurnali — sabab/kategoriya, hal qilingan-yo'qligi va kim hal qilgani.

Reuse: /home/nsn/Telegram/aibot/store.py (history, escalations) — RAM/SQLite holatdan
ko'p-tenantli, DB-agnostik ORM modeliga ko'chirildi.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.repository import BaseRepository, TenantLeakError
from tgplatform.shared.db.types import (
    BigIntPK,
    JSONType,
    TelegramId,
    TimestampMixin,
    str_enum,
)
from tgplatform.shared.tenancy.mixins import TenantScopedMixin


class ConversationStatus(StrEnum):
    OPEN = "open"
    PAUSED = "paused"
    CLOSED = "closed"


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    OPERATOR = "operator"


class Conversation(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "conversation"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    chat_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    peer_user_id: Mapped[int] = mapped_column(TelegramId, nullable=False)
    channel_kind: Mapped[str] = mapped_column(sa.String(16), nullable=False)
    last_message_at: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), nullable=True
    )
    status: Mapped[ConversationStatus] = mapped_column(
        str_enum(ConversationStatus),
        default=ConversationStatus.OPEN,
        nullable=False,
    )
    summary: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "chat_id", "peer_user_id"),
        sa.Index("ix_conversation_tenant_status", "tenant_id", "status"),
    )


class Message(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "message"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        sa.ForeignKey("conversation.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    role: Mapped[MessageRole] = mapped_column(str_enum(MessageRole), nullable=False)
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)
    msg_type: Mapped[str] = mapped_column(sa.String(16), default="text", nullable=False)
    tokens: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)


class Escalation(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "escalation"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(
        sa.ForeignKey("conversation.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    category: Mapped[str] = mapped_column(sa.String(64), nullable=False)
    resolved: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    resolved_by: Mapped[int | None] = mapped_column(TelegramId, nullable=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)


class ConversationRepo(BaseRepository[Conversation]):
    model = Conversation

    async def get_by_peer(self, chat_id: int, peer_user_id: int) -> Conversation | None:
        rows = await self.find(
            Conversation.chat_id == chat_id,
            Conversation.peer_user_id == peer_user_id,
            limit=1,
        )
        return rows[0] if rows else None

    async def open_for(self) -> list[Conversation]:
        return list(await self.find(Conversation.status == ConversationStatus.OPEN))


class MessageRepo(BaseRepository[Message]):
    model = Message

    async def recent(self, conversation_id: int, limit: int) -> list[Message]:
        """Suhbatning oxirgi `limit` xabari, vaqt bo'yicha o'sish tartibida."""
        stmt = self._scope(
            sa.select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return list(reversed(rows))


class EscalationRepo(BaseRepository[Escalation]):
    model = Escalation

    async def open_escalations(self) -> list[Escalation]:
        return list(await self.find(Escalation.resolved.is_(False)))

    async def resolve(self, escalation: Escalation, resolved_by: int) -> None:
        if self.tenant_scoped and getattr(escalation, "tenant_id", None) != self.tenant_id:
            raise TenantLeakError("boshqa tenant eskalatsiyasini hal qilib bo'lmaydi")
        escalation.resolved = True
        escalation.resolved_by = resolved_by
        await self.session.flush()
