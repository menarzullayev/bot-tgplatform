"""/start Rich welcome yuborish — sendRichMessage + styled + dinamik markup merge."""

from __future__ import annotations

import logging
from typing import Any

from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, Message

from tgplatform.modules.linked_accounts.infrastructure.repo import UserLinkedAccountRepo
from tgplatform.modules.linked_accounts.presentation.bot.handlers import accounts_button_row
from tgplatform.modules.start.application.resolver import (
    apply_button_layout,
    render_start_html,
    resolve_button_layout,
    resolve_start_template,
)
from tgplatform.modules.start.presentation.webapp import resolve_webapp_url
from tgplatform.presentation.bot.routing import StartView
from tgplatform.shared.db.session import session_scope
from tgplatform.shared.telegram.rich_message import (
    build_styled_inline_keyboard,
    edit_rich_message,
    merge_markups,
    send_rich_message,
)

_log = logging.getLogger(__name__)

__all__ = ["apply_start_view"]


async def _merge_accounts_button(
    markup: dict[str, Any] | InlineKeyboardMarkup | None, telegram_id: int
) -> dict[str, Any] | None:
    async with session_scope() as session:
        count = await UserLinkedAccountRepo(session).count_by_owner(telegram_id)
    api_row = [
        btn.model_dump(exclude_none=True, by_alias=True) for btn in accounts_button_row(count)
    ]
    if markup is None:
        return {"inline_keyboard": [api_row]}
    if isinstance(markup, InlineKeyboardMarkup):
        rows = [
            [btn.model_dump(exclude_none=True, by_alias=True) for btn in row]
            for row in markup.inline_keyboard
        ]
    else:
        rows = [list(row) for row in (markup.get("inline_keyboard") or [])]
    rows.insert(0, api_row)
    return {"inline_keyboard": rows}


async def apply_start_view(
    message: Message,
    state: FSMContext,
    view: StartView,
    *,
    tenant_slug: str,
    tenant_settings: dict[str, Any],
    edit_message_id: int | None = None,
    message_effect_id: str | None = None,
) -> None:
    """StartView'ni Rich Message sifatida yuboradi yoki mavjud xabarni edit qiladi.

    ``message_effect_id`` faqat yangi ``sendRichMessage`` uchun; edit yo'q.
    """
    if view.state is not None:
        await state.set_state(view.state)
    else:
        await state.clear()

    chat_id = message.chat.id
    bot = message.bot
    if bot is None:
        _log.error("apply_start_view: message.bot yo'q")
        return

    token = bot.token
    webapp_url = resolve_webapp_url(tenant_slug=tenant_slug, settings=tenant_settings)

    template = resolve_start_template(view.view_key, view.lang, tenant_settings)
    layout = resolve_button_layout(tenant_settings, view.view_key)
    hidden = set(layout.hidden) | set(view.button_hidden)
    layout_hidden = type(layout)(order=layout.order, hidden=list(hidden))
    buttons = apply_button_layout(template.buttons, layout_hidden)

    html = render_start_html(template, view.context)
    styled = build_styled_inline_keyboard(buttons, webapp_url=webapp_url)
    markup = merge_markups(styled, view.kb, webapp_url=webapp_url)
    if message.from_user is not None:
        markup = await _merge_accounts_button(markup, message.from_user.id)

    try:
        if edit_message_id is not None:
            await edit_rich_message(
                token,
                chat_id,
                edit_message_id,
                html,
                reply_markup=markup,
            )
        else:
            await send_rich_message(
                token,
                chat_id,
                html,
                reply_markup=markup,
                message_effect_id=message_effect_id,
            )
    except Exception:
        _log.exception(
            "Rich start xato view=%s chat_id=%s edit=%s",
            view.view_key,
            chat_id,
            edit_message_id,
        )
        raise
