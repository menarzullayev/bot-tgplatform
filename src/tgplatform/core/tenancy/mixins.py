"""TenantScopedMixin — har bir biznes modelga tenant_id FK qo'shadi.

Kompozit indekslar `tenant_id` bilan boshlanishi kerak (so'rovlar tenant bo'yicha).
"""

from __future__ import annotations

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


class TenantScopedMixin:
    tenant_id: Mapped[int] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
