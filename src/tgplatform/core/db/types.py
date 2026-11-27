"""DB-agnostiklik portativlik helperlari.

Qoida: app/model kodida HECH QACHON dialekt-spetsifik tip/SQL yozilmaydi.
Hammasi shu yerdagi tiplar orqali — SQLite/PostgreSQL/MySQL'da bir xil ishlaydi.
"""

from __future__ import annotations

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

# BigInteger PK — SQLite faqat oddiy INTEGER PRIMARY KEY'ni autoincrement qiladi,
# shuning uchun SQLite'da Integer variantiga tushadi (PG/MySQL'da BIGINT).
BigIntPK = sa.BigInteger().with_variant(sa.Integer, "sqlite")

# Telegram ID'lar int32'dan katta — har doim BigInteger (PK emas, variant kerakmas).
TelegramId = sa.BigInteger

# JSON — PG'da indekslanadigan JSONB, MySQL JSON, SQLite TEXT+serialize.
JSONType = sa.JSON().with_variant(JSONB, "postgresql")


def str_enum(enum_cls: type, **kw: object) -> sa.Enum:
    """Native DB ENUM EMAS — VARCHAR + CHECK (uchala dialektda izchil).

    Ustun tipi sifatida ishlatiladi; enum klassi stdlib `enum.StrEnum`dan meros oladi.
    """
    return sa.Enum(enum_cls, native_enum=False, **kw)


class TimestampMixin:
    """UTC server-default created/updated. SQLite tz'ni e'tiborsiz qoldiradi,
    lekin ORM solishtirishlari to'g'ri ishlaydi — xom SQL string-math yozmang."""

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
        nullable=False,
    )
