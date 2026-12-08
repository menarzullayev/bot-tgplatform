"""Til tanlangach rol/niyat-aware routing + signup repo testlari."""

from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.presentation.bot.routing import resolve_start_view
from tgplatform.presentation.bot.states.customer import CustomerChat
from tgplatform.shared.models.content import ChannelRepo
from tgplatform.shared.models.crm import ContactRepo
from tgplatform.shared.models.signup import SignupRequestRepo, SignupStatus
from tgplatform.shared.tenancy import TenantRepo

OWNER = 111
VISITOR = 222


def _cbs(kb: InlineKeyboardMarkup | None) -> list[str | None]:
    if kb is None:
        return []
    return [b.callback_data for row in kb.inline_keyboard for b in row]


async def _make_tenant(session: AsyncSession) -> int:
    tenant = await TenantRepo(session).create_tenant(
        slug="acme", name="Acme", owner_telegram_id=OWNER, owner_username="acme_owner"
    )
    return tenant.id


async def test_owner_no_channel_sees_checklist(session: AsyncSession) -> None:
    """Yangi tenant — onboarding_step != 'done' → 5-qadamli checklist."""
    tid = await _make_tenant(session)
    view = await resolve_start_view(session, tid, OWNER, "en", "Alice")
    assert view.view_key == "staff_checklist"
    assert "⬜" in view.text
    assert view.state is None


async def test_owner_with_channel_sees_home_dashboard(session: AsyncSession) -> None:
    """Wizard 'done' bo'lsa va kanal bor bo'lsa → home dashboard (nav menyu)."""
    tid = await _make_tenant(session)
    # Onboarding 'done' deb belgilanishi kerak (yangi mantiq).
    tenant = await TenantRepo(session).get(tid)
    assert tenant is not None
    tenant.settings = {**tenant.settings, "onboarding_step": "done"}
    await session.flush()
    await ChannelRepo(session, tenant_id=tid).add(
        chat_id=-100123, title="Chan", username=None, kind="channel", is_active=True
    )
    view = await resolve_start_view(session, tid, OWNER, "en", "Alice")
    assert view.view_key == "staff_home"
    assert "nav:overview" in _cbs(view.kb)
    assert view.state is None


async def test_visitor_without_intent_sees_chooser(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    view = await resolve_start_view(session, tid, VISITOR, "en", "Bob")
    assert view.view_key == "intent"


async def test_visitor_customer_intent_enters_ai_chat(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    await ContactRepo(session, tenant_id=tid).set_intent(VISITOR, "customer")
    view = await resolve_start_view(session, tid, VISITOR, "en", "Bob")
    assert view.view_key == "customer"
    assert view.state == CustomerChat.waiting


async def test_visitor_owner_intent_without_request_offers_reapply(
    session: AsyncSession,
) -> None:
    tid = await _make_tenant(session)
    await ContactRepo(session, tenant_id=tid).set_intent(VISITOR, "owner")
    view = await resolve_start_view(session, tid, VISITOR, "en", "Bob")
    assert view.view_key == "signup"


async def test_signup_request_pending_flow(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    repo = SignupRequestRepo(session, tenant_id=tid)
    await repo.add(
        applicant_telegram_id=VISITOR,
        applicant_username="bob",
        applicant_name="Bob",
        business_name="Bob LLC",
        status=SignupStatus.PENDING,
    )
    await ContactRepo(session, tenant_id=tid).set_intent(VISITOR, "owner")

    assert await repo.count_pending() == 1
    latest = await repo.latest_for(VISITOR)
    assert latest is not None and latest.status == SignupStatus.PENDING

    view = await resolve_start_view(session, tid, VISITOR, "en", "Bob")
    assert view.view_key == "signup"
    assert "signup:apply" in view.button_hidden or view.kb is None


async def test_signup_request_tenant_isolation(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    other = await TenantRepo(session).create_tenant(
        slug="other", name="Other", owner_telegram_id=999
    )
    await SignupRequestRepo(session, tenant_id=tid).add(
        applicant_telegram_id=VISITOR,
        business_name="X",
        status=SignupStatus.PENDING,
    )
    # Boshqa tenant so'rovni ko'rmaydi (scoped repo).
    assert await SignupRequestRepo(session, tenant_id=other.id).count_pending() == 0
    assert await SignupRequestRepo(session, tenant_id=other.id).latest_for(VISITOR) is None
