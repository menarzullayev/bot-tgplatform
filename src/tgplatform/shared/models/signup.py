"""Workspace signup so'rovlari — approval-gated B2B onboarding.

Prospekt (roli yo'q foydalanuvchi) "Workspace ochaman" deganda shu yerda so'rov
yoziladi (status=pending). Platforma egasi/admin tasdiqlaganda yangi Tenant ochiladi
va `created_tenant_id` to'ldiriladi. So'rov platforma boti tegishli tenant'ga
scoping qilinadi (front-door bot qaysi tenant'niki bo'lsa).
"""

from __future__ import annotations

from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.shared.db.base import Base
from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.db.types import BigIntPK, TelegramId, TimestampMixin, str_enum
from tgplatform.shared.tenancy.mixins import TenantScopedMixin


class SignupStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class SignupRequest(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "signup_requests"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    applicant_telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    applicant_username: Mapped[str | None] = mapped_column(sa.String(64))
    applicant_name: Mapped[str | None] = mapped_column(sa.String(128))
    business_name: Mapped[str] = mapped_column(sa.String(128), nullable=False)
    industry: Mapped[str | None] = mapped_column(sa.String(32))
    status: Mapped[SignupStatus] = mapped_column(
        str_enum(SignupStatus), default=SignupStatus.PENDING, nullable=False
    )
    created_tenant_id: Mapped[int | None] = mapped_column(sa.BigInteger)


class SignupRequestRepo(BaseRepository[SignupRequest]):
    model = SignupRequest

    async def latest_for(self, applicant_telegram_id: int) -> SignupRequest | None:
        """Foydalanuvchining eng so'nggi so'rovi (status ko'rsatish uchun)."""
        stmt = (
            self._scope(sa.select(SignupRequest))
            .where(SignupRequest.applicant_telegram_id == applicant_telegram_id)
            .order_by(SignupRequest.id.desc())
            .limit(1)
        )
        found: SignupRequest | None = (await self.session.execute(stmt)).scalar_one_or_none()
        return found

    async def count_pending(self) -> int:
        stmt = self._scope(sa.select(sa.func.count()).select_from(SignupRequest)).where(
            SignupRequest.status == SignupStatus.PENDING
        )
        return int((await self.session.execute(stmt)).scalar_one() or 0)
