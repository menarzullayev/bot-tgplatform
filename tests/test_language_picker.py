"""Til tanlash Rich picker — draft, qatorlar, inline search."""

from __future__ import annotations

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.keyboards.language import (
    build_language_keyboard,
    resolve_auto_lang,
)
from tgplatform.presentation.bot.language_picker import build_language_picker_html
from tgplatform.shared.i18n import load_catalog, seed_translations


@pytest_asyncio.fixture(autouse=True)
async def _i18n_catalog(session: AsyncSession) -> None:
    await seed_translations(session)
    await load_catalog(session)


def test_lines_detected_first_bold_only() -> None:
    html = build_language_picker_html(subject_id=1808327630, telegram_lang="en")
    assert "<h2>" not in html
    assert "<ul>" not in html
    assert html.count("<p>") == 4
    assert "<b>Choose your language:</b>" in html
    assert "<b>Tilni tanlang:</b>" not in html
    assert html.index("<b>Choose your language:</b>") < html.index("Tilni tanlang:")
    assert "Забонро интихоб кунед:" in html


def test_search_button_uses_inline_query() -> None:
    kb = build_language_keyboard("en", subject_id=1, telegram_lang="en")
    search = kb.inline_keyboard[-1][0]
    assert search.switch_inline_query_current_chat == "lang "


def test_detected_lang_button_first() -> None:
    kb = build_language_keyboard("en", subject_id=1, telegram_lang="en")
    assert kb.inline_keyboard[0][0].callback_data == "lang:set:en"
    assert kb.inline_keyboard[0][0].style == "primary"


def test_resolve_auto_lang_from_locale() -> None:
    assert resolve_auto_lang("en-US") == "en"
    assert resolve_auto_lang("de") == "en"
