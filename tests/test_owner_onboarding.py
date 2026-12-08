"""Owner onboarding wizard — industry, template, checklist progress."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.routing import _wizard_progress, resolve_start_view
from tgplatform.shared.models.content import ChannelRepo
from tgplatform.shared.models.signup import SignupRequestRepo, SignupStatus
from tgplatform.shared.templates import (
    DEFAULT_INDUSTRY,
    INDUSTRIES,
    PERSONA_TONES,
    IndustryCode,
    PersonaTone,
    get_template,
)
from tgplatform.shared.tenancy import TenantRepo

OWNER = 111


async def _make_tenant(
    session: AsyncSession,
    *,
    slug: str = "acme",
    industry: str | None = None,
    settings_extra: dict[str, Any] | None = None,
) -> int:
    tenant = await TenantRepo(session).create_tenant(
        slug=slug, name=slug.upper(), owner_telegram_id=OWNER
    )
    if industry is not None or settings_extra is not None:
        patch = {**(settings_extra or {})}
        if industry is not None:
            patch["industry"] = industry
        tenant.settings = {**tenant.settings, **patch}
        await session.flush()
    return tenant.id


# ─── industry catalog ───
def test_industries_has_15_plus_other() -> None:
    assert len(INDUSTRIES) == 15
    assert INDUSTRIES[-1] == IndustryCode.OTHER  # Other doim oxirida


def test_get_template_unknown_falls_back_to_other() -> None:
    tmpl = get_template("non_existent_industry")
    assert tmpl.code == DEFAULT_INDUSTRY
    assert tmpl.code == IndustryCode.OTHER


def test_get_template_returns_correct_template() -> None:
    tmpl = get_template(IndustryCode.RESTAURANT)
    assert tmpl.code == IndustryCode.RESTAURANT
    assert tmpl.icon == "🍔"
    assert "ai" in tmpl.modules
    assert "crm" in tmpl.modules
    assert tmpl.persona_base_key == "persona.base.restaurant"
    assert tmpl.greeting_key == "greeting.template.restaurant"


def test_all_industries_have_templates() -> None:
    """Har bir IndustryCode uchun template mavjudligini ta'minlash."""
    for code in INDUSTRIES:
        tmpl = get_template(code)
        assert tmpl.code == code
        assert len(tmpl.modules) >= 4  # kamida core (ai, crm, billing, settings)
        assert tmpl.icon  # bo'sh emas
        assert tmpl.persona_base_key.startswith("persona.base.")
        assert tmpl.greeting_key.startswith("greeting.template.")


def test_persona_tone_values() -> None:
    assert len(PERSONA_TONES) == 14
    assert PersonaTone.RELIGIOUS.value == "religious"
    assert PersonaTone.EMPATHETIC.value == "empathetic"


# ─── wizard progress ───
def test_wizard_progress_all_empty_returns_zero() -> None:
    progress = _wizard_progress({}, has_channel=False)
    assert progress == (False, False, False, False, False)


def test_wizard_progress_industry_only() -> None:
    progress = _wizard_progress({"industry": "restaurant"}, has_channel=False)
    assert progress[0] is True  # template/industry
    assert sum(progress) == 1


def test_wizard_progress_all_steps_complete() -> None:
    progress = _wizard_progress(
        {
            "industry": "restaurant",
            "ai_persona_tone": "friendly",
            "greeting": "Salom!",
            "onboarding_step": "done",
        },
        has_channel=True,
    )
    assert progress == (True, True, True, True, True)


def test_wizard_progress_skip_invite_counted_when_done() -> None:
    """onboarding_step=done (skip yoki to'liq) — 5/5 hisoblansin."""
    progress = _wizard_progress(
        {
            "industry": "clinic",
            "ai_persona_tone": "formal",
            "greeting": "",
            "onboarding_step": "done",
        },
        has_channel=False,
    )
    assert progress[4] is True  # invite step (done bilan)
    # Greeting bo'sh (skip) — False, channel ham yo'q (skip) — False
    assert progress[2] is False
    assert progress[3] is False


# ─── routing checklist/home dashboard ───
async def test_checklist_view_shows_incomplete_steps(session: AsyncSession) -> None:
    tid = await _make_tenant(session, industry="restaurant")
    view = await resolve_start_view(session, tid, OWNER, "en", "Alice")
    # Setup hali tugamagan (onboarding_step=done emas) → checklist ko'rinishi
    assert "✅" in view.text or "⬜" in view.text
    assert view.view_key == "staff_checklist"


async def test_home_view_after_setup_done(session: AsyncSession) -> None:
    tid = await _make_tenant(
        session,
        industry="restaurant",
        settings_extra={
            "ai_persona_tone": "friendly",
            "greeting": "Salom!",
            "onboarding_step": "done",
        },
    )
    await ChannelRepo(session, tenant_id=tid).add(
        chat_id=-100, title="Ch", username=None, kind="channel", is_active=True
    )
    view = await resolve_start_view(session, tid, OWNER, "en", "Alice")
    cbs = [b.callback_data for row in view.kb.inline_keyboard for b in row] if view.kb else []
    assert "nav:overview" in cbs  # asosiy menyu (home)


async def test_home_view_shows_onboarding_progress_when_partial(
    session: AsyncSession,
) -> None:
    """Wizard 'done' lekin qadamlar qisman → home_view 'Onboarding: X/5' qatorini ko'rsatadi."""
    tid = await _make_tenant(
        session,
        industry="clinic",
        settings_extra={"onboarding_step": "done"},  # done — lekin faqat industry to'la
    )
    view = await resolve_start_view(session, tid, OWNER, "en", "Alice")
    assert view.view_key == "staff_home"
    assert view.context.get("onboarding_row")


async def test_home_view_no_onboarding_line_when_fully_complete(
    session: AsyncSession,
) -> None:
    """Hamma 5 qadam tugagan bo'lsa Onboarding qatori chiqmaydi."""
    tid = await _make_tenant(
        session,
        industry="restaurant",
        settings_extra={
            "ai_persona_tone": "friendly",
            "greeting": "Salom!",
            "onboarding_step": "done",
        },
    )
    await ChannelRepo(session, tenant_id=tid).add(
        chat_id=-100, title="Ch", username=None, kind="channel", is_active=True
    )
    view = await resolve_start_view(session, tid, OWNER, "en", "Alice")
    assert not view.context.get("onboarding_row")


# ─── signup industry persistence ───
async def test_signup_request_persists_industry(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    repo = SignupRequestRepo(session, tenant_id=tid)
    req = await repo.add(
        applicant_telegram_id=222,
        applicant_username="bob",
        applicant_name="Bob",
        business_name="Bob LLC",
        industry="restaurant",
        status=SignupStatus.PENDING,
    )
    assert req.industry == "restaurant"
    fetched = await repo.get(req.id)
    assert fetched is not None and fetched.industry == "restaurant"
