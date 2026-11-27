"""Billing modeli — gibrid: obuna (Subscription) + usage overage (UsageCounter) + to'lov/Stars.

Konseptsiyalar `project01/osint_bot/core/pricing.py`dan ko'chirilgan (bepul limit/quota,
Stars balansi, har qo'shimcha foydalanish uchun haq), lekin bu yerda tenant-scoped,
multi-provider va DB-agnostik holatda qayta yozilgan.

Jadvallar:
    - Subscription   : tenant obunasi (plan + status + davr + yoqilgan modullar)
    - UsageCounter   : metric/davr bo'yicha sarflangan vs quota (overage hisobi)
    - Payment        : tashqi provayder to'lovlari (stars/payme/click/card)
    - StarLedger     : Telegram Stars balansining append-only o'zgarishlar jurnali
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.core.db.base import Base
from tgplatform.core.db.repository import BaseRepository
from tgplatform.core.db.types import (
    BigIntPK,
    JSONType,
    TimestampMixin,
    str_enum,
)
from tgplatform.core.tenancy.mixins import TenantScopedMixin


# ───────────────────────── enums ─────────────────────────
class SubscriptionStatus(StrEnum):
    TRIAL = "trial"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"


class PaymentProvider(StrEnum):
    STARS = "stars"
    PAYME = "payme"
    CLICK = "click"
    CARD = "card"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"


# ───────────────────────── models ─────────────────────────
class Subscription(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "subscription"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    plan: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    status: Mapped[SubscriptionStatus] = mapped_column(
        str_enum(SubscriptionStatus),
        default=SubscriptionStatus.TRIAL,
        nullable=False,
    )
    period_start: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False
    )
    period_end: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), nullable=False
    )
    #: Ushbu obunada yoqilgan modul nomlari ro'yxati.
    modules: Mapped[list[Any]] = mapped_column(
        JSONType, default=list, nullable=False
    )


class UsageCounter(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "usage_counter"
    __table_args__ = (
        sa.UniqueConstraint("tenant_id", "metric", "period"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    metric: Mapped[str] = mapped_column(sa.String(32), nullable=False)
    #: Hisob davri, masalan "2026-06" (YYYY-MM) yoki "2026-06-14" formatida.
    period: Mapped[str] = mapped_column(sa.String(10), nullable=False)
    used: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    quota: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)


class Payment(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "payment"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    provider: Mapped[PaymentProvider] = mapped_column(
        str_enum(PaymentProvider), nullable=False
    )
    #: Pul miqdori eng kichik birlikda (tiyin/cent/Stars dona) — float ishlatilmaydi.
    amount_minor: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(sa.String(8), nullable=False)
    status: Mapped[PaymentStatus] = mapped_column(
        str_enum(PaymentStatus),
        default=PaymentStatus.PENDING,
        nullable=False,
    )
    #: Provayderning tranzaksiya ID'si (charge_id/invoice_payload). Nullable.
    external_id: Mapped[str | None] = mapped_column(
        sa.String(128), nullable=True
    )


class StarLedger(TimestampMixin, TenantScopedMixin, Base):
    """Telegram Stars balansining append-only jurnali.

    Har bir yozuv `delta` (musbat = to'ldirish, manfiy = sarflash) va shu yozuvdan
    keyingi yakuniy `balance`ni saqlaydi — joriy balans oxirgi yozuvning `balance`i.
    """

    __tablename__ = "star_ledger"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    delta: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    balance: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(sa.String(64), nullable=False)


# ───────────────────────── repositories ─────────────────────────
class SubscriptionRepo(BaseRepository[Subscription]):
    model = Subscription

    async def get_active(self) -> Subscription | None:
        """Tenant'ning trial yoki active holatdagi obunasi (mavjud bo'lsa)."""
        rows = await self.find(
            Subscription.status.in_(
                (SubscriptionStatus.TRIAL, SubscriptionStatus.ACTIVE)
            ),
            limit=1,
        )
        return rows[0] if rows else None


class UsageCounterRepo(BaseRepository[UsageCounter]):
    model = UsageCounter

    async def get_for(self, metric: str, period: str) -> UsageCounter | None:
        """Berilgan metric+period bo'yicha hisoblagich (tenant doirasida)."""
        rows = await self.find(
            UsageCounter.metric == metric,
            UsageCounter.period == period,
            limit=1,
        )
        return rows[0] if rows else None


class PaymentRepo(BaseRepository[Payment]):
    model = Payment

    async def get_by_external_id(self, external_id: str) -> Payment | None:
        """Provayder tranzaksiya ID'si bo'yicha to'lovni topish (idempotentlik uchun)."""
        rows = await self.find(Payment.external_id == external_id, limit=1)
        return rows[0] if rows else None


class StarLedgerRepo(BaseRepository[StarLedger]):
    model = StarLedger

    async def get_balance(self) -> int:
        """Joriy Stars balansi — eng oxirgi jurnal yozuvining balansi (yo'q bo'lsa 0)."""
        stmt = self._scope(
            sa.select(StarLedger).order_by(StarLedger.id.desc()).limit(1)
        )
        latest = (await self.session.execute(stmt)).scalars().first()
        return latest.balance if latest is not None else 0
