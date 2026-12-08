"""Platform setup Rich — progress va HTML."""

from __future__ import annotations

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.platform_setup_rich import (
    build_setup_step_html,
    progress_dots,
    workspace_url_preview,
)
from tgplatform.shared.i18n import load_catalog, seed_translations


@pytest_asyncio.fixture(autouse=True)
async def _i18n(session: AsyncSession) -> None:
    await seed_translations(session)
    await load_catalog(session)


def test_progress_dots_step1() -> None:
    assert progress_dots(1, 5) == "●○○○○"


def test_progress_dots_step3() -> None:
    assert progress_dots(3, 5) == "●●●○○"


def test_build_setup_html_includes_progress_and_title() -> None:
    html = build_setup_step_html(
        "uz",
        2,
        "platform_setup.step_slug",
        example="bugvector",
        url_preview="https://app.bugvector.uz/bugvector",
        hint="hint",
    )
    assert "●●○○○" in html
    assert "Platformani sozlash" in html
    assert "app.bugvector.uz/bugvector" in html


def test_build_setup_html_step3_slug_and_preview() -> None:
    html = build_setup_step_html(
        "uz",
        3,
        "platform_setup.step_name",
        slug="bugvector",
        name_preview="Salom! BugVector ga xush kelibsiz.",
        hint="hint",
    )
    assert "●●●○○" in html
    assert "bugvector" in html
    assert "BugVector" in html
    assert "o'zgarmaydi" in html


def test_industry_confirm_preview_html() -> None:
    from tgplatform.presentation.bot.platform_setup_rich import industry_confirm_preview

    preview = industry_confirm_preview(
        "restaurant",
        "uz",
        tenant_name="BugVector",
        slug="bugvector",
        url_preview="https://app.bugvector.uz/bugvector",
        owner_id=1808327630,
    )
    assert "BugVector" in preview
    assert "bugvector" in preview
    assert "1808327630" in preview
    assert "AI yordamchi" in preview or "Asosiy" in preview
    assert "persona" not in preview.lower() or "gapirish" in preview


def test_workspace_url_preview() -> None:
    assert workspace_url_preview("bugvector").endswith("/bugvector")
