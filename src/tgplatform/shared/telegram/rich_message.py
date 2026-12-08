"""Rich Message yuborish va styled inline keyboard (Bot API 10.1 / 9.4)."""

from __future__ import annotations

from typing import Any

from aiogram.types import InlineKeyboardMarkup

from tgplatform.modules.start.domain.types import StartButtonSpec
from tgplatform.modules.start.presentation.webapp import is_valid_telegram_webapp_url
from tgplatform.shared.raw_api.telegram import call_raw

__all__ = [
    "edit_rich_message",
    "markup_to_api_dict",
    "merge_markups",
    "send_rich_message",
    "send_rich_message_draft",
    "strip_invalid_webapp_buttons",
]


def _button_to_api_dict(spec: StartButtonSpec, *, webapp_url: str) -> dict[str, Any] | None:
    if not spec.visible:
        return None
    row: dict[str, Any] = {"text": spec.label}
    if spec.icon_custom_emoji_id:
        row["icon_custom_emoji_id"] = spec.icon_custom_emoji_id
    if spec.style:
        row["style"] = spec.style

    if spec.action == "web_app":
        if not is_valid_telegram_webapp_url(webapp_url):
            return None
        row["web_app"] = {"url": webapp_url}
        return row
    if spec.action == "url" and spec.url:
        row["url"] = spec.url
        return row
    callback = spec.callback_data or spec.id
    row["callback_data"] = callback
    return row


def build_styled_inline_keyboard(
    buttons: list[StartButtonSpec],
    *,
    webapp_url: str,
    row_width: int = 2,
) -> dict[str, Any]:
    """Styled tugmalardan Telegram API ``inline_keyboard`` dict."""
    api_buttons: list[dict[str, Any]] = []
    for spec in buttons:
        btn = _button_to_api_dict(spec, webapp_url=webapp_url)
        if btn is not None:
            api_buttons.append(btn)

    rows: list[list[dict[str, Any]]] = []
    i = 0
    while i < len(api_buttons):
        chunk = api_buttons[i : i + row_width]
        rows.append(chunk)
        i += row_width
    return {"inline_keyboard": rows}


def markup_to_api_dict(markup: InlineKeyboardMarkup | None) -> dict[str, Any] | None:
    if markup is None:
        return None
    rows: list[list[dict[str, Any]]] = []
    for row in markup.inline_keyboard:
        api_row: list[dict[str, Any]] = []
        for btn in row:
            d = btn.model_dump(exclude_none=True, by_alias=True)
            api_row.append(d)
        rows.append(api_row)
    return {"inline_keyboard": rows}


def strip_invalid_webapp_buttons(
    markup: dict[str, Any] | None,
    *,
    webapp_url: str,
) -> dict[str, Any] | None:
    """HTTP (dev) URL bo'lsa Web App tugmalarini olib tashlaydi."""
    if markup is None or is_valid_telegram_webapp_url(webapp_url):
        return markup
    rows: list[list[dict[str, Any]]] = []
    for row in markup.get("inline_keyboard") or []:
        kept = [btn for btn in row if "web_app" not in btn]
        if kept:
            rows.append(kept)
    if not rows:
        return None
    return {"inline_keyboard": rows}


def merge_markups(
    styled: dict[str, Any] | None,
    dynamic: InlineKeyboardMarkup | None,
    *,
    webapp_url: str = "",
) -> dict[str, Any] | None:
    """Styled template tugmalar + dinamik (masalan marketplace) birlashtirish."""
    dyn = markup_to_api_dict(dynamic)
    if styled is None and dyn is None:
        return None
    if styled is None:
        merged: dict[str, Any] | None = dyn
    elif dyn is None:
        merged = styled
    else:
        combined = list(styled.get("inline_keyboard") or [])
        combined.extend(dyn.get("inline_keyboard") or [])
        merged = {"inline_keyboard": combined}
    return strip_invalid_webapp_buttons(merged, webapp_url=webapp_url)


def _rich_params(
    html: str,
    *,
    reply_markup: dict[str, Any] | None = None,
    message_effect_id: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"rich_message": {"html": html}}
    if reply_markup is not None:
        params["reply_markup"] = reply_markup
    if message_effect_id:
        params["message_effect_id"] = message_effect_id
    return params


async def send_rich_message(
    bot_token: str,
    chat_id: int,
    html: str,
    *,
    reply_markup: dict[str, Any] | None = None,
    message_effect_id: str | None = None,
) -> dict[str, Any]:
    """``sendRichMessage`` — faqat HTML (Bot API 10.1 InputRichMessage)."""
    params: dict[str, Any] = {
        "chat_id": chat_id,
        **_rich_params(html, reply_markup=reply_markup, message_effect_id=message_effect_id),
    }
    return await call_raw(bot_token, "sendRichMessage", params)


async def send_rich_message_draft(
    bot_token: str,
    chat_id: int,
    draft_id: int,
    html: str,
) -> dict[str, Any]:
    """``sendRichMessageDraft`` — private chat, ephemeral preview."""
    params: dict[str, Any] = {
        "chat_id": chat_id,
        "draft_id": draft_id,
        "rich_message": {"html": html},
    }
    result = await call_raw(bot_token, "sendRichMessageDraft", params)
    if isinstance(result, dict) and "result" in result:
        return result
    return {"result": result}


async def edit_rich_message(
    bot_token: str,
    chat_id: int,
    message_id: int,
    html: str,
    *,
    reply_markup: dict[str, Any] | None = None,
    message_effect_id: str | None = None,
) -> dict[str, Any]:
    """``editMessageText`` + ``rich_message`` — mavjud xabarni Rich kontentga o'zgartiradi."""
    params: dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": message_id,
        **_rich_params(html, reply_markup=reply_markup, message_effect_id=message_effect_id),
    }
    return await call_raw(bot_token, "editMessageText", params)
