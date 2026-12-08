"""Owner-scoped plaintext backup — DB resetdan keyin tiklash uchun.

``data/linked_accounts/{owner_telegram_id}/``:
  - ``index.json`` — account metadata
  - ``{phone_digits}.session.txt`` yoki ``id{linked_telegram_id}.session.txt``
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

LINKED_ACCOUNTS_DIR = Path("data/linked_accounts")


def phone_digits(phone: str) -> str:
    return re.sub(r"\D", "", phone.strip())


def owner_dir(owner_telegram_id: int) -> Path:
    return LINKED_ACCOUNTS_DIR / str(owner_telegram_id)


def index_path(owner_telegram_id: int) -> Path:
    return owner_dir(owner_telegram_id) / "index.json"


def session_filename(*, phone: str | None, linked_telegram_id: int) -> str:
    if phone and phone_digits(phone):
        return f"{phone_digits(phone)}.session.txt"
    return f"id{linked_telegram_id}.session.txt"


def session_path(owner_telegram_id: int, *, phone: str | None, linked_telegram_id: int) -> Path:
    return owner_dir(owner_telegram_id) / session_filename(
        phone=phone, linked_telegram_id=linked_telegram_id
    )


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def ensure_owner_dir(owner_telegram_id: int) -> Path:
    path = owner_dir(owner_telegram_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_index(owner_telegram_id: int) -> list[dict[str, Any]]:
    path = index_path(owner_telegram_id)
    if not path.is_file():
        return []
    data: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    return data


def save_index(owner_telegram_id: int, entries: list[dict[str, Any]]) -> None:
    ensure_owner_dir(owner_telegram_id)
    index_path(owner_telegram_id).write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def list_owner_accounts(owner_telegram_id: int) -> list[dict[str, Any]]:
    return load_index(owner_telegram_id)


def load_session_string(
    owner_telegram_id: int,
    *,
    phone: str | None = None,
    linked_telegram_id: int | None = None,
) -> str | None:
    """Owner papkasidan session_string o'qish."""
    if linked_telegram_id is not None:
        path = session_path(owner_telegram_id, phone=phone, linked_telegram_id=linked_telegram_id)
        if path.is_file():
            text = path.read_text(encoding="utf-8").strip()
            return text or None
    for row in load_index(owner_telegram_id):
        if (
            linked_telegram_id is not None
            and int(row.get("linked_telegram_id", 0)) != linked_telegram_id
        ):
            continue
        if phone is not None and phone_digits(str(row.get("phone", ""))) != phone_digits(phone):
            continue
        rel = row.get("session_file")
        if not rel:
            continue
        p = owner_dir(owner_telegram_id) / str(rel)
        if p.is_file():
            return p.read_text(encoding="utf-8").strip() or None
    return None


def save_local_account(
    *,
    owner_telegram_id: int,
    linked_telegram_id: int,
    session_string: str,
    phone: str | None = None,
    phone_masked: str | None = None,
    username: str | None = None,
    first_name: str | None = None,
    label: str | None = None,
    link_method: str = "qr",
    is_premium: bool = False,
    media_chat_id: int | None = None,
    media_chat_username: str | None = None,
) -> Path:
    """Plaintext session + owner index.json yangilash."""
    ensure_owner_dir(owner_telegram_id)
    fname = session_filename(phone=phone, linked_telegram_id=linked_telegram_id)
    path = owner_dir(owner_telegram_id) / fname
    path.write_text(session_string.strip() + "\n", encoding="utf-8")

    entries = load_index(owner_telegram_id)
    updated = False
    for row in entries:
        if int(row.get("linked_telegram_id", 0)) == linked_telegram_id:
            row.update(
                {
                    "phone": phone,
                    "phone_masked": phone_masked,
                    "username": username,
                    "first_name": first_name,
                    "label": label,
                    "session_file": fname,
                    "link_method": link_method,
                    "is_premium": is_premium,
                    "media_chat_id": media_chat_id,
                    "media_chat_username": media_chat_username,
                    "updated_at": _now_iso(),
                }
            )
            updated = True
            break
    if not updated:
        entries.append(
            {
                "linked_telegram_id": linked_telegram_id,
                "phone": phone,
                "phone_masked": phone_masked,
                "username": username,
                "first_name": first_name,
                "label": label,
                "session_file": fname,
                "link_method": link_method,
                "is_premium": is_premium,
                "media_chat_id": media_chat_id,
                "media_chat_username": media_chat_username,
                "updated_at": _now_iso(),
            }
        )
    save_index(owner_telegram_id, entries)
    return path


def remove_local_account(owner_telegram_id: int, linked_telegram_id: int) -> None:
    """Account o'chirilganda papkadan ham olib tashlash."""
    entries = load_index(owner_telegram_id)
    kept: list[dict[str, Any]] = []
    for row in entries:
        if int(row.get("linked_telegram_id", 0)) == linked_telegram_id:
            rel = row.get("session_file")
            if rel:
                p = owner_dir(owner_telegram_id) / str(rel)
                p.unlink(missing_ok=True)
            continue
        kept.append(row)
    if kept:
        save_index(owner_telegram_id, kept)
    else:
        index_path(owner_telegram_id).unlink(missing_ok=True)


def list_all_owners() -> list[int]:
    """data/linked_accounts/ ostidagi barcha owner id lar."""
    if not LINKED_ACCOUNTS_DIR.is_dir():
        return []
    out: list[int] = []
    for p in LINKED_ACCOUNTS_DIR.iterdir():
        if p.is_dir() and p.name.isdigit() and (p / "index.json").is_file():
            out.append(int(p.name))
    return sorted(out)
