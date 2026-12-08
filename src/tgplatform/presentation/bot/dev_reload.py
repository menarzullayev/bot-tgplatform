"""Dev rejimida kod o'zgarganda bot process'ini avtomatik qayta ishga tushirish."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from tgplatform.shared.config import get_settings

_log = logging.getLogger(__name__)

__all__ = ["maybe_run_with_reload", "uvicorn_reload_enabled"]


def _watch_root() -> Path:
    return Path(__file__).resolve().parents[2]


def uvicorn_reload_enabled() -> bool:
    s = get_settings()
    return s.env == "dev" and s.bot_dev_reload


def maybe_run_with_reload(run: Callable[[], None]) -> None:
    """``ENV=dev`` + ``BOT_DEV_RELOAD`` bo'lsa ``src/tgplatform`` o'zgarishida restart."""
    if not uvicorn_reload_enabled():
        run()
        return

    from watchfiles import run_process

    root = _watch_root()
    _log.info("Dev auto-reload yoqilgan — %s kuzatilmoqda", root)
    run_process(str(root), target=run)
