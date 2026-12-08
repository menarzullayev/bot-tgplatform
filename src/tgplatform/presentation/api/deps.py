"""FastAPI Depends: Bearer JWT -> TenantContext + async DB session.

Import paytida hech qanday DB/tarmoq chaqiruvi yo'q — `get_sessionmaker()` faqat
so'rov kelganda (dependency ishga tushganda) chaqiriladi.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.api.auth.initdata import verify_jwt
from tgplatform.shared.db.session import get_sessionmaker
from tgplatform.shared.tenancy import TenantContext, UserRole

_bearer = HTTPBearer(auto_error=True)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    """Har so'rovga tranzaksion AsyncSession beradi (success'da commit, xatoda rollback)."""
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def _parse_role(raw: object) -> UserRole | None:
    if not isinstance(raw, str):
        return None
    try:
        return UserRole(raw)
    except ValueError:
        return None


async def get_tenant_context(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
) -> TenantContext:
    """Authorization: Bearer <jwt> -> tasdiqlangan TenantContext.

    JWT yaroqsiz/eskirgan yoki `tenant_id` yo'q bo'lsa 401 qaytariladi.
    """
    try:
        payload = verify_jwt(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yaroqsiz yoki muddati o'tgan token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    tenant_id = payload.get("tenant_id")
    if not isinstance(tenant_id, int):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token'da tenant_id yo'q",
        )

    user_id_raw = payload.get("user_id")
    user_id = user_id_raw if isinstance(user_id_raw, int) else None

    return TenantContext(
        tenant_id=tenant_id,
        user_id=user_id,
        role=_parse_role(payload.get("role")),
    )


def require_role(minimum: UserRole) -> object:
    """Berilgan minimal rolni talab qiluvchi dependency factory (RBAC).

    Misol: `Depends(require_role(UserRole.ADMIN))`. Rol yetarli bo'lmasa 403.
    """

    async def _guard(
        ctx: Annotated[TenantContext, Depends(get_tenant_context)],
    ) -> TenantContext:
        if not ctx.has_at_least(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Kamida '{minimum}' roli talab qilinadi",
            )
        return ctx

    return Depends(_guard)


# ─── tez-tez ishlatiladigan annotatsiyalar ───
SessionDep = Annotated[AsyncSession, Depends(get_db_session)]
TenantDep = Annotated[TenantContext, Depends(get_tenant_context)]


@dataclass(frozen=True, slots=True)
class PlatformUser:
    """Platform-scope foydalanuvchi (linked accounts)."""

    telegram_id: int


async def get_platform_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
) -> PlatformUser:
    try:
        payload = verify_jwt(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yaroqsiz yoki muddati o'tgan token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if payload.get("scope") != "platform":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Platform token talab qilinadi",
        )
    user_id = payload.get("user_id")
    if not isinstance(user_id, int):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token'da user_id yo'q",
        )
    return PlatformUser(telegram_id=user_id)


PlatformUserDep = Annotated[PlatformUser, Depends(get_platform_user)]


__all__ = [
    "PlatformUser",
    "PlatformUserDep",
    "SessionDep",
    "TenantDep",
    "get_db_session",
    "get_platform_user",
    "get_tenant_context",
    "require_role",
]
