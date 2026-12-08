"""Start template editor API — Rich /start welcome CRUD + preview + import/export."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from tgplatform.modules.start.application.editor import (
    apply_industry_preset,
    export_config,
    get_all_overrides,
    get_editor_meta,
    get_effective,
    import_config,
    reset_view,
    save_view,
    send_preview,
)
from tgplatform.modules.start.domain.types import StartViewKey
from tgplatform.presentation.api.deps import SessionDep, require_role
from tgplatform.shared.tenancy import TenantBotRepo, TenantContext, TenantRepo, UserRole
from tgplatform.shared.tenancy.models import BotKind, TenantBot

router = APIRouter(prefix="/start-templates", tags=["start-templates"])

AdminCtx = Annotated[TenantContext, require_role(UserRole.ADMIN)]


class ButtonLayoutIn(BaseModel):
    order: list[str] = Field(default_factory=list)
    hidden: list[str] = Field(default_factory=list)


class SaveViewIn(BaseModel):
    html: str
    buttons: list[dict[str, Any]] | None = None
    button_layout: ButtonLayoutIn | None = None


class IndustryPresetIn(BaseModel):
    industry: str
    lang: str = "uz"
    view_key: StartViewKey = "customer"
    business: str = "Biznes"


class PreviewIn(BaseModel):
    lang: str = "uz"
    view_key: StartViewKey = "customer"
    html: str | None = None
    buttons: list[dict[str, Any]] | None = None


class ImportIn(BaseModel):
    version: int = 1
    start_rich: dict[str, Any] = Field(default_factory=dict)
    start_buttons: dict[str, Any] = Field(default_factory=dict)


async def _load_tenant(session: SessionDep, ctx: TenantContext) -> Any:
    repo = TenantRepo(session)
    tenant = await repo.get(ctx.tenant_id)
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant topilmadi")
    return tenant


async def _apply_patch(session: SessionDep, tenant: Any, patch: dict[str, Any]) -> None:
    if not patch:
        return
    tenant.settings = {**tenant.settings, **patch}
    await session.flush()


@router.get("/meta")
async def meta(_ctx: AdminCtx) -> dict[str, Any]:
    return get_editor_meta()


@router.get("/effective")
async def effective(
    session: SessionDep,
    ctx: AdminCtx,
    lang: str = "uz",
    view_key: StartViewKey = "customer",
) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    return get_effective(dict(tenant.settings), lang=lang, view_key=view_key)


@router.get("/overrides")
async def overrides(session: SessionDep, ctx: AdminCtx) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    return get_all_overrides(dict(tenant.settings))


@router.put("/views/{view_key}")
async def put_view(
    view_key: StartViewKey,
    body: SaveViewIn,
    session: SessionDep,
    ctx: AdminCtx,
    lang: str = "uz",
) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    patch = save_view(
        dict(tenant.settings),
        lang=lang,
        view_key=view_key,
        html=body.html,
        buttons=body.buttons,
        button_layout=body.button_layout.model_dump() if body.button_layout else None,
    )
    await _apply_patch(session, tenant, patch)
    return get_effective({**tenant.settings, **patch}, lang=lang, view_key=view_key)


@router.delete("/views/{view_key}")
async def delete_view(
    view_key: StartViewKey,
    session: SessionDep,
    ctx: AdminCtx,
    lang: str = "uz",
) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    patch = reset_view(dict(tenant.settings), lang=lang, view_key=view_key)
    await _apply_patch(session, tenant, patch)
    return get_effective({**tenant.settings, **patch}, lang=lang, view_key=view_key)


@router.post("/presets/industry")
async def industry_preset(
    body: IndustryPresetIn,
    session: SessionDep,
    ctx: AdminCtx,
) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    patch = apply_industry_preset(
        dict(tenant.settings),
        industry=body.industry,
        lang=body.lang,
        view_key=body.view_key,
        business=body.business,
    )
    await _apply_patch(session, tenant, patch)
    return get_effective(
        {**tenant.settings, **patch},
        lang=body.lang,
        view_key=body.view_key,
    )


@router.get("/export")
async def export_templates(session: SessionDep, ctx: AdminCtx) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    return export_config(dict(tenant.settings))


@router.post("/import")
async def import_templates(
    body: ImportIn,
    session: SessionDep,
    ctx: AdminCtx,
) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    patch = import_config(dict(tenant.settings), body.model_dump())
    await _apply_patch(session, tenant, patch)
    return get_all_overrides({**tenant.settings, **patch})


@router.post("/preview")
async def preview(
    body: PreviewIn,
    session: SessionDep,
    ctx: AdminCtx,
) -> dict[str, Any]:
    tenant = await _load_tenant(session, ctx)
    if ctx.user_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id yo'q")

    repo = TenantBotRepo(session, ctx.tenant_id)
    bots = await repo.find(TenantBot.kind == BotKind.BOT)
    active = [b for b in bots if b.is_active and b.bot_token_enc]
    if not active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bot topilmadi")
    token = TenantBotRepo.reveal_token(active[0])
    if not token:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Token ochilmadi"
        )

    return await send_preview(
        bot_token=token,
        chat_id=ctx.user_id,
        tenant_slug=tenant.slug,
        settings=dict(tenant.settings),
        lang=body.lang,
        view_key=body.view_key,
        html_override=body.html,
        buttons_override=body.buttons,
    )
