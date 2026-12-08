"""Bayroq custom emoji seed — FlagsEmoji / FlagsEmoji2024 A/B variantlari."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

_SEED_DIR = Path(__file__).parent / "seed" / "emoji_flags"
DEFAULT_PACK = "FlagsEmoji"
AB_VARIANTS = ("FlagsEmoji", "FlagsEmoji2024")

# Til kod → ISO (til tanlash tugmalari uchun)
LANG_FLAG_ISO: dict[str, str] = {
    "uz": "UZ",
    "ru": "RU",
    "en": "GB",
    "tg": "TJ",
}


def pick_flag_pack(*, subject_id: int, ab_bucket: str | None = None) -> str:
    """A/B: foydalanuvchi/tenant ID bo'yicha pack tanlash (barqaror hash)."""
    if ab_bucket in AB_VARIANTS:
        return ab_bucket
    return AB_VARIANTS[subject_id % len(AB_VARIANTS)]


@lru_cache(maxsize=4)
def _load_pack_file(pack_key: str) -> dict[str, Any]:
    path = _SEED_DIR / f"{pack_key}.json"
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def load_manifest() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((_SEED_DIR / "manifest.json").read_text(encoding="utf-8"))
    return data


def flag_icon_id(
    *,
    pack_key: str = DEFAULT_PACK,
    iso: str | None = None,
    alt: str | None = None,
) -> str | None:
    """ISO (UZ) yoki flag emoji alt (🇺🇿) bo'yicha icon_custom_emoji_id."""
    data = _load_pack_file(pack_key)
    iso_u = iso.upper() if iso else None
    for row in data.get("flags", []):
        if alt is not None and row.get("alt") == alt:
            return str(row["icon_custom_emoji_id"])
        if iso_u and row.get("iso3166_1_alpha2") == iso_u:
            return str(row["icon_custom_emoji_id"])
    return None


SEARCH_ICON_ALT = "🔎"

# Bayroq packlarida bo'lmagan UI iconlar (Bot API tasdiqlangan).
UI_ICON_CUSTOM_EMOJI: dict[str, str] = {
    "search": "5188311512791393083",
    # Setup wizard (ixtiyoriy — yo'q bo'lsa tugma matnidagi Unicode ishlaydi).
    "check": "5285639790108498791",
    "user": "5289563640609179081",
}


def lang_flag_icon_id(lang: str, *, pack_key: str = DEFAULT_PACK) -> str | None:
    iso = LANG_FLAG_ISO.get(lang)
    return flag_icon_id(pack_key=pack_key, iso=iso) if iso else None


def search_flag_icon_id(*, pack_key: str = DEFAULT_PACK) -> str | None:
    return flag_icon_id(pack_key=pack_key, alt=SEARCH_ICON_ALT) or UI_ICON_CUSTOM_EMOJI.get(
        "search"
    )
