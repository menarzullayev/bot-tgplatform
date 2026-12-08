#!/usr/bin/env python3
"""E2E: /start → til tanlash → uz tanlash — Bot API RAW JSON.

Natija: ``data/probe_lang_uz_raw.json``
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import aiohttp
import sqlalchemy as sa

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pyrogram import Client
from pyrogram.raw.functions.messages import GetBotCallbackAnswer
from tgplatform.bot.routing import resolve_start_view

from tgplatform.modules.platform_setup.application.setup_mode import SETUP_PLACEHOLDER_TENANT_ID
from tgplatform.modules.userbot.infrastructure.local_store import load_session_string
from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine, session_scope
from tgplatform.shared.i18n import load_catalog, seed_translations
from tgplatform.shared.i18n.models import UserLocale
from tgplatform.shared.tenancy import TenantBotRepo, TenantRepo
from tgplatform.shared.tenancy.models import BotKind, TenantBot

OUT = ROOT / "data" / "probe_lang_uz_raw.json"
BOT = "BugVectorBot"
USER_PHONE = "998902336600"
CHAT_ID = 1808327630
LANG = "uz"


async def _call_raw_full(token: str, method: str, params: dict[str, Any]) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    timeout = aiohttp.ClientTimeout(total=60.0)
    async with (
        aiohttp.ClientSession(timeout=timeout, trust_env=True) as session,
        session.post(url, json=params, allow_redirects=False) as resp,
    ):
        return await resp.json(content_type=None)


async def _load_bot_token_and_tenant() -> tuple[str, int, str, dict[str, Any]]:
    settings_obj = get_settings()
    token = settings_obj.master_bot_token.strip()
    if not token:
        async with session_scope() as session:
            row = (
                (
                    await session.execute(
                        sa.select(TenantBot).where(
                            TenantBot.kind == BotKind.BOT,
                            TenantBot.is_active.is_(True),
                            TenantBot.bot_token_enc.isnot(None),
                        )
                    )
                )
                .scalars()
                .first()
            )
            if row is None:
                raise RuntimeError("Bot token topilmadi (.env MASTER_BOT_TOKEN yoki DB)")
            token = TenantBotRepo.reveal_token(row)
            assert token
            tenant = await TenantRepo(session).get(row.tenant_id)
            slug = tenant.slug if tenant else "default"
            settings = dict(tenant.settings) if tenant else {}
            return token, row.tenant_id, slug, settings

    # Setup mode / DB bo'sh — .env token
    return token, SETUP_PLACEHOLDER_TENANT_ID, "bugvector", {}


async def _reset_user_lang(tenant_id: int, telegram_id: int) -> None:
    async with session_scope() as session:
        await session.execute(
            sa.delete(UserLocale).where(
                UserLocale.tenant_id == tenant_id,
                UserLocale.telegram_id == telegram_id,
            )
        )
        await session.commit()


def _serialize_pyrogram_message(msg: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": msg.id,
        "date": str(msg.date),
        "text": msg.text,
        "caption": msg.caption,
        "from_user": {
            "id": msg.from_user.id if msg.from_user else None,
            "is_bot": msg.from_user.is_bot if msg.from_user else None,
            "username": getattr(msg.from_user, "username", None) if msg.from_user else None,
        },
    }
    if msg.reply_markup and getattr(msg.reply_markup, "inline_keyboard", None):
        buttons = []
        for row in msg.reply_markup.inline_keyboard:
            for b in row:
                btn: dict[str, Any] = {"text": b.text}
                if getattr(b, "callback_data", None):
                    btn["callback_data"] = b.callback_data
                if getattr(b, "icon_custom_emoji_id", None):
                    btn["icon_custom_emoji_id"] = b.icon_custom_emoji_id
                if getattr(b, "style", None):
                    btn["style"] = b.style
                buttons.append(btn)
        data["inline_keyboard"] = buttons
    return data


async def probe_e2e_live() -> dict[str, Any]:
    """Userbot: /start → uz callback → client ko'rinishi."""
    s = get_settings()
    ss = load_session_string(USER_PHONE)
    if not ss:
        return {"ok": False, "error": f"userbot session yo'q: {USER_PHONE}"}

    app = Client(
        "probe_lang_uz",
        api_id=s.api_id,
        api_hash=s.api_hash,
        session_string=ss,
        in_memory=True,
    )
    result: dict[str, Any] = {"ok": False, "steps": []}

    await app.start()
    try:
        await app.send_message(BOT, "/start")
        await asyncio.sleep(6)

        bot_msg = None
        async for m in app.get_chat_history(BOT, limit=8):
            if m.from_user and m.from_user.is_bot:
                bot_msg = m
                break
        if bot_msg is None:
            result["error"] = "Til tanlash xabari topilmadi"
            return result

        result["steps"].append(
            {"phase": "after_/start", "client_view": _serialize_pyrogram_message(bot_msg)}
        )

        peer = await app.resolve_peer(BOT)
        await app.invoke(
            GetBotCallbackAnswer(
                peer=peer,
                msg_id=bot_msg.id,
                data=f"lang:set:{LANG}".encode(),
            )
        )
        await asyncio.sleep(6)

        welcome_msg = None
        async for m in app.get_chat_history(BOT, limit=8):
            if m.from_user and m.from_user.is_bot and m.id == bot_msg.id:
                welcome_msg = m
                break

        if welcome_msg is None:
            result["error"] = "Welcome xabari topilmadi"
            return result

        result["steps"].append(
            {
                "phase": f"after_lang_set_{LANG}",
                "client_view": _serialize_pyrogram_message(welcome_msg),
                "same_message_id": welcome_msg.id == bot_msg.id,
            }
        )
        result["ok"] = True
    finally:
        await app.stop()

    return result


async def _picker_params(chat_id: int, telegram_lang: str) -> dict[str, Any]:
    from tgplatform.bot.keyboards.language import build_language_keyboard
    from tgplatform.bot.language_picker import build_language_picker_html

    from tgplatform.shared.telegram.rich_message import markup_to_api_dict

    html = build_language_picker_html(subject_id=chat_id, telegram_lang=telegram_lang)
    kb = build_language_keyboard("en", subject_id=chat_id, telegram_lang=telegram_lang)
    return {
        "rich_message": {"html": html},
        "reply_markup": markup_to_api_dict(kb),
    }


async def probe_bot_api_replay(
    token: str, tenant_id: int, slug: str, settings: dict[str, Any]
) -> dict[str, Any]:
    """Bot API to'liq javob: sendRichMessage (til tanlash)."""
    picker_resp = await _call_raw_full(
        token,
        "sendRichMessage",
        {"chat_id": CHAT_ID, **(await _picker_params(CHAT_ID, "en"))},
    )

    welcome_resp: dict[str, Any] | None = None
    message_id = None
    if picker_resp.get("ok") and isinstance(picker_resp.get("result"), dict):
        message_id = picker_resp["result"].get("message_id")

    if message_id and tenant_id != SETUP_PLACEHOLDER_TENANT_ID:
        from tgplatform.modules.start.application.resolver import (
            apply_button_layout,
            render_start_html,
            resolve_button_layout,
            resolve_start_template,
        )
        from tgplatform.modules.start.presentation.webapp import resolve_webapp_url
        from tgplatform.shared.telegram.rich_message import (
            build_styled_inline_keyboard,
            merge_markups,
        )

        async with session_scope() as session:
            await seed_translations(session)
            await load_catalog(session)
            view = await resolve_start_view(session, tenant_id, CHAT_ID, LANG, "Probe")

        template = resolve_start_template(view.view_key, view.lang, settings)
        layout = resolve_button_layout(settings, view.view_key)
        buttons = apply_button_layout(template.buttons, layout)
        html = render_start_html(template, view.context)
        webapp_url = resolve_webapp_url(tenant_slug=slug, settings=settings)
        styled = build_styled_inline_keyboard(buttons, webapp_url=webapp_url)
        markup = merge_markups(styled, view.kb, webapp_url=webapp_url)

        welcome_resp = await _call_raw_full(
            token,
            "editMessageText",
            {
                "chat_id": CHAT_ID,
                "message_id": message_id,
                "rich_message": {"html": html},
                "reply_markup": markup,
            },
        )

    return {
        "step1_sendRichMessage_language_picker": picker_resp,
        "step2_editMessageText_welcome_uz": welcome_resp,
        "step2_note": (
            "DB/setup mode bo'lsa step2 faqat e2e_live ichida ko'rinadi "
            "(setup wizard yoki root_home)."
        ),
    }


async def main() -> None:
    s = get_settings()
    init_engine(s.database_url)
    token, tenant_id, slug, settings = await _load_bot_token_and_tenant()

    await _reset_user_lang(tenant_id, CHAT_ID)

    async with session_scope() as session:
        await seed_translations(session)
        await load_catalog(session)

    report: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "user": {"telegram_id": CHAT_ID, "phone": USER_PHONE, "telegram_lang": "en"},
        "selected_lang": LANG,
        "bot": BOT,
        "note": (
            "bot_api_raw — Telegram Bot API to'liq HTTP javobi (ok/result). "
            "e2e_live — userbot /start + uz callback, Pyrogram client ko'rinishi."
        ),
    }

    report["e2e_live"] = await probe_e2e_live()
    report["bot_api_raw"] = await probe_bot_api_replay(token, tenant_id, slug, settings)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\n📄 {OUT}")


if __name__ == "__main__":
    asyncio.run(main())
