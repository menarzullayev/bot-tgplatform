"""Lokal multi-userbot sessionlar — shifrlanmagan plaintext (dev).

``data/userbots/``:
  - ``index.json`` — ro'yxat (telefon, telegram_id, session fayl)
  - ``{phone_digits}.session.txt`` — Pyrogram session_string (bir qator)
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

USERBOTS_DIR = Path("data/userbots")
INDEX_FILE = USERBOTS_DIR / "index.json"


def phone_digits(phone: str) -> str:
    return re.sub(r"\D", "", phone.strip())


def session_path(phone: str) -> Path:
    return USERBOTS_DIR / f"{phone_digits(phone)}.session.txt"


def login_state_path(phone: str) -> Path:
    return USERBOTS_DIR / f"_login_{phone_digits(phone)}.json"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def ensure_dir() -> None:
    USERBOTS_DIR.mkdir(parents=True, exist_ok=True)


def load_index() -> list[dict[str, Any]]:
    ensure_dir()
    if not INDEX_FILE.is_file():
        return []
    data: list[dict[str, Any]] = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    return data


def save_index(entries: list[dict[str, Any]]) -> None:
    ensure_dir()
    INDEX_FILE.write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def list_accounts() -> list[dict[str, Any]]:
    return load_index()


def get_account(phone: str) -> dict[str, Any] | None:
    digits = phone_digits(phone)
    for row in load_index():
        if phone_digits(str(row.get("phone", ""))) == digits:
            return row
    return None


def load_session_string(phone: str) -> str | None:
    """Telefon bo'yicha plaintext session_string."""
    path = session_path(phone)
    if path.is_file():
        text = path.read_text(encoding="utf-8").strip()
        return text or None
    row = get_account(phone)
    if row is None:
        return None
    rel = row.get("session_file")
    if not rel:
        return None
    p = USERBOTS_DIR / str(rel)
    if not p.is_file():
        return None
    return p.read_text(encoding="utf-8").strip() or None


def load_first_session() -> tuple[str, dict[str, Any]] | None:
    for row in load_index():
        phone = str(row.get("phone", ""))
        ss = load_session_string(phone)
        if ss:
            return ss, row
    return None


def save_session(
    *,
    phone: str,
    session_string: str,
    telegram_id: int,
    username: str | None = None,
    first_name: str | None = None,
    tenant_slug: str | None = None,
) -> Path:
    """Plaintext session + index yangilash."""
    ensure_dir()
    path = session_path(phone)
    path.write_text(session_string.strip() + "\n", encoding="utf-8")

    rel = path.name
    entries = load_index()
    digits = phone_digits(phone)
    updated = False
    for row in entries:
        if phone_digits(str(row.get("phone", ""))) == digits:
            row.update(
                {
                    "phone": phone.strip(),
                    "telegram_id": telegram_id,
                    "username": username,
                    "first_name": first_name,
                    "tenant_slug": tenant_slug,
                    "session_file": rel,
                    "updated_at": _now_iso(),
                }
            )
            updated = True
            break
    if not updated:
        entries.append(
            {
                "phone": phone.strip(),
                "telegram_id": telegram_id,
                "username": username,
                "first_name": first_name,
                "tenant_slug": tenant_slug,
                "session_file": rel,
                "updated_at": _now_iso(),
            }
        )
    save_index(entries)
    return path


def write_login_state(phone: str, *, phone_code_hash: str) -> None:
    ensure_dir()
    login_state_path(phone).write_text(
        json.dumps({"phone": phone.strip(), "hash": phone_code_hash}, ensure_ascii=False),
        encoding="utf-8",
    )


def read_login_state(phone: str) -> dict[str, str] | None:
    path = login_state_path(phone)
    if not path.is_file():
        return None
    data: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    return data


def clear_login_state(phone: str) -> None:
    login_state_path(phone).unlink(missing_ok=True)
