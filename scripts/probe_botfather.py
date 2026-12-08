#!/usr/bin/env python3
"""BotFather: Open mini app → bot bosish oqimi (GUI + MTProto RAW)."""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from pyrogram import Client, raw

from tgplatform.shared.config import get_settings
from tgplatform.shared.db.session import init_engine, session_scope
from tgplatform.shared.tenancy import decrypt_secret
from tgplatform.shared.tenancy.models import BotKind, TenantBot

OUT_DIR = Path("data/telegram_probe")
OUT_FILE = OUT_DIR / "botfather_webapp_raw.json"
LOG_FILE = Path.home() / ".local/share/TelegramDesktop/log.txt"
LAUNCHER = Path.home() / "Telegram/TelegramOfficial/launch-telegram.sh"
DISPLAY = ":1"
BOTFATHER = "BotFather"
TARGET_BOT = "BugVectorBot"
TARGET_BOT_ID = 8989776383


def _env() -> dict[str, str]:
    return {"DISPLAY": DISPLAY, **os.environ}


def _dump(obj: Any) -> Any:
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    s = str(obj)
    try:
        return json.loads(s)
    except Exception:
        return s


def _redact_url(url: str) -> str:
    """Auth tokenlarni faylda saqlamaslik."""
    return re.sub(
        r"(signature=|hash=|tgWebAppData=)[^&\s\"]+",
        r"\1REDACTED",
        url,
    )


def _log_marker(label: str) -> None:
    line = f"[{datetime.now().strftime('%Y.%m.%d %H:%M:%S')}] === {label} ===\n"
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line)


def _log_tail(since: int) -> list[str]:
    if not LOG_FILE.exists():
        return []
    return LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[since:]


def _webkit_info() -> dict[str, Any]:
    p = subprocess.run(["pgrep", "-a", "WebKit"], capture_output=True, text=True)
    lines = [ln for ln in p.stdout.strip().splitlines() if ln]
    return {"running": bool(lines), "processes": lines}


def _telegram_window_id() -> str | None:
    r = subprocess.run(
        ["xdotool", "search", "--class", "TelegramDesktop"],
        capture_output=True,
        text=True,
        env=_env(),
    )
    ids = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    return ids[-1] if ids else None


def _xdot(cmd: list[str], *, timeout: float = 5) -> dict[str, Any]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, env=_env(), timeout=timeout)
        return {"ok": p.returncode == 0, "rc": p.returncode, "stderr": p.stderr.strip() or None}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout", "cmd": " ".join(cmd)}


def _window_geometry(wid: str) -> dict[str, int]:
    r = subprocess.run(
        ["xdotool", "getwindowgeometry", "--shell", wid],
        capture_output=True,
        text=True,
        env=_env(),
    )
    vals: dict[str, int] = {}
    for line in r.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            if k in ("WIDTH", "HEIGHT", "X", "Y"):
                vals[k] = int(v)
    return vals


def _click_window(wid: str, x: int, y: int, *, label: str) -> dict[str, Any]:
    steps = [
        _xdot(["xdotool", "windowactivate", wid]),
        _xdot(["xdotool", "mousemove", "--window", wid, str(x), str(y)]),
        _xdot(["xdotool", "click", "1"]),
    ]
    return {"label": label, "x": x, "y": y, "steps": steps}


def _gui_open_botfather_chat() -> dict[str, Any]:
    """Ctrl+K → BotFather ( /mybots YO'Q )."""
    result: dict[str, Any] = {"flow": "open_chat_only", "steps": []}
    wid = _telegram_window_id()
    if not wid:
        result["error"] = "Telegram oynasi topilmadi"
        return result

    for cmd, name in [
        (["xdotool", "windowactivate", wid], "windowactivate"),
        (["xdotool", "key", "--clearmodifiers", "ctrl+k"], "ctrl+k"),
        (["xdotool", "type", "--delay", "20", "BotFather"], "type BotFather"),
        (["xdotool", "key", "Return"], "open chat"),
    ]:
        result["steps"].append({"step": name, **_xdot(cmd)})
        time.sleep(0.4)

    result["window_id"] = wid
    result["geometry"] = _window_geometry(wid)
    result["ok"] = all(s.get("ok") for s in result["steps"])
    return result


def _gui_open_main_mini_app(wid: str, geom: dict[str, int]) -> dict[str, Any]:
    """Pastdagi Open tugmasi + startapp deep link."""
    result: dict[str, Any] = {"methods": []}

    # 1) Deep link — Desktop ichida main web app ochadi
    link = "tg://resolve?domain=BotFather&startapp"
    dl = subprocess.run(
        [str(LAUNCHER), link],
        capture_output=True,
        text=True,
        env=_env(),
        timeout=8,
    )
    result["methods"].append(
        {
            "method": "deep_link_startapp",
            "link": link,
            "rc": dl.returncode,
            "stderr": dl.stderr.strip() or None,
        }
    )
    time.sleep(3)

    w = geom.get("WIDTH", 1200)
    h = geom.get("HEIGHT", 800)
    # 2) Open tugmasi — composer past-o'ng (taxminiy)
    open_click = _click_window(wid, int(w * 0.88), h - 55, label="Open button (composer)")
    result["methods"].append(open_click)
    time.sleep(4)

    result["webkit_after_open"] = _webkit_info()
    return result


def _gui_click_bot_in_webview(wid: str, geom: dict[str, int]) -> dict[str, Any]:
    """Mini app ichida bot qatoriga bosish (WebView panel o'ng tomonda)."""
    w = geom.get("WIDTH", 1200)
    h = geom.get("HEIGHT", 800)
    clicks = [
        _click_window(wid, int(w * 0.72), int(h * 0.28), label="bot row 1 (panel)"),
        _click_window(wid, int(w * 0.72), int(h * 0.38), label="bot row 2 (panel)"),
        _click_window(wid, int(w * 0.72), int(h * 0.48), label="bot row 3 (panel)"),
    ]
    for c in clicks:
        time.sleep(2)
    return {"clicks": clicks, "webkit_after_clicks": _webkit_info()}


async def _userbot_main_webview(app: Client) -> dict[str, Any]:
    """Open tugmasi = messages.RequestMainWebView (MTProto RAW)."""
    peer = await app.resolve_peer(BOTFATHER)
    try:
        r = await app.invoke(
            raw.functions.messages.RequestMainWebView(
                peer=peer,
                bot=peer,
                platform="desktop",
            )
        )
        url = getattr(r, "url", str(r))
        return {
            "ok": True,
            "method": "messages.RequestMainWebView",
            "fullsize": getattr(r, "fullsize", None),
            "fullscreen": getattr(r, "fullscreen", None),
            "url": url,
            "url_redacted": _redact_url(url),
            "raw": _dump(r),
        }
    except Exception as exc:
        return {"ok": False, "method": "messages.RequestMainWebView", "error": str(exc)}


async def _userbot_find_bug_vector(app: Client) -> dict[str, Any]:
    """BotFather /mybots callback orqali BugVectorBot tugmasini topish."""
    await app.send_message(BOTFATHER, "/mybots")
    await asyncio.sleep(3)
    found = None
    page = 0
    for _ in range(12):
        async for m in app.get_chat_history(BOTFATHER, limit=3):
            if not m.reply_markup:
                continue
            for row in m.reply_markup.inline_keyboard:
                for b in row:
                    text = (b.text or "").lower()
                    cb = b.callback_data or ""
                    if TARGET_BOT.lower() in text or str(TARGET_BOT_ID) in cb:
                        found = {"text": b.text, "callback_data": cb, "page": page}
                        break
                if found:
                    break
            if found:
                break
        if found:
            break
        # keyingi sahifa
        async for m in app.get_chat_history(BOTFATHER, limit=1):
            if m.reply_markup:
                for row in m.reply_markup.inline_keyboard:
                    for b in row:
                        if b.text in ("»", ">>", "Next") or (b.callback_data or "").startswith(
                            "bots?o="
                        ):
                            await app.request_callback_answer(
                                BOTFATHER, m.id, b.callback_data, timeout=15
                            )
                            page += 1
                            await asyncio.sleep(2)
                            break
        else:
            break

    callback_raw = None
    if found:
        async for m in app.get_chat_history(BOTFATHER, limit=2):
            if m.reply_markup:
                try:
                    await app.request_callback_answer(
                        BOTFATHER, m.id, found["callback_data"], timeout=15
                    )
                    callback_raw = {"message_id": m.id, "callback_data": found["callback_data"]}
                except Exception as exc:
                    callback_raw = {"error": str(exc), "callback_data": found["callback_data"]}
                break
        await asyncio.sleep(2)

    return {"target_bot": TARGET_BOT, "found": found, "callback_probe": callback_raw}


async def main() -> None:
    s = get_settings()
    init_engine(s.database_url)
    async with session_scope() as session:
        row = (
            (
                await session.execute(
                    sa.select(TenantBot).where(
                        TenantBot.kind == BotKind.USERBOT, TenantBot.is_active.is_(True)
                    )
                )
            )
            .scalars()
            .first()
        )
        if not row or not row.session_string_enc:
            raise SystemExit("Userbot sessiyasi yo'q")
        session_string = decrypt_secret(row.session_string_enc)

    log_start = len(_log_tail(0))
    _log_marker("probe: BotFather Open mini app boshlandi")

    chat_gui = _gui_open_botfather_chat()
    time.sleep(1)

    mini_app_gui: dict[str, Any] = {"skipped": True}
    bot_click_gui: dict[str, Any] = {"skipped": True}
    wid = chat_gui.get("window_id")
    geom = chat_gui.get("geometry") or {}
    if wid and geom:
        mini_app_gui = _gui_open_main_mini_app(str(wid), geom)
        bot_click_gui = _gui_click_bot_in_webview(str(wid), geom)

    time.sleep(3)
    log_new = _log_tail(log_start)

    app = Client(
        "botfather_webapp_probe",
        api_id=s.api_id,
        api_hash=s.api_hash,
        session_string=session_string,
        in_memory=True,
    )
    await app.start()
    main_wv = await _userbot_main_webview(app)
    if main_wv.get("url"):
        main_wv["url"] = _redact_url(main_wv["url"])
    if isinstance(main_wv.get("raw"), dict) and main_wv["raw"].get("url"):
        main_wv["raw"]["url"] = _redact_url(main_wv["raw"]["url"])
    bug_bot = await _userbot_find_bug_vector(app)
    await app.stop()

    out = {
        "captured_at": datetime.now(UTC).isoformat(),
        "flow": "BotFather chat → Open mini app → bot click (WebView)",
        "gui": {
            "open_chat": chat_gui,
            "open_mini_app": mini_app_gui,
            "click_bot_in_webview": bot_click_gui,
        },
        "desktop_log_new_lines": log_new,
        "webkit_final": _webkit_info(),
        "mtproto_raw": {
            "request_main_webview": main_wv,
            "bug_vector_bot_callback": bug_bot,
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ RAW: {OUT_FILE}")
    print(f"   Chat GUI: {'OK' if chat_gui.get('ok') else 'XATO'}")
    print(f"   RequestMainWebView: {'OK' if main_wv.get('ok') else 'XATO'}")
    print(f"   WebKit: {'bor' if out['webkit_final']['running'] else 'yoq'}")
    print(f"   BugVectorBot topildi: {'ha' if bug_bot.get('found') else 'yoq'}")
    if main_wv.get("url_redacted"):
        print(f"   WebApp URL: {main_wv['url_redacted'][:100]}...")


if __name__ == "__main__":
    asyncio.run(main())
