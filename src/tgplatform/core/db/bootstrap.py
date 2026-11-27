"""Schema-only DB tayyorlash — tenant/bot ma'lumotlari yaratilmaydi."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

_log = logging.getLogger(__name__)


def _project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "alembic.ini").is_file():
            return parent
    raise RuntimeError("alembic.ini topilmadi — loyiha ildizidan ishga tushiring")


def ensure_schema(*, quiet: bool = False) -> None:
    """``alembic upgrade head`` — SQLite fayl yo'q bo'lsa yaratiladi, faqat jadvallar."""
    root = _project_root()
    proc = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=root,
        capture_output=quiet,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"alembic upgrade head failed (exit {proc.returncode}): {detail}")
    if not quiet:
        _log.info("DB schema tayyor (alembic upgrade head)")
