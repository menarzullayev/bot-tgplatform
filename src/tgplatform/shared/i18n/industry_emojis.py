"""Animated custom emoji seed — RestrictedEmoji katalog + industry/UI lookup."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from tgplatform.shared.templates import DEFAULT_INDUSTRY, IndustryCode

__all__ = [
    "DEFAULT_INDUSTRY_EMOJI_PACK",
    "emoji_icon_id",
    "industry_emoji_alt",
    "industry_icon_id",
    "industry_ui_icon_id",
    "load_emoji_catalog",
    "load_industry_emoji_manifest",
    "load_manifest",
    "tg_emoji_html",
    "ui_emoji_alt",
]

_SEED_DIR = Path(__file__).parent / "seed" / "industry_emojis"
_CATALOG_PATH = _SEED_DIR / "RestrictedEmoji.json"
_MAP_PATH = _SEED_DIR / "IndustryEmoji.json"
_MANIFEST_PATH = _SEED_DIR / "manifest.json"
DEFAULT_INDUSTRY_EMOJI_PACK = "RestrictedEmoji"


@lru_cache(maxsize=1)
def load_manifest() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def load_emoji_catalog(*, pack_key: str = DEFAULT_INDUSTRY_EMOJI_PACK) -> dict[str, Any]:
    """To'liq emoji katalog (997 ta RestrictedEmoji)."""
    manifest = load_manifest()
    pack = manifest.get("packs", {}).get(pack_key, {})
    filename = pack.get("file") or f"{pack_key}.json"
    data: dict[str, Any] = json.loads((_SEED_DIR / filename).read_text(encoding="utf-8"))
    return data


@lru_cache(maxsize=1)
def _alt_index(*, pack_key: str = DEFAULT_INDUSTRY_EMOJI_PACK) -> dict[str, str]:
    """Alt → icon_custom_emoji_id (takroriy alt uchun birinchi sticker)."""
    idx: dict[str, str] = {}
    for row in load_emoji_catalog(pack_key=pack_key).get("emojis", []):
        alt = str(row.get("alt") or "")
        cid = row.get("icon_custom_emoji_id")
        if alt and cid and alt not in idx:
            idx[alt] = str(cid)
    return idx


@lru_cache(maxsize=1)
def load_industry_emoji_manifest() -> dict[str, Any]:
    """Industry/UI alt mapping."""
    data: dict[str, Any] = json.loads(_MAP_PATH.read_text(encoding="utf-8"))
    return data


def emoji_icon_id(alt: str, *, pack_key: str = DEFAULT_INDUSTRY_EMOJI_PACK) -> str | None:
    """Unicode alt bo'yicha icon_custom_emoji_id (RestrictedEmoji katalog)."""
    return _alt_index(pack_key=pack_key).get(alt)


def industry_icon_id(code: IndustryCode | str) -> str | None:
    """Industry kodi → animated custom emoji ID."""
    raw = code.value if isinstance(code, IndustryCode) else str(code)
    mapping = load_industry_emoji_manifest().get("industries", {})
    alt = mapping.get(raw) or mapping.get(DEFAULT_INDUSTRY.value)
    if not alt:
        return None
    return emoji_icon_id(str(alt))


def industry_ui_icon_id(key: str) -> str | None:
    """Setup wizard UI: more, back, confirm."""
    ui = load_industry_emoji_manifest().get("ui", {})
    entry = ui.get(key)
    if entry is None:
        return None
    if isinstance(entry, dict):
        override = entry.get("icon_custom_emoji_id")
        if override:
            return str(override)
        alt = entry.get("alt")
        return emoji_icon_id(str(alt)) if alt else None
    return emoji_icon_id(str(entry))


def industry_emoji_alt(code: IndustryCode | str) -> str:
    """Industry kodi → Unicode fallback (tg-emoji tag ichida)."""
    raw = code.value if isinstance(code, IndustryCode) else str(code)
    mapping = load_industry_emoji_manifest().get("industries", {})
    return str(mapping.get(raw) or mapping.get(DEFAULT_INDUSTRY.value) or "📫")


def ui_emoji_alt(key: str) -> str:
    """UI mapping kaliti → Unicode alt (tg-emoji tag ichida)."""
    entry = load_industry_emoji_manifest().get("ui", {}).get(key)
    if isinstance(entry, dict):
        return str(entry.get("alt") or "")
    return str(entry or "")


def tg_emoji_html(
    alt: str,
    *,
    icon_id: str | None = None,
    ui_key: str | None = None,
    pack_key: str = DEFAULT_INDUSTRY_EMOJI_PACK,
) -> str:
    """Rich Message HTML: animated custom emoji (<tg-emoji>)."""
    cid = icon_id
    if cid is None and ui_key:
        cid = industry_ui_icon_id(ui_key)
    if cid is None:
        cid = emoji_icon_id(alt, pack_key=pack_key)
    if cid:
        return f'<tg-emoji emoji-id="{cid}">{alt}</tg-emoji>'
    return alt
