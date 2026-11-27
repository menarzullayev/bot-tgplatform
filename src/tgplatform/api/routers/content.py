"""Content router — kanallar + postlar CRUD skeleti (tenant-scoped).

Faqat DB orqali ishlaydi (ChannelRepo/PostRepo); haqiqiy Telegram yuborish content
worker'iga qoldiriladi (bu yerda post DRAFT/SCHEDULED holatda yaratiladi). RBAC:
o'qish VIEWER, yozish OPERATOR talab qiladi.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from tgplatform.api.deps import SessionDep, TenantDep, require_role
from tgplatform.core.models.content import (
    Channel,
    ChannelKind,
    ChannelRepo,
    Post,
    PostRepo,
    PostStatus,
)
from tgplatform.core.tenancy import TenantContext, UserRole

router = APIRouter(prefix="/content", tags=["content"])

OperatorCtx = Annotated[TenantContext, require_role(UserRole.OPERATOR)]


# ─── schemas ───
class ChannelIn(BaseModel):
    chat_id: int
    title: str = Field(max_length=128)
    username: str | None = Field(default=None, max_length=64)
    kind: ChannelKind = ChannelKind.CHANNEL


class ChannelOut(BaseModel):
    id: int
    chat_id: int
    title: str
    username: str | None
    kind: ChannelKind
    is_active: bool


class PostIn(BaseModel):
    title: str | None = Field(default=None, max_length=128)
    body_text: str
    entities: list[Any] = Field(default_factory=list)
    media: list[Any] = Field(default_factory=list)
    parse_mode: str | None = Field(default=None, max_length=16)


class PostOut(BaseModel):
    id: int
    title: str | None
    body_text: str
    status: PostStatus
    author_id: int


def _to_channel_out(ch: Channel) -> ChannelOut:
    return ChannelOut(
        id=ch.id,
        chat_id=ch.chat_id,
        title=ch.title,
        username=ch.username,
        kind=ch.kind,
        is_active=ch.is_active,
    )


def _to_post_out(post: Post) -> PostOut:
    return PostOut(
        id=post.id,
        title=post.title,
        body_text=post.body_text,
        status=post.status,
        author_id=post.author_id,
    )


# ─── channels ───
@router.get("/channels", response_model=list[ChannelOut])
async def list_channels(session: SessionDep, ctx: TenantDep) -> list[ChannelOut]:
    repo = ChannelRepo(session, ctx.tenant_id)
    return [_to_channel_out(ch) for ch in await repo.find()]


@router.post(
    "/channels", response_model=ChannelOut, status_code=status.HTTP_201_CREATED
)
async def create_channel(
    payload: ChannelIn, session: SessionDep, ctx: OperatorCtx
) -> ChannelOut:
    repo = ChannelRepo(session, ctx.tenant_id)
    if await repo.get_by_chat_id(payload.chat_id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Kanal allaqachon ulangan"
        )
    channel = await repo.add(
        chat_id=payload.chat_id,
        title=payload.title,
        username=payload.username,
        kind=payload.kind,
    )
    return _to_channel_out(channel)


# ─── posts ───
@router.get("/posts", response_model=list[PostOut])
async def list_posts(
    session: SessionDep, ctx: TenantDep, status_filter: PostStatus | None = None
) -> list[PostOut]:
    repo = PostRepo(session, ctx.tenant_id)
    posts = await repo.by_status(status_filter) if status_filter else await repo.find()
    return [_to_post_out(p) for p in posts]


@router.post("/posts", response_model=PostOut, status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostIn, session: SessionDep, ctx: OperatorCtx
) -> PostOut:
    if ctx.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Token'da user_id yo'q"
        )
    repo = PostRepo(session, ctx.tenant_id)
    post = await repo.add(
        title=payload.title,
        body_text=payload.body_text,
        entities=payload.entities,
        media=payload.media,
        parse_mode=payload.parse_mode,
        status=PostStatus.DRAFT,
        author_id=ctx.user_id,
    )
    return _to_post_out(post)


@router.get("/posts/{post_id}", response_model=PostOut)
async def get_post(post_id: int, session: SessionDep, ctx: TenantDep) -> PostOut:
    repo = PostRepo(session, ctx.tenant_id)
    post = await repo.get(post_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post topilmadi")
    return _to_post_out(post)
