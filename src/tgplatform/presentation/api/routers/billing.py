"""Billing router — obuna, kvota va Stars balansi (core.billing.stars ustida).

Pricing mantiqi PURE service'da (check_quota/consume/add_stars); bu router uni
tenant-scoped HTTP ko'rinishida ochadi. Stars to'ldirish/yechish ADMIN talab qiladi.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, Field

from tgplatform.modules.billing.application.stars import add_stars, check_quota
from tgplatform.presentation.api.deps import SessionDep, TenantDep, require_role
from tgplatform.shared.models.billing import (
    StarLedgerRepo,
    Subscription,
    SubscriptionRepo,
    SubscriptionStatus,
)
from tgplatform.shared.tenancy import TenantContext, UserRole

router = APIRouter(prefix="/billing", tags=["billing"])

AdminCtx = Annotated[TenantContext, require_role(UserRole.ADMIN)]


class SubscriptionOut(BaseModel):
    plan: str
    status: SubscriptionStatus
    modules: list[str]


class QuotaCheckOut(BaseModel):
    metric: str
    amount: int
    allowed: bool


class StarsBalanceOut(BaseModel):
    balance: int


class StarsAdjustIn(BaseModel):
    delta: int = Field(description="Musbat = to'ldirish, manfiy = sarflash")
    reason: str = Field(max_length=64)


@router.get("/subscription", response_model=SubscriptionOut | None)
async def get_subscription(session: SessionDep, ctx: TenantDep) -> SubscriptionOut | None:
    """Tenant'ning trial/active obunasi (mavjud bo'lmasa null)."""
    repo = SubscriptionRepo(session, ctx.tenant_id)
    sub: Subscription | None = await repo.get_active()
    if sub is None:
        return None
    return SubscriptionOut(
        plan=sub.plan,
        status=sub.status,
        modules=[str(m) for m in sub.modules],
    )


@router.get("/quota/{metric}", response_model=QuotaCheckOut)
async def check_metric_quota(
    metric: str, session: SessionDep, ctx: TenantDep, amount: int = 1
) -> QuotaCheckOut:
    """Joriy davrda `metric` bo'yicha `amount` birlikka kvota yetadimi."""
    allowed = await check_quota(session, ctx.tenant_id, metric, amount)
    return QuotaCheckOut(metric=metric, amount=amount, allowed=allowed)


@router.get("/stars", response_model=StarsBalanceOut)
async def get_stars_balance(session: SessionDep, ctx: TenantDep) -> StarsBalanceOut:
    """Joriy Telegram Stars balansi (append-only ledger oxirgi yozuvi)."""
    repo = StarLedgerRepo(session, ctx.tenant_id)
    return StarsBalanceOut(balance=await repo.get_balance())


@router.post("/stars/adjust", response_model=StarsBalanceOut)
async def adjust_stars(
    payload: StarsAdjustIn, session: SessionDep, ctx: AdminCtx
) -> StarsBalanceOut:
    """Stars balansini o'zgartiradi (to'ldirish/sarflash) va yangi balansni qaytaradi."""
    new_balance = await add_stars(session, ctx.tenant_id, payload.delta, payload.reason)
    return StarsBalanceOut(balance=new_balance)
