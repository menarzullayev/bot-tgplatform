"""ROOT admin tekshiruvi — session token faqat shu foydalanuvchilarga ochiq."""

from __future__ import annotations

from functools import lru_cache

from tgplatform.shared.config import get_settings


@lru_cache
def root_telegram_ids() -> frozenset[int]:
    raw = get_settings().root_telegram_ids.strip()
    if not raw:
        return frozenset()
    out: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            out.add(int(part))
    return frozenset(out)


def is_root_admin(telegram_id: int) -> bool:
    return telegram_id in root_telegram_ids()
