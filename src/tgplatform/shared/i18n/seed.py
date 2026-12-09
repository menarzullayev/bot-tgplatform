"""Seed: i18n/locales/<lang>/*.ftl (Fluent, 0008.37) → DB Translation (global, idempotent upsert).

Platform default texts live in the Fluent files; each message id is the translation key
with ``-`` read back as ``.``. Tenant-edited texts stay in the database as data.
Placeholders are kept as ``{name}``, the same text the database has always stored.
"""

from __future__ import annotations

import re
from pathlib import Path

from fluent.runtime import FluentBundle, FluentResource, resolver
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.i18n.models import GLOBAL_TENANT_ID, Translation

# fluent.runtime 0.4.0 renders arguments over 2500 characters as an error: lift the limit (0007.16).
resolver.MAX_PART_LENGTH = 1_000_000

_LOCALES_DIR = Path(__file__).parent / "locales"
_MESSAGE_ID = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*) =", re.MULTILINE)
_VARIABLE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")


class _TranslationRepo(BaseRepository[Translation]):
    model = Translation
    tenant_scoped = False


def _read_locale_file(lang: str, text: str) -> list[tuple[str, str, str]]:
    """Formats every message with its placeholders echoed back as ``{name}``."""
    bundle = FluentBundle([lang], use_isolating=False)
    bundle.add_resource(FluentResource(text))
    args = {name: "{" + name + "}" for name in _VARIABLE.findall(text)}
    rows: list[tuple[str, str, str]] = []
    for match in _MESSAGE_ID.finditer(text):
        msg_id = match.group(1)
        pattern = bundle.get_message(msg_id).value
        if pattern is None:
            raise ValueError(f"fluent {lang}/{msg_id}: message has no value")
        value, errors = bundle.format_pattern(pattern, args)
        if errors:
            raise ValueError(f"fluent {lang}/{msg_id}: {errors}")
        rows.append((lang, msg_id.replace("-", "."), str(value)))
    return rows


def _read_seed_files() -> list[tuple[str, str, str]]:
    """Sinxron o'qish (startup, hot-path emas) → (lang, key, text) ro'yxati."""
    rows: list[tuple[str, str, str]] = []
    for lang_dir in sorted(p for p in _LOCALES_DIR.iterdir() if p.is_dir()):
        for path in sorted(lang_dir.glob("*.ftl")):
            rows.extend(_read_locale_file(lang_dir.name, path.read_text(encoding="utf-8")))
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
