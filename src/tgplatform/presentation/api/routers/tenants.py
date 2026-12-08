"""Tenants router — joriy tenant profili + bot ro'yxati (sirlarsiz).

TenantRepo platforma-darajada (scoped EMAS), shuning uchun `get()` faqat JWT'dagi
`tenant_id` bilan chaqiriladi — boshqa tenant'ni ko'rish imkoni yo'q. TenantBotRepo
scoped; token/session HECH QACHON qaytarilmaydi (faqat mavjudlik bayrog'i).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from tgplatform.presentation.api.deps import SessionDep, TenantDep
from tgplatform.shared.tenancy import TenantBotRepo, TenantRepo
from tgplatform.shared.tenancy.models import BotKind, Tenant, TenantBot, TenantStatus

router = APIRouter(prefix="/tenants", tags=["tenants"])


class TenantOut(BaseModel):
    id: int
    slug: str
    name: str
    plan: str
    status: TenantStatus
    settings: dict[str, Any]


class BotOut(BaseModel):
    id: int
    kind: BotKind
    bot_user_id: int | None
    business_connection_id: str | None
    is_active: bool
    has_token: bool
    has_session: bool


def _to_tenant_out(tenant: Tenant) -> TenantOut:
    return TenantOut(
        id=tenant.id,
        slug=tenant.slug,
        name=tenant.name,
        plan=tenant.plan,
        status=tenant.status,
        settings=tenant.settings,
    )


def _to_bot_out(bot: TenantBot) -> BotOut:
    return BotOut(
        id=bot.id,
        kind=bot.kind,
        bot_user_id=bot.bot_user_id,
        business_connection_id=bot.business_connection_id,
        is_active=bot.is_active,
        has_token=bot.bot_token_enc is not None,
        has_session=bot.session_string_enc is not None,
    )


@router.get("/me", response_model=TenantOut)
async def get_current_tenant(session: SessionDep, ctx: TenantDep) -> TenantOut:
    """JWT'dagi tenant profilini qaytaradi."""
    repo = TenantRepo(session)
    tenant = await repo.get(ctx.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant topilmadi")
    return _to_tenant_out(tenant)


@router.get("/me/bots", response_model=list[BotOut])
async def list_bots(session: SessionDep, ctx: TenantDep) -> list[BotOut]:
    """Tenant botlari ro'yxati — sirlarsiz (faqat metadata + mavjudlik bayrog'i)."""
    repo = TenantBotRepo(session, ctx.tenant_id)
    bots = await repo.find()
    return [_to_bot_out(bot) for bot in bots]
