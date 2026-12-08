"""WebApp auth — initData → JWT."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from tgplatform.presentation.api.auth.initdata import (
    InitDataError,
    issue_jwt,
    issue_platform_jwt,
    validate_init_data,
)
from tgplatform.presentation.api.deps import SessionDep
from tgplatform.shared.config import get_settings
from tgplatform.shared.tenancy import TenantBotRepo, TenantRepo, UserRole
from tgplatform.shared.tenancy.models import BotKind, TenantBot

router = APIRouter(prefix="/auth", tags=["auth"])


class InitDataLoginIn(BaseModel):
    init_data: str = Field(min_length=1)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth token-type label, not a secret
    tenant_id: int
    user_id: int
    role: str


class DevLoginIn(BaseModel):
    user_id: int
    role: str = UserRole.OWNER.value


class PlatformTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth token-type label, not a secret
    user_id: int


async def _master_bot_token() -> str:
    token = get_settings().master_bot_token.strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MASTER_BOT_TOKEN sozlanmagan",
        )
    return token


@router.post("/platform/webapp", response_model=PlatformTokenOut)
async def login_platform_webapp(body: InitDataLoginIn) -> PlatformTokenOut:
    """Mini App initData → platform JWT (linked accounts, tenant'siz)."""
    bot_token = await _master_bot_token()
    try:
        parsed = validate_init_data(body.init_data, bot_token)
    except InitDataError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user_raw = parsed.get("user")
    if not isinstance(user_raw, dict) or "id" not in user_raw:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user yo'q")

    user_id = int(user_raw["id"])
    token = issue_platform_jwt(user_id)
    return PlatformTokenOut(access_token=token, user_id=user_id)


@router.post("/platform/dev", response_model=PlatformTokenOut)
async def login_platform_dev(body: DevLoginIn) -> PlatformTokenOut:
    if get_settings().env != "dev":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faqat dev muhit")
    token = issue_platform_jwt(body.user_id)
    return PlatformTokenOut(access_token=token, user_id=body.user_id)


async def _bot_token_for_tenant(session: Any, tenant_id: int) -> str:
    repo = TenantBotRepo(session, tenant_id=tenant_id)
    bots = await repo.find(TenantBot.kind == BotKind.BOT)
    active = [b for b in bots if b.is_active and b.bot_token_enc]
    if not active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bot token topilmadi")
    token = TenantBotRepo.reveal_token(active[0])
    if not token:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bot token ochilmadi")
    return token


@router.post("/webapp/{slug}", response_model=TokenOut)
async def login_webapp(slug: str, body: InitDataLoginIn, session: SessionDep) -> TokenOut:
    """Mini App initData → JWT (tenant slug bo'yicha)."""
    tenant = await TenantRepo(session).get_by_slug(slug)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant topilmadi")
    bot_token = await _bot_token_for_tenant(session, tenant.id)
    try:
        parsed = validate_init_data(body.init_data, bot_token)
    except InitDataError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user_raw = parsed.get("user")
    if not isinstance(user_raw, dict) or "id" not in user_raw:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user yo'q")

    user_id = int(user_raw["id"])
    from tgplatform.presentation.bot.routing import get_user_role

    role = await get_user_role(session, tenant.id, user_id)
    role_str = role.value if role is not None else UserRole.OPERATOR.value

    token = issue_jwt(tenant.id, user_id, role_str)
    return TokenOut(
        access_token=token,
        tenant_id=tenant.id,
        user_id=user_id,
        role=role_str,
    )


@router.post("/dev/{slug}", response_model=TokenOut)
async def login_dev_slug(slug: str, body: DevLoginIn, session: SessionDep) -> TokenOut:
    """Dev-only: slug bo'yicha tenant + JWT."""
    if get_settings().env != "dev":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faqat dev muhit")
    tenant = await TenantRepo(session).get_by_slug(slug)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant topilmadi")
    try:
        role = UserRole(body.role)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Yaroqsiz rol") from exc
    token = issue_jwt(tenant.id, body.user_id, role.value)
    return TokenOut(
        access_token=token,
        tenant_id=tenant.id,
        user_id=body.user_id,
        role=role.value,
    )


@router.post("/dev", response_model=TokenOut)
async def login_dev(body: DevLoginIn, session: SessionDep, tenant_id: int = 1) -> TokenOut:
    """Dev-only: tenant_id query bilan JWT."""
    if get_settings().env != "dev":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Faqat dev muhit")
    tenant = await TenantRepo(session).get(tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant topilmadi")
    try:
        role = UserRole(body.role)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Yaroqsiz rol") from exc
    token = issue_jwt(tenant.id, body.user_id, role.value)
    return TokenOut(
        access_token=token,
        tenant_id=tenant.id,
        user_id=body.user_id,
        role=role.value,
    )
