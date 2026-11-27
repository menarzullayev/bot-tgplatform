"""Platform statistikasi — ROOT panel."""

from __future__ import annotations

from dataclasses import dataclass

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.linked_accounts.models import UserLinkedAccount
from tgplatform.core.tenancy.models import Tenant, TenantUser


@dataclass(frozen=True, slots=True)
class PlatformStats:
    tenants: int
    tenant_users: int
    linked_accounts: int
    linked_owners: int
    active_accounts: int


async def fetch_platform_stats(session: AsyncSession) -> PlatformStats:
    tenants = int(
        (await session.execute(sa.select(sa.func.count()).select_from(Tenant))).scalar_one()
        or 0
    )
    tenant_users = int(
        (await session.execute(sa.select(sa.func.count()).select_from(TenantUser))).scalar_one()
        or 0
    )
    linked_accounts = int(
        (
            await session.execute(
                sa.select(sa.func.count()).select_from(UserLinkedAccount)
            )
        ).scalar_one()
        or 0
    )
    linked_owners = int(
        (
            await session.execute(
                sa.select(sa.func.count(sa.distinct(UserLinkedAccount.owner_telegram_id)))
            )
        ).scalar_one()
        or 0
    )
    active_accounts = int(
        (
            await session.execute(
                sa.select(sa.func.count())
                .select_from(UserLinkedAccount)
                .where(UserLinkedAccount.is_active.is_(True))
            )
        ).scalar_one()
        or 0
    )
    return PlatformStats(
        tenants=tenants,
        tenant_users=tenant_users,
        linked_accounts=linked_accounts,
        linked_owners=linked_owners,
        active_accounts=active_accounts,
    )
