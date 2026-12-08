"""Seed: i18n/seed/*.json (core tillar) → DB Translation (global, idempotent upsert).

JSON fayllar git'da (versiyalanadi); DB'ga upsert qilinadi — qayta ishlatish xavfsiz.
Yangi til = yangi JSON yoki AI-tarjima → DB'ga insert (dinamik).
"""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.i18n.models import GLOBAL_TENANT_ID, Translation

_SEED_DIR = Path(__file__).parent / "seed"


class _TranslationRepo(BaseRepository[Translation]):
    model = Translation
    tenant_scoped = False


def _read_seed_files() -> list[tuple[str, str, str]]:
    """Sinxron o'qish (startup, hot-path emas) → (lang, key, text) ro'yxati."""
    rows: list[tuple[str, str, str]] = []
    for path in sorted(_SEED_DIR.glob("*.json")):
        lang = path.stem
        data: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
        for key, text in data.items():
            rows.append((lang, key, text))
    return rows


async def seed_translations(session: AsyncSession) -> int:
    repo = _TranslationRepo(session)
    rows = _read_seed_files()
    for lang, key, text in rows:
        await repo.upsert(
            {"tenant_id": GLOBAL_TENANT_ID, "key": key, "lang": lang, "text": text},
            index_elements=["tenant_id", "key", "lang"],
            update_cols=["text"],
        )
    return len(rows)
