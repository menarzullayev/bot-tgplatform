"""ROOT platform API — barcha tenantlar, platform stat."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.api.deps import PlatformUserDep, SessionDep
from tgplatform.core.linked_accounts.audit import log_root_action
from tgplatform.core.linked_accounts.root import is_root_admin
from tgplatform.core.linked_accounts.stats import PlatformStats, fetch_platform_stats
from tgplatform.core.tenancy.models import Tenant
from tgplatform.core.tenancy.repo import TenantRepo

router = APIRouter(prefix="/platform/admin", tags=["root-admin"])


class PlatformStatsOut(BaseModel):
    tenants: int
    tenant_users: int
    linked_accounts: int
    linked_owners: int
    active_accounts: int


class TenantBriefOut(BaseModel):
    id: int
    slug: str
    name: str
    status: str
    plan: str


def _require_root(user_id: int) -> None:
    if not is_root_admin(user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faqat ROOT admin")


@router.get("/stats", response_model=PlatformStatsOut)
async def root_platform_stats(user: PlatformUserDep, session: SessionDep) -> PlatformStatsOut:
    _require_root(user.telegram_id)
    stats: PlatformStats = await fetch_platform_stats(session)
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="platform.stats",
        payload={"tenants": stats.tenants, "linked_accounts": stats.linked_accounts},
    )
    return PlatformStatsOut(
        tenants=stats.tenants,
        tenant_users=stats.tenant_users,
        linked_accounts=stats.linked_accounts,
        linked_owners=stats.linked_owners,
        active_accounts=stats.active_accounts,
    )


@router.get("/tenants", response_model=list[TenantBriefOut])
async def root_list_tenants(user: PlatformUserDep, session: SessionDep) -> list[TenantBriefOut]:
    _require_root(user.telegram_id)
    import sqlalchemy as sa

    stmt = sa.select(Tenant).order_by(Tenant.id)
    rows = list((await session.execute(stmt)).scalars().all())
    await log_root_action(
        session,
        actor_id=user.telegram_id,
        action="platform.tenants.list",
        payload={"count": len(rows)},
    )
    return [
        TenantBriefOut(
            id=int(t.id),
            slug=t.slug,
            name=t.name,
            status=t.status.value if hasattr(t.status, "value") else str(t.status),
            plan=t.plan,
        )
        for t in rows
    ]
