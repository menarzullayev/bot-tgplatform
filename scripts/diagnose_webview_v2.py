#!/usr/bin/env python3
"""WebKit ViewTransition crash — aniq ajratish (Telegram'siz)."""

from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

OUT = Path("data/telegram_probe/webview_diag/diag_report_v2.json")
HTML = Path("data/telegram_probe/webview_diag/viewtransition_auto.html").resolve()
DISPLAY = os.environ.get("DISPLAY", ":1")

MINIBROWSERS = [
    ("system_41", "/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser"),
    ("system_41_libexec", "/usr/libexec/webkit2gtk-4.1/MiniBrowser"),
]

ENV_PROFILES = [
    ("default", {}),
    (
        "dmabuf_off",
        {
            "WEBKIT_DISABLE_DMABUF_RENDERER": "1",
            "WEBKIT_DISABLE_COMPOSITING_MODE": "1",
        },
    ),
    (
        "software_gl",
        {
            "WEBKIT_DISABLE_DMABUF_RENDERER": "1",
            "LIBGL_ALWAYS_SOFTWARE": "1",
        },
    ),
    (
        "telegram_env",
        {
            "WEBKIT_DISABLE_DMABUF_RENDERER": "1",
            "WEBKIT_DISABLE_COMPOSITING_MODE": "1",
            "QT_QPA_PLATFORM": "xcb",
            "GDK_BACKEND": "x11",
            "GDK_GL": "disable",
        },
    ),
]


def webkit_pids() -> list[str]:
    r = subprocess.run(
        ["pgrep", "-f", "WebKitWebProcess"],
        capture_output=True,
        text=True,
    )
    return [p for p in r.stdout.strip().split() if p]


def run_test(browser_id: str, browser_path: str, profile_id: str, env: dict) -> dict:
    if not Path(browser_path).exists():
        return {"id": f"{browser_id}_{profile_id}", "skip": True, "reason": "browser missing"}

    full_env = {**os.environ, "DISPLAY": DISPLAY, **env}
    url = f"file://{HTML}"

    subprocess.run(["pkill", "-f", browser_path], capture_output=True)
    time.sleep(0.3)
    before = webkit_pids()

    proc = subprocess.Popen(
        [browser_path, url],
        env=full_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    time.sleep(5)

    mb_alive = proc.poll() is None
    after = webkit_pids()
    new_webkit = [p for p in after if p not in before]

    stderr = ""
    if proc.poll() is not None:
        _, stderr = proc.communicate(timeout=1)
        stderr = stderr.decode(errors="replace")[:500]

    proc.kill()
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
    subprocess.run(["pkill", "-f", "WebKitWebProcess"], capture_output=True)
    time.sleep(0.3)

    # WebKit process crash = viewTransition yoki render muammosi
    webkit_crashed = bool(new_webkit) and not mb_alive

    return {
        "id": f"{browser_id}_{profile_id}",
        "browser": browser_path,
        "env": profile_id,
        "minibrowser_alive_after_5s": mb_alive,
        "webkit_spawned": new_webkit,
        "likely_crash": webkit_crashed
        or (not mb_alive and proc.returncode not in (0, None, -9, -15)),
        "returncode": proc.returncode,
        "stderr": stderr or None,
    }


def flatpak_test(profile_id: str, env: dict) -> dict:
    env_args = [f"--env={k}={v}" for k, v in {**env, "DISPLAY": DISPLAY}.items()]
    cmd = [
        "flatpak",
        "run",
        *env_args,
        "--command=sh",
        "org.telegram.desktop",
        "-c",
        f"/usr/libexec/webkitgtk-6.0/MiniBrowser file://{HTML}",
    ]
    before = webkit_pids()
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(8)
    mb_alive = proc.poll() is None
    stderr = ""
    if not mb_alive:
        stderr = (proc.stderr.read() if proc.stderr else b"").decode(errors="replace")[:500]
    proc.kill()
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
    after = webkit_pids()
    return {
        "id": f"flatpak_webkit6_{profile_id}",
        "browser": "flatpak org.telegram.desktop webkitgtk-6.0",
        "env": profile_id,
        "minibrowser_alive_after_8s": mb_alive,
        "likely_crash": not mb_alive,
        "stderr": stderr or None,
        "webkit_before": before,
        "webkit_after": after,
    }


def main() -> None:
    results = []
    for bid, bpath in MINIBROWSERS:
        for pid, env in ENV_PROFILES:
            results.append(run_test(bid, bpath, pid, env))

    for pid, env in ENV_PROFILES[:2]:
        results.append(flatpak_test(pid, env))

    nvidia = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
        capture_output=True,
        text=True,
    ).stdout.strip()

    log_path = Path.home() / ".local/share/TelegramDesktop/log.txt"
    log_text = log_path.read_text(errors="replace") if log_path.exists() else ""

    report = {
        "at": datetime.now(UTC).isoformat(),
        "hypothesis_tests": {
            "A_nvidia_dma_buf": "MiniBrowser default crash, dmabuf_off OK => NVIDIA",
            "B_viewtransition": "MiniBrowser auto startViewTransition crash => WebKit bug",
            "C_telegram_integration": "MiniBrowser OK, Telegram Panel Hide => Telegram+WebKit",
        },
        "system": {
            "nvidia": nvidia,
            "webkit": "2.52.3-0ubuntu0.24.04.1",
            "session": os.environ.get("XDG_SESSION_TYPE", "?"),
            "telegram_panel_hide": log_text.count("Panel Hide Requested"),
            "telegram_webfile": log_text.count("WEBFILE_NOT_AVAILABLE"),
        },
        "results": results,
    }

    # Verdict
    crashes = [r for r in results if r.get("likely_crash")]
    mb_ok = [
        r for r in results if r.get("minibrowser_alive_after_5s") and not r.get("likely_crash")
    ]
    if crashes and not mb_ok:
        verdict = "B_or_A: WebKit/NVIDIA — MiniBrowser ham crash"
    elif mb_ok and report["system"]["telegram_panel_hide"] > 0:
        verdict = "C: MiniBrowser OK, Telegram crash — BotFather TMA + WebKit integratsiya (viewTransition navigatsiya)"
    elif not crashes:
        verdict = "INCONCLUSIVE: MiniBrowser crash yoq — viewTransition test yengil yoki Telegram-specific"
    else:
        verdict = "MIXED"

    report["verdict"] = verdict

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nSaqlangan: {OUT}")
    print(f"\nVERDICT: {verdict}")


if __name__ == "__main__":
    main()
