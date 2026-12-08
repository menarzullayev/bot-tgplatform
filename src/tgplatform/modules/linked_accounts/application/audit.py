"""ROOT admin audit — barcha ROOT amallari audit_log ga."""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.linked_accounts.domain.root import is_root_admin
from tgplatform.modules.platform_setup.application.setup_mode import DEFAULT_PLATFORM_SLUG
from tgplatform.shared.tenancy.models import AuditLog, Tenant
from tgplatform.shared.tenancy.repo import TenantRepo


class RootForbiddenError(PermissionError):
    """ROOT emas."""


def require_root(telegram_id: int) -> None:
    if not is_root_admin(telegram_id):
        raise RootForbiddenError("Faqat ROOT admin")


async def _audit_tenant_id(session: AsyncSession) -> int:
    """Platform tenant audit yozuvlari uchun (slug=bugvector/platform yoki birinchi tenant)."""
    repo = TenantRepo(session)
    for slug in (DEFAULT_PLATFORM_SLUG, "platform"):
        tenant = await repo.get_by_slug(slug)
        if tenant is not None:
            return int(tenant.id)
    stmt = sa.select(Tenant.id).order_by(Tenant.id).limit(1)
    tid = (await session.execute(stmt)).scalar_one_or_none()
    if tid is None:
        raise RuntimeError("Audit uchun tenant yo'q — avval bootstrap qiling")
    return int(tid)


async def log_root_action(
    session: AsyncSession,
    *,
    actor_id: int,
    action: str,
    payload: dict[str, Any] | None = None,
) -> None:
    """ROOT amalini audit_log ga yozadi."""
    require_root(actor_id)
    tenant_id = await _audit_tenant_id(session)
    session.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_id=actor_id,
            action=f"root.{action}",
            payload=payload or {},
        )
    )
