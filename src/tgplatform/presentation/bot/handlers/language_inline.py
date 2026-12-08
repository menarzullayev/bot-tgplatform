"""Inline qidiruv — til tanlash (switch_inline_query_current_chat)."""

from __future__ import annotations

import contextlib

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    ChosenInlineResult,
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultUnion,
    InputTextMessageContent,
    Message,
)

from tgplatform.presentation.bot.handlers.language import _apply_language_choice_from_user
from tgplatform.shared.i18n import CORE_LANGS, LANG_INFO, available_langs, t
from tgplatform.shared.tenancy import TenantContext

__all__ = ["router"]

router = Router(name="language_inline")

_LANGPICK_PREFIX = "langpick:"


def _search_lang_codes(query: str) -> list[str]:
    q = query.strip().lower()
    langs = available_langs() or list(CORE_LANGS)
    ordered = [c for c in CORE_LANGS if c in langs] + [c for c in langs if c not in CORE_LANGS]
    if not q:
        return ordered
    matched: list[str] = []
    for code in ordered:
        info = LANG_INFO.get(code)
        native = info.native.lower() if info else code
        if q in code or q in native or (info and q in info.flag):
            matched.append(code)
    return matched


@router.inline_query()
async def handle_lang_inline_search(inline_query: InlineQuery) -> None:
    """@Bot inline — til qidiruv (Search tugmasi `lang ` prefiksi bilan)."""
    raw = (inline_query.query or "").strip()
    if raw.lower().startswith("lang"):
        raw = raw[4:].strip()
    elif raw:
        return

    results: list[InlineQueryResultUnion] = []
    for code in _search_lang_codes(raw)[:20]:
        info = LANG_INFO.get(code)
        if info is None:
            continue
        results.append(
            InlineQueryResultArticle(
                id=f"{_LANGPICK_PREFIX}{code}",
                title=info.native,
                description=t("lang.choose", code),
                input_message_content=InputTextMessageContent(message_text=info.native),
            )
        )

    if results:
        await inline_query.answer(results, cache_time=5, is_personal=True)


@router.chosen_inline_result(F.result_id.startswith(_LANGPICK_PREFIX))
async def handle_lang_chosen_inline(
    chosen: ChosenInlineResult,
    state: FSMContext,
    tenant: TenantContext,
    bot: Bot,
) -> None:
    if chosen.from_user is None:
        return
    code = chosen.result_id.removeprefix(_LANGPICK_PREFIX)
    if code not in CORE_LANGS:
        return
    await _apply_language_choice_from_user(
        bot=bot,
        chat_id=chosen.from_user.id,
        user_id=chosen.from_user.id,
        first_name=chosen.from_user.first_name or "",
        lang=code,
        state=state,
        tenant=tenant,
        picker_message_id=None,
    )


@router.message(F.via_bot)
async def handle_via_bot_lang_message(
    message: Message,
    state: FSMContext,
    tenant: TenantContext,
) -> None:
    """Inline tanlov yuborgan qisqa matnni o'chiramiz (tanlov chosen handler'da)."""
    if message.from_user is None or not message.text:
        return
    for info in LANG_INFO.values():
        if info.native == message.text.strip():
            with contextlib.suppress(Exception):
                await message.delete()
            return
