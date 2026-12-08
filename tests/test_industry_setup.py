"""Industry emoji seed va setup klaviaturalar."""

from __future__ import annotations

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.keyboards.industry import (
    POPULAR_INDUSTRIES,
    build_industry_confirm_kb,
    build_setup_industry_kb,
)
from tgplatform.shared.i18n import load_catalog, seed_translations
from tgplatform.shared.i18n.industry_emojis import (
    emoji_icon_id,
    industry_icon_id,
    load_emoji_catalog,
    load_industry_emoji_manifest,
    load_manifest,
)
from tgplatform.shared.templates import INDUSTRIES, IndustryCode


@pytest_asyncio.fixture(autouse=True)
async def _i18n(session: AsyncSession) -> None:
    await seed_translations(session)
    await load_catalog(session)


def test_restricted_emoji_manifest() -> None:
    m = load_manifest()
    pack = m["packs"]["RestrictedEmoji"]
    assert pack["count"] >= 900
    assert pack["url"] == "https://t.me/addemoji/RestrictedEmoji"


def test_restricted_emoji_catalog_size() -> None:
    cat = load_emoji_catalog()
    assert cat["sticker_type"] == "custom_emoji"
    assert cat["count"] == len(cat["emojis"])
    assert cat["unique_alts"] >= 990


def test_emoji_icon_id_by_alt() -> None:
    assert emoji_icon_id("🔥") == "5420315771991497307"
    assert emoji_icon_id("🍔") == "5372998546788194447"


def test_industry_mapping_resolves_from_catalog() -> None:
    mapping = load_industry_emoji_manifest()["industries"]
    assert set(mapping) == {c.value for c in INDUSTRIES}
    for code in INDUSTRIES:
        assert industry_icon_id(code), f"missing resolved id for {code.value}"


def test_popular_industry_count() -> None:
    assert len(POPULAR_INDUSTRIES) == 6


def test_setup_kb_compact_has_more_button() -> None:
    kb = build_setup_industry_kb(
        "uz",
        callback_prefix="setup:ind:",
        expanded=False,
        more_callback="setup:ind:__more__",
    )
    callbacks = [b.callback_data or "" for row in kb.inline_keyboard for b in row]
    assert "setup:ind:__more__" in callbacks
    assert sum(1 for c in callbacks if c.startswith("setup:ind:") and "__" not in c) == 6


def test_setup_kb_expanded_has_back() -> None:
    kb = build_setup_industry_kb(
        "uz",
        callback_prefix="setup:ind:",
        expanded=True,
        back_callback="setup:ind:__back__",
    )
    callbacks = [b.callback_data or "" for row in kb.inline_keyboard for b in row]
    assert "setup:ind:__back__" in callbacks
    industry_callbacks = [
        c for c in callbacks if c.startswith("setup:ind:") and "__" not in (c or "")
    ]
    assert len(industry_callbacks) == len(INDUSTRIES)


def test_industry_buttons_use_custom_emoji() -> None:
    kb = build_setup_industry_kb("uz", callback_prefix="x:", expanded=False)
    industry_btns = [
        b
        for row in kb.inline_keyboard
        for b in row
        if b.callback_data and b.callback_data.startswith("x:") and "__" not in b.callback_data
    ]
    assert industry_btns
    assert all(b.icon_custom_emoji_id for b in industry_btns)


def test_confirm_kb_primary() -> None:
    kb = build_industry_confirm_kb(
        "uz",
        confirm_callback="setup:ind:__confirm__",
        back_callback="setup:ind:__back__",
    )
    confirm = kb.inline_keyboard[0][0]
    assert confirm.style == "primary"
    assert confirm.icon_custom_emoji_id


def test_persona_kb_recommends_it_tech_concise() -> None:
    from tgplatform.presentation.bot.keyboards.wizard import PERSONA_PAGE_SIZE, build_persona_kb

    kb = build_persona_kb("uz", industry=IndustryCode.IT_TECH)
    primary = [b for row in kb.inline_keyboard for b in row if b.style == "primary"]
    assert len(primary) == 1
    assert primary[0].callback_data == "onb:persona:concise"
    assert primary[0].icon_custom_emoji_id
    assert "😊" not in (primary[0].text or "")
    tone_btns = [
        b
        for row in kb.inline_keyboard
        for b in row
        if (b.callback_data or "").startswith("onb:persona:")
        and not (b.callback_data or "").startswith("onb:persona_page:")
    ]
    assert len(tone_btns) == PERSONA_PAGE_SIZE
    assert all(b.icon_custom_emoji_id for b in tone_btns)
    nav_btns = [
        b
        for row in kb.inline_keyboard
        for b in row
        if (b.callback_data or "").startswith("onb:persona_page:")
    ]
    assert nav_btns
    assert all(b.icon_custom_emoji_id for b in nav_btns)
    assert "onb:change:setup" in [b.callback_data or "" for row in kb.inline_keyboard for b in row]


def test_restaurant_icon_from_restricted_pack() -> None:
    assert industry_icon_id(IndustryCode.RESTAURANT) == "5372998546788194447"
