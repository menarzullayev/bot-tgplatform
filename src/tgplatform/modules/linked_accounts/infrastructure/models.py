"""user_linked_accounts — platform foydalanuvchining ulangan Telegram akkauntlari."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.types import BigIntPK, TelegramId, TimestampMixin, str_enum


class LinkMethod(StrEnum):
    QR = "qr"
    PHONE = "phone"
    SYNC = "sync"


class UserLinkedAccount(TimestampMixin, Base):
    """Bot foydalanuvchisi ulagan userbot sessiya (tenant'siz)."""

    __tablename__ = "user_linked_accounts"
    __table_args__ = (
        sa.UniqueConstraint(
            "owner_telegram_id",
            "linked_telegram_id",
            name="uq_user_linked_accounts_owner_linked",
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    owner_telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    linked_telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    phone_masked: Mapped[str | None] = mapped_column(sa.String(32))
    username: Mapped[str | None] = mapped_column(sa.String(64))
    first_name: Mapped[str | None] = mapped_column(sa.String(128))
    label: Mapped[str | None] = mapped_column(sa.String(64))
    session_string_enc: Mapped[str] = mapped_column(sa.Text, nullable=False)
    media_chat_id: Mapped[int | None] = mapped_column(TelegramId, nullable=True)
    media_chat_username: Mapped[str | None] = mapped_column(sa.String(64))
    is_premium: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)
    link_method: Mapped[LinkMethod] = mapped_column(
        str_enum(LinkMethod), default=LinkMethod.QR, nullable=False
    )
    last_health_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
