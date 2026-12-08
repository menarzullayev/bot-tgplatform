"""Fluent seed (0008.37): the .ftl files reproduce the pre-migration JSON seed exactly.

Exception: wizard.persona_recommend_hint was removed. No code reads it (the live hint is
wizard.persona_recommend_text), and its uz text used other placeholders than ru/en,
which fluent-check rejects. It stays in the database as an orphan row from older seeds.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from tgplatform.shared.i18n.seed import _LOCALES_DIR, _read_locale_file, _read_seed_files

GOLDEN_DIR = Path(__file__).parent / "fixtures" / "seed_golden"
LANGS = ("uz", "ru", "en", "tg")
PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")


def _golden() -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for lang in LANGS:
        data: dict[str, str] = json.loads((GOLDEN_DIR / f"{lang}.json").read_text(encoding="utf-8"))
        for key, text in data.items():
            out[(lang, key)] = text
    return out


def test_fluent_seed_equals_pre_migration_json() -> None:
    rows = {(lang, key): text for lang, key, text in _read_seed_files()}
    assert rows == _golden()


def test_every_locale_has_the_same_keys_and_placeholders() -> None:
    rows = {(lang, key): text for lang, key, text in _read_seed_files()}
    for key in sorted({k for _, k in rows}):
        for lang in ("uz", "ru", "en"):
            assert (lang, key) in rows, f"{key} missing in {lang}"
        variables = {
            lang: sorted(PLACEHOLDER.findall(rows[(lang, key)])) for lang in ("uz", "ru", "en")
        }
        assert variables["uz"] == variables["ru"] == variables["en"], key


def test_locale_files_exist_for_every_language() -> None:
    for lang in LANGS:
        assert list((_LOCALES_DIR / lang).glob("*.ftl")), lang


def test_unknown_fluent_function_is_rejected() -> None:
    with pytest.raises(ValueError, match="fluent uz/broken"):
        _read_locale_file("uz", "broken = { NOPE() }\n")
