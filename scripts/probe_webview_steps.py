#!/usr/bin/env python3
"""BotFather TMA WebView — ketma-ket RAW probe (koordinata + log).

Ishlatish:
  uv run python scripts/probe_webview_steps.py step1          # baseline
  uv run python scripts/probe_webview_steps.py step2          # BotFather chat
  uv run python scripts/probe_webview_steps.py step3          # Open TMA + screenshot
  uv run python scripts/probe_webview_steps.py step4 --x 588 --y 179   # bot click + log
  uv run python scripts/probe_webview_steps.py mouse          # sichqoncha joyi
  uv run python scripts/probe_webview_steps.py watch          # log kuzatuv (30s)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

OUT_DIR = Path("data/telegram_probe/webview_steps")
LOG_FILE = Path.home() / ".local/share/TelegramDesktop/log.txt"
LAUNCHER = Path.home() / "Telegram/TelegramOfficial/launch-telegram.sh"
STATE_FILE = OUT_DIR / "state.json"
DISPLAY = ":1"
BOTFATHER = "BotFather"
LOG_FILTER = re.compile(
    r"WebView|BotWebView|WEBFILE|crash|Panel|Export|webkit|wvbots|Error binding|"
    r"Could not parse|Could not initialize|probe:",
    re.I,
)


def _env() -> dict[str, str]:
    return {"DISPLAY": DISPLAY, **os.environ}


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _log_line_count() -> int:
    if not LOG_FILE.exists():
        return 0
    return len(LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines())


def _log_marker(label: str) -> None:
    ts = datetime.now().strftime("%Y.%m.%d %H:%M:%S")
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{ts}] === probe_webview: {label} ===\n")


def _log_slice(start: int, end: int | None = None) -> list[str]:
    lines = (
        LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        if LOG_FILE.exists()
        else []
    )
    return lines[start:end]


def _log_filtered(start: int) -> list[str]:
    return [ln for ln in _log_slice(start) if LOG_FILTER.search(ln)]


def _webkit() -> dict[str, Any]:
    p = subprocess.run(["pgrep", "-a", "WebKit"], capture_output=True, text=True)
    procs = [ln for ln in p.stdout.strip().splitlines() if ln]
    wh = subprocess.run(["pgrep", "-a", "webviewhelper"], capture_output=True, text=True)
    wh_procs = [ln for ln in wh.stdout.strip().splitlines() if ln]
    return {"webkit": procs, "webviewhelper": wh_procs, "any": bool(procs or wh_procs)}


def _telegram_pids() -> list[str]:
    p = subprocess.run(["pgrep", "-a", "Telegram"], capture_output=True, text=True)
    return [ln for ln in p.stdout.strip().splitlines() if ln]


def _window_id() -> str | None:
    r = subprocess.run(
        ["xdotool", "search", "--class", "TelegramDesktop"],
        capture_output=True,
        text=True,
        env=_env(),
    )
    ids = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    return ids[-1] if ids else None


def _geometry(wid: str) -> dict[str, int]:
    r = subprocess.run(
        ["xdotool", "getwindowgeometry", "--shell", wid],
        capture_output=True,
        text=True,
        env=_env(),
    )
    out: dict[str, int] = {}
    for line in r.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            if k in ("X", "Y", "WIDTH", "HEIGHT"):
                out[k] = int(v)
    return out


def _xdot(cmd: list[str], timeout: float = 5) -> dict[str, Any]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, env=_env(), timeout=timeout)
        return {"ok": p.returncode == 0, "rc": p.returncode, "stderr": p.stderr.strip() or None}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout", "cmd": " ".join(cmd)}


def _click(wid: str, x: int, y: int) -> list[dict[str, Any]]:
    return [
        {"action": "windowactivate", **_xdot(["xdotool", "windowactivate", wid])},
        {"action": "mousemove", **_xdot(["xdotool", "mousemove", "--window", wid, str(x), str(y)])},
        {"action": "click", **_xdot(["xdotool", "click", "1"])},
    ]


def _screenshot(wid: str, path: Path) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    # ImageMagick: oyna screenshot
    r = subprocess.run(
        ["import", "-window", wid, str(path)],
        capture_output=True,
        text=True,
        env=_env(),
        timeout=15,
    )
    return {
        "ok": r.returncode == 0 and path.exists(),
        "path": str(path),
        "size_bytes": path.stat().st_size if path.exists() else 0,
        "stderr": r.stderr.strip() or None,
    }


def _save_step(name: str, payload: dict[str, Any]) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    # state yangilash
    state: dict[str, Any] = {}
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    state["last_step"] = name
    state["last_at"] = _now()
    state.update({k: payload.get(k) for k in ("window_id", "geometry") if k in payload})
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _raw_snapshot(label: str, log_start: int) -> dict[str, Any]:
    return {
        "label": label,
        "at": _now(),
        "telegram_processes": _telegram_pids(),
        "window_id": _window_id(),
        "geometry": _geometry(_window_id()) if _window_id() else None,
        "webkit": _webkit(),
        "log_line_count": _log_line_count(),
        "log_new_all": _log_slice(log_start),
        "log_new_filtered": _log_filtered(log_start),
    }


def cmd_step1(_: argparse.Namespace) -> None:
    log_start = _log_line_count()
    _log_marker("step1 baseline")
    payload = _raw_snapshot("step1_baseline", log_start)
    p = _save_step("step1_baseline", payload)
    print(f"✅ step1 → {p}")
    print(f"   WebKit: {'bor' if payload['webkit']['any'] else 'yoq'}")
    print(f"   Log filtered: {len(payload['log_new_filtered'])}")


def cmd_step2(_: argparse.Namespace) -> None:
    log_start = _log_line_count()
    _log_marker("step2 open BotFather chat")
    wid = _window_id()
    if not wid:
        sys.exit("Telegram oynasi topilmadi")

    steps = []
    for cmd, name in [
        (["xdotool", "windowactivate", wid], "activate"),
        (["xdotool", "key", "--clearmodifiers", "Escape"], "escape_overlays"),
        (["xdotool", "key", "--clearmodifiers", "ctrl+k"], "ctrl+k"),
        (["xdotool", "type", "--delay", "20", "BotFather"], "type"),
        (["xdotool", "key", "Return"], "enter"),
    ]:
        steps.append({"step": name, **_xdot(cmd)})
        time.sleep(0.5)

    time.sleep(1.5)
    shot = _screenshot(wid, OUT_DIR / "step2_botfather_chat.png")
    payload = _raw_snapshot("step2_botfather_chat", log_start)
    payload["gui_steps"] = steps
    payload["window_id"] = wid
    payload["geometry"] = _geometry(wid)
    payload["screenshot"] = shot
    p = _save_step("step2_botfather_chat", payload)
    print(f"✅ step2 → {p}")
    print(f"   Oyna: {payload['geometry']}")
    print(f"   Screenshot: {shot.get('path')} — BotFather chat ochilganini tekshiring")


def cmd_step3(args: argparse.Namespace) -> None:
    log_start = _log_line_count()
    mode = args.mode
    _log_marker(f"step3 open TMA mode={mode}")
    wid = _window_id()
    if not wid:
        sys.exit("Telegram oynasi topilmadi")
    geom = _geometry(wid)

    _xdot(["xdotool", "windowactivate", wid])
    # Escape ishlatilmaydi — BotFather chat yopilib qoladi
    time.sleep(0.2)

    methods = []
    w, h = geom.get("WIDTH", 800), geom.get("HEIGHT", 600)
    open_x, open_y = args.open_x, args.open_y

    if mode in ("deep", "both"):
        link = "tg://resolve?domain=BotFather&startapp"
        dl = subprocess.run(
            [str(LAUNCHER), link], capture_output=True, text=True, env=_env(), timeout=8
        )
        methods.append({"method": "deep_link", "link": link, "rc": dl.returncode})
        time.sleep(5)

    if mode in ("click", "both"):
        methods.append(
            {
                "method": "click_open_button",
                "x": open_x,
                "y": open_y,
                "clicks": _click(wid, open_x, open_y),
            }
        )
        time.sleep(5)

    shot = _screenshot(wid, OUT_DIR / "step3_tma_open.png")
    payload = _raw_snapshot("step3_tma_open", log_start)
    payload["window_id"] = wid
    payload["geometry"] = geom
    payload["open_mode"] = mode
    payload["open_coords"] = {"x": open_x, "y": open_y}
    payload["open_methods"] = methods
    payload["suggested_click_zones"] = {
        "open_button": {"x": open_x, "y": open_y, "note": "composer past-chap ko'k Open"},
        "tma_bot_rows": [
            {
                "row": 1,
                "x": int(w * 0.55),
                "y": int(h * 0.22),
                "note": "TMA ochilgandan keyin screenshot bilan tekshirish",
            },
            {"row": 2, "x": int(w * 0.55), "y": int(h * 0.32)},
            {"row": 3, "x": int(w * 0.55), "y": int(h * 0.42)},
        ],
    }
    payload["screenshot"] = shot
    p = _save_step("step3_tma_open", payload)
    print(f"✅ step3 → {p}")
    if shot["ok"]:
        print(f"   Screenshot: {shot['path']}")
    print(f"   WebKit: {payload['webkit']}")
    print(f"   Log filtered: {payload['log_new_filtered']}")


def cmd_step4(args: argparse.Namespace) -> None:
    if args.x is None or args.y is None:
        sys.exit("step4 uchun --x va --y kerak (step3 screenshot yoki mouse dan)")

    log_start = _log_line_count()
    _log_marker(f"step4 click bot @ ({args.x},{args.y})")
    wid = _window_id()
    if not wid:
        sys.exit("Telegram oynasi topilmadi")

    clicks = _click(wid, args.x, args.y)
    time.sleep(float(args.wait))

    shot = _screenshot(wid, OUT_DIR / f"step4_click_{args.x}_{args.y}.png")
    payload = _raw_snapshot("step4_bot_click", log_start)
    payload["click"] = {"x": args.x, "y": args.y, "window_relative": True, "actions": clicks}
    payload["screenshot_after"] = shot
    payload["window_id"] = wid
    payload["geometry"] = _geometry(wid)
    p = _save_step(f"step4_click_{args.x}_{args.y}", payload)
    print(f"✅ step4 → {p}")
    print(f"   WebKit: {payload['webkit']}")
    print(f"   Log filtered ({len(payload['log_new_filtered'])}):")
    for ln in payload["log_new_filtered"]:
        print(f"     {ln}")


def cmd_mouse(_: argparse.Namespace) -> None:
    r = subprocess.run(
        ["xdotool", "getmouselocation", "--shell"],
        capture_output=True,
        text=True,
        env=_env(),
    )
    vals: dict[str, str] = {}
    for line in r.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k] = v

    wid = _window_id()
    rel: dict[str, Any] = {"window_id": wid}
    if wid and "X" in vals and "Y" in vals:
        g = _geometry(wid)
        rel["geometry"] = g
        rel["relative_x"] = int(vals["X"]) - g.get("X", 0)
        rel["relative_y"] = int(vals["Y"]) - g.get("Y", 0)
        rel["step4_cmd"] = (
            f"uv run python scripts/probe_webview_steps.py step4 --x {rel['relative_x']} --y {rel['relative_y']}"
        )

    payload = {"at": _now(), "absolute": vals, "window_relative": rel}
    p = _save_step("mouse_position", payload)
    print(f"✅ mouse → {p}")
    print(json.dumps(payload, indent=2))


def cmd_sequence_open(args: argparse.Namespace) -> None:
    """step2 + step3(click) ketma-ket — chat yo'qolmasin."""
    cmd_step2(args)
    time.sleep(0.5)
    cmd_step3(args)


def cmd_watch(args: argparse.Namespace) -> None:
    start = _log_line_count()
    _log_marker(f"watch {args.seconds}s boshlandi")
    print(f"Kuzatilmoqda {args.seconds}s — BotFather TMA da bot bosing...")
    deadline = time.time() + args.seconds
    seen = start
    while time.time() < deadline:
        cur = _log_line_count()
        for ln in _log_slice(seen, cur):
            if LOG_FILTER.search(ln):
                print(ln)
        seen = cur
        time.sleep(0.5)
    payload = _raw_snapshot(f"watch_{args.seconds}s", start)
    p = _save_step(f"watch_{args.seconds}s", payload)
    print(f"\n✅ watch → {p} ({len(payload['log_new_filtered'])} filtered lines)")


def main() -> None:
    parser = argparse.ArgumentParser(description="BotFather TMA WebView ketma-ket probe")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("step1", help="Baseline snapshot")
    sub.add_parser("step2", help="BotFather chat ochish")
    p3 = sub.add_parser("step3", help="Open TMA + screenshot")
    p3.add_argument("--mode", choices=["click", "deep", "both"], default="click")
    p3.add_argument(
        "--open-x", type=int, default=460, help="Open tugma X (oyna nisbatan, chat pane)"
    )
    p3.add_argument("--open-y", type=int, default=635, help="Open tugma Y (oyna nisbatan)")
    p4 = sub.add_parser("step4", help="Bot click + log")
    p4.add_argument("--x", type=int)
    p4.add_argument("--y", type=int)
    p4.add_argument("--wait", type=float, default=5.0, help="Click keyin kutish (s)")
    sub.add_parser("mouse", help="Sichqoncha joyini saqlash")
    pseq = sub.add_parser("sequence-open", help="step2 + step3(click) ketma-ket")
    pseq.add_argument("--mode", choices=["click", "deep", "both"], default="click")
    pseq.add_argument("--open-x", type=int, default=460)
    pseq.add_argument("--open-y", type=int, default=635)
    pw = sub.add_parser("watch", help="Log kuzatuv")
    pw.add_argument("--seconds", type=int, default=30)

    args = parser.parse_args()
    cmds = {
        "step1": cmd_step1,
        "step2": cmd_step2,
        "step3": cmd_step3,
        "step4": cmd_step4,
        "mouse": cmd_mouse,
        "watch": cmd_watch,
        "sequence-open": cmd_sequence_open,
    }
    cmds[args.cmd](args)


if __name__ == "__main__":
    main()
