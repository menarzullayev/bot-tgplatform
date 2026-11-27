"""Invite tokenlar — yaratish/ishlatish/muddati/dublikat testlari."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.models.invite import (
    ConsumeOutcome,
    InviteTokenRepo,
    consume_token,
    create_token,
)
from tgplatform.core.tenancy import TenantRepo, UserRole
from tgplatform.core.tenancy.models import TenantUser

OWNER = 111
INVITEE = 222
OUTSIDER = 333


async def _make_tenant(session: AsyncSession, slug: str = "acme") -> int:
    tenant = await TenantRepo(session).create_tenant(
        slug=slug, name=slug.upper(), owner_telegram_id=OWNER, owner_username="owner"
    )
    return tenant.id


async def _count_members(session: AsyncSession, tenant_id: int) -> int:
    stmt = (
        sa.select(sa.func.count())
        .select_from(TenantUser)
        .where(TenantUser.tenant_id == tenant_id)
    )
    return int((await session.execute(stmt)).scalar_one() or 0)


async def test_create_token_returns_valid_record(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    invite = await create_token(
        session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER
    )
    assert invite.token  # token bo'sh emas
    assert invite.role == UserRole.OPERATOR
    assert invite.used_by is None
    assert invite.expires_at is not None and invite.expires_at > datetime.now(UTC)


async def test_consume_valid_token_creates_tenant_user(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    invite = await create_token(
        session, tenant_id=tid, role=UserRole.ADMIN, created_by=OWNER
    )
    before = await _count_members(session, tid)
    result = await consume_token(
        session,
        tenant_id=tid,
        token=invite.token,
        user_telegram_id=INVITEE,
        user_username="bob",
    )
    assert result.outcome == ConsumeOutcome.OK
    assert result.role == UserRole.ADMIN
    assert await _count_members(session, tid) == before + 1


async def test_consume_invalid_token_no_member(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    result = await consume_token(
        session, tenant_id=tid, token="nope", user_telegram_id=INVITEE, user_username=None
    )
    assert result.outcome == ConsumeOutcome.INVALID


async def test_consume_used_token_rejected(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    invite = await create_token(
        session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER
    )
    await consume_token(
        session,
        tenant_id=tid,
        token=invite.token,
        user_telegram_id=INVITEE,
        user_username=None,
    )
    # Boshqa odam shu tokenni qayta ishlatishga urinadi.
    again = await consume_token(
        session,
        tenant_id=tid,
        token=invite.token,
        user_telegram_id=OUTSIDER,
        user_username=None,
    )
    assert again.outcome == ConsumeOutcome.USED


async def test_consume_expired_token_rejected(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    invite = await create_token(
        session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER, ttl_days=7
    )
    # Muddatni o'tib ketgan qilib qo'yamiz.
    invite.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await session.flush()
    result = await consume_token(
        session,
        tenant_id=tid,
        token=invite.token,
        user_telegram_id=INVITEE,
        user_username=None,
    )
    assert result.outcome == ConsumeOutcome.EXPIRED


async def test_consume_revoked_token_rejected(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    invite = await create_token(
        session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER
    )
    invite.revoked = True
    await session.flush()
    result = await consume_token(
        session,
        tenant_id=tid,
        token=invite.token,
        user_telegram_id=INVITEE,
        user_username=None,
    )
    assert result.outcome == ConsumeOutcome.REVOKED


async def test_already_member_returns_friendly_outcome(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    # OWNER allaqachon a'zo (create_tenant qo'shgan).
    invite = await create_token(
        session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER
    )
    result = await consume_token(
        session,
        tenant_id=tid,
        token=invite.token,
        user_telegram_id=OWNER,
        user_username="owner",
    )
    assert result.outcome == ConsumeOutcome.ALREADY_MEMBER


async def test_invite_tokens_tenant_isolated(session: AsyncSession) -> None:
    tid_a = await _make_tenant(session, slug="acme")
    tid_b = await _make_tenant(session, slug="beta")
    inv = await create_token(
        session, tenant_id=tid_a, role=UserRole.OPERATOR, created_by=OWNER
    )
    # Boshqa tenant tokenni topa olmaydi.
    found = await InviteTokenRepo(session, tenant_id=tid_b).find_by_token(inv.token)
    assert found is None


async def test_list_active_excludes_used_and_revoked(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    a = await create_token(session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER)
    b = await create_token(session, tenant_id=tid, role=UserRole.ADMIN, created_by=OWNER)
    c = await create_token(session, tenant_id=tid, role=UserRole.OPERATOR, created_by=OWNER)
    # a — ishlatilgan
    await consume_token(
        session, tenant_id=tid, token=a.token, user_telegram_id=INVITEE, user_username=None
    )
    # b — bekor qilingan
    b.revoked = True
    await session.flush()

    active = await InviteTokenRepo(session, tenant_id=tid).list_active()
    active_ids = {inv.id for inv in active}
    assert c.id in active_ids
    assert a.id not in active_ids and b.id not in active_ids
