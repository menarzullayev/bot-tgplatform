#!/usr/bin/env python3
"""Live /start Rich Message probe — sendRichMessage API + E2E userbot /start.

Ishlatish:
  python3 scripts/probe_start_rich.py              # API + E2E
  python3 scripts/probe_start_rich.py --api-only   # faqat sendRichMessage raw test
  python3 scripts/probe_start_rich.py --e2e-only   # faqat /start orqali

Natija: ``data/probe_start_rich_report.json``
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pyrogram import Client  # noqa: E402

from tgplatform.core.config import get_settings  # noqa: E402
from tgplatform.core.db.session import init_engine, session_scope  # noqa: E402
from tgplatform.core.raw_api.telegram import TelegramRawAPIError, call_raw  # noqa: E402
from tgplatform.core.start.resolver import render_start_html, resolve_start_template  # noqa: E402
from tgplatform.core.telegram.rich_message import (  # noqa: E402
    build_styled_inline_keyboard,
    send_rich_message,
)
from tgplatform.core.tenancy import TenantBotRepo, TenantRepo, decrypt_secret  # noqa: E402
from tgplatform.core.tenancy.models import BotKind, TenantBot  # noqa: E402
from tgplatform.core.userbot.local_store import load_first_session, load_session_string  # noqa: E402

OUT = ROOT / "data" / "probe_start_rich_report.json"
DEFAULT_BOT = "BugVectorBot"


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def _load_bot_token() -> tuple[str, int, str]:
    """(token, tenant_id, tenant_slug) qaytaradi."""
    async with session_scope() as session:
        stmt = sa.select(TenantBot).where(
            TenantBot.kind == BotKind.BOT,
            TenantBot.is_active.is_(True),
            TenantBot.bot_token_enc.isnot(None),
        )
        bot_row = (await session.execute(stmt)).scalars().first()
        if bot_row is None:
            raise RuntimeError("Faol TenantBot (kind=bot) topilmadi — bootstrap qiling.")
        token = TenantBotRepo.reveal_token(bot_row)
        assert token
        tenant = await TenantRepo(session).get(bot_row.tenant_id)
        slug = tenant.slug if tenant else "default"
        return token, bot_row.tenant_id, slug


async def _load_userbot_session(phone: str | None = None) -> str:
    if phone:
        ss = load_session_string(phone)
        if ss:
            return ss
    pair = load_first_session()
    if pair is not None:
        return pair[0]
    async with session_scope() as session:
        stmt = sa.select(TenantBot).where(
            TenantBot.kind == BotKind.USERBOT,
            TenantBot.is_active.is_(True),
            TenantBot.session_string_enc.isnot(None),
        )
        row = (await session.execute(stmt)).scalars().first()
        if row is None or not row.session_string_enc:
            raise RuntimeError("Faol userbot (TenantBot kind=userbot) topilmadi.")
        return decrypt_secret(row.session_string_enc) or ""


async def probe_api_direct(chat_id: int) -> dict[str, Any]:
    """Bot token bilan to'g'ridan-to'g'ri sendRichMessage."""
    token, tenant_id, slug = await _load_bot_token()
    settings: dict[str, Any] = {}
    async with session_scope() as session:
        tenant = await TenantRepo(session).get(tenant_id)
        settings = dict(tenant.settings) if tenant else {}

    tmpl = resolve_start_template("customer", "uz", settings)
    html = render_start_html(tmpl, {"name": "Probe"})
    from tgplatform.core.start.webapp import resolve_webapp_url

    webapp_url = resolve_webapp_url(tenant_slug=slug, settings=settings)
    markup = build_styled_inline_keyboard(tmpl.buttons, webapp_url=webapp_url)

    result: dict[str, Any] = {
        "ok": False,
        "method": "sendRichMessage",
        "chat_id": chat_id,
        "webapp_url": webapp_url,
        "html_preview": html[:200],
    }
    try:
        me = await call_raw(token, "getMe", {})
        result["bot"] = me.get("username")
        msg = await send_rich_message(token, chat_id, html, reply_markup=markup)
        result["ok"] = True
        result["message_id"] = msg.get("message_id")
        result["has_rich_message"] = "rich_message" in msg
        result["reply_markup_rows"] = len(
            (msg.get("reply_markup") or {}).get("inline_keyboard") or []
        )
    except TelegramRawAPIError as exc:
        result["error"] = str(exc)
        result["error_code"] = exc.error_code
    return result


async def probe_e2e(bot_username: str, *, userbot_phone: str | None = None) -> dict[str, Any]:
    """Userbot /start yuboradi, javobni tahlil qiladi."""
    s = get_settings()
    ss = await _load_userbot_session(userbot_phone)
    app: Any = Client(
        "probe_start_rich",
        api_id=s.api_id,
        api_hash=s.api_hash,
        session_string=ss,
        in_memory=True,
    )
    result: dict[str, Any] = {"ok": False, "bot": bot_username, "steps": []}

    await app.start()
    try:
        me = await app.get_me()
        result["userbot_id"] = me.id

        await app.send_message(bot_username, "/start")
        await asyncio.sleep(5)

        msgs: list[Any] = []
        async for m in app.get_chat_history(bot_username, limit=5):
            if m.from_user and m.from_user.is_bot:
                msgs.append(m)

        if not msgs:
            result["error"] = "Bot javobi topilmadi (5s ichida)"
            return result

        msg = msgs[0]
        step: dict[str, Any] = {
            "message_id": msg.id,
            "date": str(msg.date),
            "text": (msg.text or "")[:500],
            "has_text": bool(msg.text),
            "has_caption": bool(msg.caption),
        }

        # Pyrogram reply_markup
        if msg.reply_markup and getattr(msg.reply_markup, "inline_keyboard", None):
            buttons: list[dict[str, Any]] = []
            for row in msg.reply_markup.inline_keyboard:
                for b in row:
                    info: dict[str, Any] = {"text": b.text}
                    if getattr(b, "callback_data", None):
                        info["callback_data"] = b.callback_data
                    if getattr(b, "url", None):
                        info["url"] = b.url
                    if getattr(b, "web_app", None):
                        info["web_app"] = getattr(b.web_app, "url", str(b.web_app))
                    buttons.append(info)
            step["buttons"] = buttons
            step["button_count"] = len(buttons)
            step["has_web_app"] = any("web_app" in x for x in buttons)

        # Rich Message: matn bo'sh, lekin xabar kelgan bo'lishi mumkin (Pyrogram cheklovi)
        raw = getattr(msg, "_client", None)
        step["likely_rich_message"] = not step.get("has_text") and not step.get("has_caption")

        result["steps"].append(step)
        result["ok"] = bool(
            step.get("text")
            or step.get("buttons")
            or step.get("likely_rich_message")
        )
        result["likely_rich"] = step.get("likely_rich_message") or step.get("has_web_app")
        result["note"] = (
            "Pyrogram rich_message matn/tugmalarni to'liq ko'rsatmasligi mumkin — "
            "api_direct test ishonchliroq."
        )
    finally:
        await app.stop()

    return result


async def run(
    *,
    api_only: bool,
    e2e_only: bool,
    bot_username: str,
    userbot_phone: str | None = None,
) -> dict[str, Any]:
    s = get_settings()
    init_engine(s.database_url)

    report: dict[str, Any] = {
        "generated_at": _now(),
        "bot_username": bot_username,
        "webapp_base_url": s.webapp_base_url,
        "userbot_phone": userbot_phone,
        "api_direct": None,
        "e2e_start": None,
    }

    if not e2e_only:
        ss = await _load_userbot_session(userbot_phone)
        app: Any = Client(
            "probe_chat_id",
            api_id=s.api_id,
            api_hash=s.api_hash,
            session_string=ss,
            in_memory=True,
        )
        await app.start()
        me = await app.get_me()
        chat_id = me.id
        await app.stop()
        report["api_direct"] = await probe_api_direct(chat_id)

    if not api_only:
        report["e2e_start"] = await probe_e2e(bot_username, userbot_phone=userbot_phone)

    report["success"] = (
        (report["api_direct"] or {}).get("ok") is True
        if not e2e_only
        else True
    ) and ((report["e2e_start"] or {}).get("ok") is True if not api_only else True)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main() -> None:
    p = argparse.ArgumentParser(description="Live /start Rich Message probe")
    p.add_argument("--api-only", action="store_true", help="Faqat sendRichMessage raw test")
    p.add_argument("--e2e-only", action="store_true", help="Faqat userbot /start E2E")
    p.add_argument("--bot", default=DEFAULT_BOT, help=f"Bot username (default: {DEFAULT_BOT})")
    p.add_argument(
        "--userbot-phone",
        default=None,
        help="Lokal userbot telefon (+998...) — default: birinchi data/userbots/ yoki DB",
    )
    args = p.parse_args()
    import os

    phone = args.userbot_phone or os.environ.get("USERBOT_PHONE")
    report = asyncio.run(
        run(
            api_only=args.api_only,
            e2e_only=args.e2e_only,
            bot_username=args.bot.lstrip("@"),
            userbot_phone=phone,
        )
    )

    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\n📄 Report: {OUT}")

    api_ok = (report.get("api_direct") or {}).get("ok")
    e2e_ok = (report.get("e2e_start") or {}).get("ok")
    if args.api_only:
        sys.exit(0 if api_ok else 1)
    if args.e2e_only:
        sys.exit(0 if e2e_ok else 1)
    sys.exit(0 if report.get("success") else 1)


if __name__ == "__main__":
    main()
