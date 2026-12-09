"""Modul yorliqlari."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.i18n import load_catalog, seed_translations
from tgplatform.shared.i18n.module_labels import (
    format_module_labels_html,
    format_module_labels_plain,
)


@pytest.fixture
async def translations(session: AsyncSession) -> None:
    """Seed and load the catalog here: the labels must not depend on another test loading it."""
    await seed_translations(session)
    await load_catalog(session)


async def test_module_labels_plain(translations: None) -> None:
    text = format_module_labels_plain(("ai", "crm", "inbox"), "uz")
    assert "AI yordamchi" in text
    assert "Kiruvchi xabarlar" in text
    assert "ai," not in text


async def test_module_labels_html_grouped(translations: None) -> None:
    html = format_module_labels_html(("ai", "crm", "billing", "settings", "inbox"), "uz")
    assert "Asosiy" in html
    assert "Qo'shimcha" in html
    assert "Kiruvchi" in html
