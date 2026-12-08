"""Platform setup keyboard — styled owner tugma."""

from __future__ import annotations

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.keyboards.platform_setup import build_slug_kb
from tgplatform.shared.i18n import load_catalog, seed_translations


@pytest_asyncio.fixture(autouse=True)
async def _i18n(session: AsyncSession) -> None:
    await seed_translations(session)
    await load_catalog(session)


def test_slug_default_primary() -> None:
    kb = build_slug_kb("uz")
    btn = kb.inline_keyboard[0][0]
    assert btn.style == "primary"
    assert "tayyor" in btn.text.lower()
    assert "default" not in btn.text.lower()
