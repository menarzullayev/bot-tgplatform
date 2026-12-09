"""i18n katalog - DB'dan xotiraga yuklanadigan tarjima keshi + t() lookup.

Fallback zanjiri: tenant override -> global lang -> global DEFAULT_LANG -> kalit.
Har xabarda DB so'rovi yo'q (start/o'zgarishda yuklanadi).
"""

from __future__ import annotations

from dataclasses import dataclass

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.i18n.models import GLOBAL_TENANT_ID, Translation

DEFAULT_LANG = "en"

#: Boshlang'ich core tillar (qolgani dinamik qo'shiladi).
CORE_LANGS = ("uz", "ru", "en", "tg")

#: O'ngdan-chapga tillar (kelajak: RTL layout/format).
RTL_LANGS = frozenset({"ar", "fa", "he", "ur", "ps", "sd"})


@dataclass(frozen=True, slots=True)
class LangInfo:
    code: str
    native: str
    flag: str


#: Til ko'rsatish ma'lumoti (picker uchun). native nomlar atayin o'z yozuvida.
LANG_INFO: dict[str, LangInfo] = {
    "uz": LangInfo("uz", "O'zbekcha", "🇺🇿"),
    "ru": LangInfo("ru", "Русский", "🇷🇺"),
    "en": LangInfo("en", "English", "🇬🇧"),
    "tg": LangInfo("tg", "Тоҷикӣ", "🇹🇯"),
}


def is_rtl(lang: str) -> bool:
    return lang in RTL_LANGS


class Catalog:
    """Tarjima keshi. load() DB'dan to'ldiradi; t() lookup qiladi."""

    def __init__(self) -> None:
        self._global: dict[str, dict[str, str]] = {}
        self._override: dict[tuple[int, str], dict[str, str]] = {}

    async def load(self, session: AsyncSession) -> int:
        self._global.clear()
        self._override.clear()
        rows = (await session.execute(sa.select(Translation))).scalars().all()
        for r in rows:
            if r.tenant_id == GLOBAL_TENANT_ID:
                self._global.setdefault(r.lang, {})[r.key] = r.text
            else:
                self._override.setdefault((r.tenant_id, r.lang), {})[r.key] = r.text
        return len(rows)

    def available_langs(self) -> list[str]:
        return sorted(self._global.keys())

    def t(self, key: str, lang: str, *, tenant_id: int = GLOBAL_TENANT_ID, **params: object) -> str:
        text = (
            self._override.get((tenant_id, lang), {}).get(key)
            or self._global.get(lang, {}).get(key)
            or self._global.get(DEFAULT_LANG, {}).get(key)
            or key
        )
        if params:
            try:
                return text.format(**params)
            except KeyError, IndexError, ValueError:
                return text
        return text


#: Jarayon-darajadagi yagona katalog.
_catalog = Catalog()


async def load_catalog(session: AsyncSession) -> int:
    return await _catalog.load(session)


def t(key: str, lang: str, *, tenant_id: int = GLOBAL_TENANT_ID, **params: object) -> str:
    return _catalog.t(key, lang, tenant_id=tenant_id, **params)


def reset_catalog() -> None:
    """Empties the process-wide catalog (test isolation: no translations leak between tests)."""
    global _catalog
    _catalog = Catalog()


def available_langs() -> list[str]:
    return _catalog.available_langs()
