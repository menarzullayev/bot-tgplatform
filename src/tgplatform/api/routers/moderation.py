"""Moderation router — moderatsiya guruhlari + ban/whitelist ko'rinishi (tenant-scoped).

modbot mantig'i (groups/bans/whitelist) ustida; haqiqiy ban/kick userbot/bot
worker'ida bajariladi — bu router DB holatini boshqaradi. Yozish OPERATOR talab qiladi.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from tgplatform.api.deps import SessionDep, TenantDep, require_role
from tgplatform.core.models.moderation import (
    Ban,
    BanRepo,
    ModGroup,
    ModGroupRepo,
    Whitelist,
    WhitelistRepo,
)
from tgplatform.core.tenancy import TenantContext, UserRole

router = APIRouter(prefix="/moderation", tags=["moderation"])

OperatorCtx = Annotated[TenantContext, require_role(UserRole.OPERATOR)]


# ─── schemas ───
class GroupIn(BaseModel):
    chat_id: int
    title: str = Field(max_length=128)


class GroupOut(BaseModel):
    id: int
    chat_id: int
    title: str
    enabled: bool


class BanOut(BaseModel):
    id: int
    uid: int
    username: str | None
    reason: str | None


class WhitelistIn(BaseModel):
    uid: int


class WhitelistOut(BaseModel):
    id: int
    uid: int


def _to_group_out(g: ModGroup) -> GroupOut:
    return GroupOut(id=g.id, chat_id=g.chat_id, title=g.title, enabled=g.enabled)


def _to_ban_out(b: Ban) -> BanOut:
    return BanOut(id=b.id, uid=b.uid, username=b.username, reason=b.reason)


def _to_whitelist_out(w: Whitelist) -> WhitelistOut:
    return WhitelistOut(id=w.id, uid=w.uid)


# ─── groups ───
@router.get("/groups", response_model=list[GroupOut])
async def list_groups(session: SessionDep, ctx: TenantDep) -> list[GroupOut]:
    repo = ModGroupRepo(session, ctx.tenant_id)
    return [_to_group_out(g) for g in await repo.find()]


@router.post("/groups", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
async def create_group(
    payload: GroupIn, session: SessionDep, ctx: OperatorCtx
) -> GroupOut:
    repo = ModGroupRepo(session, ctx.tenant_id)
    if await repo.get_by_chat_id(payload.chat_id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Guruh allaqachon qo'shilgan"
        )
    group = await repo.add(chat_id=payload.chat_id, title=payload.title)
    return _to_group_out(group)


# ─── bans (read-only ko'rinish) ───
@router.get("/bans", response_model=list[BanOut])
async def list_bans(session: SessionDep, ctx: TenantDep) -> list[BanOut]:
    repo = BanRepo(session, ctx.tenant_id)
    return [_to_ban_out(b) for b in await repo.find()]


# ─── whitelist ───
@router.get("/whitelist", response_model=list[WhitelistOut])
async def list_whitelist(session: SessionDep, ctx: TenantDep) -> list[WhitelistOut]:
    repo = WhitelistRepo(session, ctx.tenant_id)
    return [_to_whitelist_out(w) for w in await repo.find()]


@router.post(
    "/whitelist", response_model=WhitelistOut, status_code=status.HTTP_201_CREATED
)
async def add_whitelist(
    payload: WhitelistIn, session: SessionDep, ctx: OperatorCtx
) -> WhitelistOut:
    repo = WhitelistRepo(session, ctx.tenant_id)
    if await repo.get_by_uid(payload.uid) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Allaqachon whitelist'da"
        )
    entry = await repo.add(uid=payload.uid)
    return _to_whitelist_out(entry)
