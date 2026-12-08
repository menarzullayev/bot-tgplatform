"""`/start` Rich welcome yuborish — tenant konteksti bilan."""

from __future__ import annotations

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from tgplatform.presentation.bot.routing import StartView
from tgplatform.presentation.bot.start_delivery import apply_start_view as _apply_rich
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.tenancy import TenantRepo


async def deliver_start_view(
    message: Message,
    state: FSMContext,
    view: StartView,
    tenant_id: int,
    *,
    edit_message_id: int | None = None,
    message_effect_id: str | None = None,
) -> None:
    """Tenant slug/settings yuklab Rich start yuboradi yoki mavjud xabarni edit qiladi."""
    async with session_scope() as session:
        tenant = await TenantRepo(session).get(tenant_id)
    slug = tenant.slug if tenant is not None else "default"
    settings = dict(tenant.settings) if tenant is not None else {}
    await _apply_rich(
        message,
        state,
        view,
        tenant_slug=slug,
        tenant_settings=settings,
        edit_message_id=edit_message_id,
        message_effect_id=message_effect_id,
    )
