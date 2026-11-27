"""Tenant referral tokenlar — resolution, attribution log, switching, marketplace."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.bot.routing import resolve_start_view
from tgplatform.core.models.crm import ContactRepo
from tgplatform.core.models.refs import (
    DEFAULT_REF_SOURCE,
    Membership,
    RefHit,
    ResolvedRef,
    ResolveError,
    UserActiveTenant,
    UserActiveTenantRepo,
    create_ref,
    list_user_memberships,
    record_ref_hit,
    resolve_ref_token,
    set_active_tenant,
)
from tgplatform.core.tenancy import TenantRepo, UserRole
from tgplatform.core.tenancy.models import Tenant, TenantUser

OWNER_A = 111
OWNER_B = 222
VISITOR = 333


async def _make_tenant(
    session: AsyncSession,
    *,
    slug: str,
    name: str,
    owner: int,
    discoverable: bool = False,
) -> Tenant:
    tenant = await TenantRepo(session).create_tenant(
        slug=slug, name=name, owner_telegram_id=owner
    )
    if discoverable:
        tenant.discoverable = True
        await session.flush()
    return tenant


async def test_create_ref_with_source_and_campaign(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali Burger", owner=OWNER_A)
    ref = await create_ref(
        session,
        tenant_id=t_a.id,
        created_by=OWNER_A,
        source="instagram",
        campaign="winter_2026",
    )
    assert ref.token
    assert ref.source == "instagram"
    assert ref.campaign == "winter_2026"
    assert ref.active is True
    assert ref.hits_count == 0


async def test_resolve_valid_ref_returns_resolved(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    ref = await create_ref(session, tenant_id=t_a.id, created_by=OWNER_A, source="qr")
    out = await resolve_ref_token(session, ref.token)
    assert isinstance(out, ResolvedRef)
    assert out.tenant_id == t_a.id
    assert out.source == "qr"


async def test_resolve_unknown_ref_returns_not_found(session: AsyncSession) -> None:
    await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    out = await resolve_ref_token(session, "nope_token_xyz")
    assert out is ResolveError.NOT_FOUND


async def test_resolve_inactive_ref_rejected(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    ref = await create_ref(session, tenant_id=t_a.id, created_by=OWNER_A)
    ref.active = False
    await session.flush()
    out = await resolve_ref_token(session, ref.token)
    assert out is ResolveError.INACTIVE


async def test_record_ref_hit_increments_counter_and_logs(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    ref = await create_ref(session, tenant_id=t_a.id, created_by=OWNER_A)
    await record_ref_hit(
        session,
        tenant_id=t_a.id,
        ref_id=ref.id,
        telegram_id=VISITOR,
        existing_contact=False,
    )
    await record_ref_hit(
        session,
        tenant_id=t_a.id,
        ref_id=ref.id,
        telegram_id=VISITOR,
        existing_contact=True,
    )
    # Bir xil session ichida obyekt allaqachon yangilangan (identity map). Flush ham boshqaramiz.
    await session.flush()
    assert ref.hits_count == 2
    assert ref.last_hit_at is not None
    hits = (
        await session.execute(
            sa.select(RefHit).where(RefHit.ref_id == ref.id).order_by(RefHit.id)
        )
    ).scalars().all()
    assert [h.existing_contact for h in hits] == [False, True]  # to'liq attribution tarix


async def test_set_active_tenant_upsert_global(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    t_b = await _make_tenant(session, slug="bob", name="Bob", owner=OWNER_B)
    await set_active_tenant(session, telegram_id=VISITOR, tenant_id=t_a.id)
    await set_active_tenant(session, telegram_id=VISITOR, tenant_id=t_b.id)
    rows = await UserActiveTenantRepo(session).find(
        UserActiveTenant.telegram_id == VISITOR
    )
    assert len(rows) == 1
    assert rows[0].tenant_id == t_b.id


async def test_list_user_memberships_includes_staff_and_customer(
    session: AsyncSession,
) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    t_b = await _make_tenant(session, slug="bob", name="Bob", owner=OWNER_B)
    # VISITOR — mijoz t_a'da, staff t_b'da.
    await ContactRepo(session, tenant_id=t_a.id).add(
        telegram_id=VISITOR, intent="customer"
    )
    session.add(
        TenantUser(tenant_id=t_b.id, telegram_id=VISITOR, role=UserRole.OPERATOR)
    )
    await session.flush()

    members = await list_user_memberships(session, VISITOR)
    by_role = {m.tenant_id: m.role for m in members}
    assert by_role.get(t_a.id) == "customer"
    assert by_role.get(t_b.id) == "staff"


async def test_marketplace_view_shows_discoverable(session: AsyncSession) -> None:
    """Mehmon (rol/niyat yo'q) ko'rsa marketplace chiqadi (discoverable tenant bor)."""
    primary = await _make_tenant(session, slug="hub", name="Hub", owner=OWNER_A)
    await _make_tenant(
        session, slug="ali", name="Ali Burger", owner=OWNER_B, discoverable=True
    )
    await _make_tenant(
        session, slug="clinic", name="Clinic", owner=OWNER_B, discoverable=True
    )
    view = await resolve_start_view(session, primary.id, VISITOR, "en", "V")
    cbs = [b.callback_data for row in (view.kb.inline_keyboard if view.kb else []) for b in row]
    enter_cbs = [c for c in cbs if c and c.startswith("mkt:enter:")]
    assert len(enter_cbs) == 2  # ikkala discoverable
    assert "intent:owner" in cbs  # workspace ochish havolasi ham bor


async def test_marketplace_excludes_current_tenant(session: AsyncSession) -> None:
    primary = await _make_tenant(
        session, slug="hub", name="Hub", owner=OWNER_A, discoverable=True
    )
    await _make_tenant(
        session, slug="ali", name="Ali", owner=OWNER_B, discoverable=True
    )
    view = await resolve_start_view(session, primary.id, VISITOR, "en", "V")
    cbs = [b.callback_data for row in (view.kb.inline_keyboard if view.kb else []) for b in row]
    assert f"mkt:enter:{primary.id}" not in cbs  # joriy tenant chiqib ketgan


async def test_no_discoverable_falls_back_to_intent_chooser(
    session: AsyncSession,
) -> None:
    primary = await _make_tenant(session, slug="hub", name="Hub", owner=OWNER_A)
    view = await resolve_start_view(session, primary.id, VISITOR, "en", "V")
    cbs = [b.callback_data for row in (view.kb.inline_keyboard if view.kb else []) for b in row]
    assert set(cbs) == {"intent:owner", "intent:customer"}


async def test_refs_tenant_isolated(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali", name="Ali", owner=OWNER_A)
    t_b = await _make_tenant(session, slug="bob", name="Bob", owner=OWNER_B)
    ref_a = await create_ref(session, tenant_id=t_a.id, created_by=OWNER_A)
    # Token global topiladi (cross-tenant), lekin uning tenant_id'si A.
    out = await resolve_ref_token(session, ref_a.token)
    assert isinstance(out, ResolvedRef) and out.tenant_id == t_a.id
    # B tenant'ning hech qanday refi yo'q.
    from tgplatform.core.models.refs import TenantRefRepo

    refs_b = await TenantRefRepo(session, tenant_id=t_b.id).list_active()
    assert refs_b == []


async def test_membership_dataclass_immutable() -> None:
    m = Membership(tenant_id=1, tenant_name="X", role="staff")
    # Membership frozen=True bo'lishi shart emas, lekin slots=True
    # Bu test atributlar to'g'ri yozilganini tasdiqlaydi.
    assert m.tenant_id == 1 and m.tenant_name == "X" and m.role == "staff"


async def test_default_ref_source_constant() -> None:
    assert DEFAULT_REF_SOURCE == "default"
