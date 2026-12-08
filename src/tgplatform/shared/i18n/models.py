"""i18n modellar: Translation (global + tenant override) + UserLocale (per-user til).

Translation: `tenant_id=0` — global default (seed); `tenant_id>0` — tenant override.
Matn DB'da → dinamik (redeploy'siz yangi til/tahrir). Kalit kodda (dot.case).
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.types import BigIntPK, TelegramId, TimestampMixin
from tgplatform.shared.tenancy.mixins import TenantScopedMixin

GLOBAL_TENANT_ID = 0  # global default tarjimalar uchun (real tenant id >= 1)


class Translation(TimestampMixin, Base):
    __tablename__ = "translations"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "key", "lang"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    # 0 = global (seed); >0 = tenant override. NULL ishlatilmaydi (upsert unique uchun).
    tenant_id: Mapped[int] = mapped_column(sa.BigInteger, default=GLOBAL_TENANT_ID, nullable=False)
    key: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    lang: Mapped[str] = mapped_column(sa.String(8), nullable=False)
    text: Mapped[str] = mapped_column(sa.Text, nullable=False)


class UserLocale(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "user_locales"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "telegram_id"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    lang: Mapped[str] = mapped_column(sa.String(8), nullable=False)
