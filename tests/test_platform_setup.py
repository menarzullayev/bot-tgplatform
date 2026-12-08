"""Platform setup mode — env fallback, bootstrap."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.platform_setup.application.setup_mode import (
    SETUP_PLACEHOLDER_TENANT_ID,
    bootstrap_platform,
    needs_platform_setup,
)


@pytest.mark.asyncio
async def test_needs_setup_empty_db(session: AsyncSession) -> None:
    assert await needs_platform_setup()


@pytest.mark.asyncio
async def test_bootstrap_creates_tenant(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MASTER_BOT_TOKEN", "123456789:AAFakeTokenForTestOnly")
    from tgplatform.shared.config.settings import get_settings

    get_settings.cache_clear()

    async def fake_get_me(self: object) -> object:
        class Me:
            id = 8989776383
            username = "testbot"

        return Me()

    monkeypatch.setattr(
        "tgplatform.modules.platform_setup.application.setup_mode.Bot.get_me",
        fake_get_me,
    )

    tid = await bootstrap_platform(
        owner_telegram_id=1808327630,
        owner_username="root",
        slug="platform",
        name="Platform",
        industry="other",
    )
    assert tid > 0
    assert not await needs_platform_setup()


@pytest.mark.asyncio
async def test_bootstrap_resumes_same_owner(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MASTER_BOT_TOKEN", "123456789:AAFakeTokenForTestOnly")
    from tgplatform.shared.config.settings import get_settings

    get_settings.cache_clear()

    async def fake_get_me(self: object) -> object:
        class Me:
            id = 8989776383
            username = "testbot"

        return Me()

    monkeypatch.setattr(
        "tgplatform.modules.platform_setup.application.setup_mode.Bot.get_me",
        fake_get_me,
    )

    first = await bootstrap_platform(
        owner_telegram_id=1808327630,
        owner_username="root",
        slug="bugvector",
        name="BugVector",
        industry="other",
    )
    second = await bootstrap_platform(
        owner_telegram_id=1808327630,
        owner_username="root",
        slug="bugvector",
        name="BugVector",
        industry="it_tech",
    )
    assert first == second
    assert not await needs_platform_setup()


def test_step_onboarding_html_safe_for_telegram() -> None:
    from tgplatform.shared.i18n.seed import _read_seed_files

    rows = [
        (lang, text)
        for lang, key, text in _read_seed_files()
        if key == "platform_setup.step_onboarding"
    ]
    assert rows
    for lang, text in rows:
        assert "<p>" not in text and "</p>" not in text, lang


@pytest.mark.asyncio
async def test_setup_lang_persisted_for_placeholder_tenant(session: AsyncSession) -> None:
    from tgplatform.modules.platform_setup.application.setup_mode import (
        SETUP_PLACEHOLDER_TENANT_ID,
        ensure_setup_placeholder_tenant,
    )
    from tgplatform.shared.i18n import get_user_lang, set_user_lang

    await ensure_setup_placeholder_tenant(session)
    await set_user_lang(session, SETUP_PLACEHOLDER_TENANT_ID, 1808327630, "uz")
    await session.commit()
    assert await get_user_lang(session, SETUP_PLACEHOLDER_TENANT_ID, 1808327630) == "uz"


def test_setup_placeholder_constant() -> None:
    assert SETUP_PLACEHOLDER_TENANT_ID == 0
