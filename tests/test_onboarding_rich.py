"""Onboarding persona Rich qadam."""

from __future__ import annotations

import re

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.onboarding_rich import (
    build_persona_step_html,
    persona_samples_html,
)
from tgplatform.shared.i18n import load_catalog, seed_translations
from tgplatform.shared.i18n.industry_emojis import industry_icon_id, tg_emoji_html


@pytest_asyncio.fixture(autouse=True)
async def _i18n(session: AsyncSession) -> None:
    await seed_translations(session)
    await load_catalog(session)


def test_tg_emoji_html_uses_custom_id() -> None:
    html = tg_emoji_html("🤖", ui_key="robot")
    assert "tg-emoji" in html
    assert "emoji-id=" in html
    assert "🤖" in html


def test_persona_samples_html_has_custom_emojis() -> None:
    html = persona_samples_html("uz", industry="it_tech")
    assert "Rasmiy" not in html or "Qisqa" in html
    assert html.count("Savol:") >= 1
    assert "tg-emoji" in html
    assert "14" in html or "uslub" in html.lower()


def test_persona_step_from_platform_setup() -> None:
    html = build_persona_step_html(
        "uz",
        industry="it_tech",
        tenant_name="BugVector",
        from_platform_setup=True,
        ready_name="BugVector",
        ready_slug="bugvector",
    )
    assert "●●○○○" in html
    assert "BugVector" in html
    assert "platform setupda" in html.lower() or "platform setup" in html.lower()
    assert "tavsiya" in html.lower()
    assert "tg-emoji" in html
    it_icon = industry_icon_id("it_tech")
    if it_icon:
        assert it_icon in html


def test_persona_step_uses_tg_emoji_not_bare_unicode() -> None:
    html = build_persona_step_html(
        "uz",
        industry="it_tech",
        tenant_name="Test",
        from_platform_setup=False,
    )
    bare = re.sub(r"<tg-emoji[^>]*>.*?</tg-emoji>", "", html)
    assert "🤖" not in bare
    assert "💡" not in bare
    assert "🎩" not in bare
    assert "😊" not in bare
    assert html.count("tg-emoji") >= 6
    assert "<p>" in html
