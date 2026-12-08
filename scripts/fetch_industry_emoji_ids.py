#!/usr/bin/env python3
"""RestrictedEmoji to'liq katalogini Bot API orqali eksport qilish."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aiogram import Bot

from tgplatform.shared.i18n.industry_emojis import (
    DEFAULT_INDUSTRY_EMOJI_PACK,
    emoji_icon_id,
    industry_icon_id,
    industry_ui_icon_id,
    load_industry_emoji_manifest,
)
from tgplatform.shared.templates import INDUSTRIES

SEED_DIR = ROOT / "src/tgplatform/shared/i18n/seed/industry_emojis"
CATALOG_PATH = SEED_DIR / "RestrictedEmoji.json"
MANIFEST_PATH = SEED_DIR / "manifest.json"


def _load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())


async def export_catalog(bot: Bot, pack: str) -> dict:
    ss = await bot.get_sticker_set(pack)
    rows = []
    seen: dict[str, str] = {}
    dupes: dict[str, list[str]] = {}
    for i, st in enumerate(ss.stickers, 1):
        alt = st.emoji
        cid = str(st.custom_emoji_id) if st.custom_emoji_id else None
        if not cid:
            continue
        rows.append(
            {
                "index": i,
                "alt": alt,
                "icon_custom_emoji_id": cid,
                "animated": bool(st.is_animated),
                "is_video": bool(getattr(st, "is_video", False)),
            }
        )
        if alt in seen and seen[alt] != cid:
            dupes.setdefault(alt, [seen[alt]]).append(cid)
        else:
            seen.setdefault(alt, cid)

    return {
        "pack_key": pack,
        "short_name": ss.name,
        "title": ss.title,
        "url": f"https://t.me/addemoji/{pack}",
        "label": ss.title,
        "sticker_type": getattr(ss, "sticker_type", None),
        "exported_at": datetime.now(UTC).isoformat(),
        "count": len(rows),
        "unique_alts": len(seen),
        "duplicate_alts": dupes,
        "emojis": rows,
    }


def _refresh_manifest(catalog: dict) -> None:
    manifest = {
        "version": 1,
        "description": "Telegram animated custom emoji — RestrictedEmoji to'liq katalog + industry/UI mapping",
        "default_pack": DEFAULT_INDUSTRY_EMOJI_PACK,
        "packs": {
            DEFAULT_INDUSTRY_EMOJI_PACK: {
                "file": "RestrictedEmoji.json",
                "short_name": catalog["short_name"],
                "title": catalog["title"],
                "url": catalog["url"],
                "count": catalog["count"],
                "unique_alts": catalog["unique_alts"],
                "duplicate_alts": len(catalog["duplicate_alts"]),
            }
        },
        "mapping_file": "IndustryEmoji.json",
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _validate_mappings() -> None:
    mapping = load_industry_emoji_manifest()
    missing: list[str] = []
    for code in INDUSTRIES:
        if not industry_icon_id(code):
            alt = mapping.get("industries", {}).get(code.value)
            missing.append(f"{code.value} ({alt})")
    for key in ("more", "confirm", "back"):
        if not industry_ui_icon_id(key):
            missing.append(f"ui:{key}")
    if missing:
        print("WARN: mapping without catalog ID:", ", ".join(missing), file=sys.stderr)


async def main() -> None:
    _load_env()
    token = os.environ.get("MASTER_BOT_TOKEN", "").strip()
    if not token:
        print("MASTER_BOT_TOKEN kerak", file=sys.stderr)
        sys.exit(1)

    bot = Bot(token=token)
    try:
        catalog = await export_catalog(bot, DEFAULT_INDUSTRY_EMOJI_PACK)
    finally:
        await bot.session.close()

    CATALOG_PATH.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _refresh_manifest(catalog)

    # LRU cache tozalash (validate yangi fayl bilan)
    from tgplatform.shared.i18n import industry_emojis as mod

    mod.load_emoji_catalog.cache_clear()
    mod._alt_index.cache_clear()
    mod.load_industry_emoji_manifest.cache_clear()
    mod.load_manifest.cache_clear()

    _validate_mappings()
    sample = emoji_icon_id("🔥")
    print(
        f"Wrote {CATALOG_PATH.name}: {catalog['count']} stickers, "
        f"{catalog['unique_alts']} unique alts (e.g. 🔥 → {sample})"
    )


if __name__ == "__main__":
    asyncio.run(main())
