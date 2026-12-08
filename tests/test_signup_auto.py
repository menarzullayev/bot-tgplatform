"""Signup auto-approval — filterlar, signup_mode, end-to-end approval."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.signup.application.auto import (
    DEFAULT_RATE_LIMIT_24H,
    ApprovalOutcome,
    SignupMode,
    approve_signup_now,
    evaluate_signup,
    get_signup_mode,
    process_signup_request,
)
from tgplatform.shared.models.refs import set_active_tenant
from tgplatform.shared.models.signup import SignupRequest, SignupRequestRepo, SignupStatus
from tgplatform.shared.tenancy import TenantRepo
from tgplatform.shared.tenancy.models import TenantUser

PLATFORM_OWNER = 1
APPLICANT = 222
APPLICANT_2 = 333


async def _make_platform(session: AsyncSession) -> int:
    """Platforma tenant — owner kerakmas (test uchun ataylab bo'sh)."""
    tenant = await TenantRepo(session).create_tenant(
        slug="platform", name="Platform", owner_telegram_id=PLATFORM_OWNER
    )
    # PLATFORM_OWNER allaqachon OWNER bo'lib qo'shildi — testlar uchun unga aralashmaymiz.
    return tenant.id


async def _add_signup(
    session: AsyncSession,
    platform_id: int,
    *,
    business: str = "Test Co",
    industry: str = "other",
    applicant: int = APPLICANT,
) -> SignupRequest:
    repo = SignupRequestRepo(session, tenant_id=platform_id)
    return await repo.add(
        applicant_telegram_id=applicant,
        applicant_username="bob",
        applicant_name="Bob",
        business_name=business,
        industry=industry,
        status=SignupStatus.PENDING,
    )


# ─── signup_mode ───
async def test_signup_mode_default_auto(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    mode = await get_signup_mode(session, pid)
    assert mode == SignupMode.AUTO


async def test_signup_mode_closed_blocks(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    tenant = await TenantRepo(session).get(pid)
    assert tenant is not None
    tenant.settings = {**tenant.settings, "signup_mode": "closed"}
    await session.flush()
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name="X Co"
    )
    assert outcome == ApprovalOutcome.REJECTED_CLOSED


async def test_signup_mode_manual_deferred(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    tenant = await TenantRepo(session).get(pid)
    assert tenant is not None
    tenant.settings = {**tenant.settings, "signup_mode": "manual"}
    await session.flush()
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name="X Co"
    )
    assert outcome == ApprovalOutcome.DEFERRED_MANUAL


# ─── filtrlar ───
async def test_reserved_name_rejected(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name="Google"
    )
    assert outcome == ApprovalOutcome.REJECTED_RESERVED


async def test_reserved_name_squat_prefix(session: AsyncSession) -> None:
    """'Google Cafe' kabi prefiks-squatting ham rad etiladi."""
    pid = await _make_platform(session)
    outcome = await evaluate_signup(
        session,
        platform_tenant_id=pid,
        applicant_telegram_id=APPLICANT,
        business_name="Apple Center",
    )
    assert outcome == ApprovalOutcome.REJECTED_RESERVED


async def test_empty_name_rejected(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name=""
    )
    assert outcome == ApprovalOutcome.REJECTED_RESERVED


async def test_per_user_limit_one_workspace(session: AsyncSession) -> None:
    """Applicant allaqachon biror tenant'ning OWNER'i bo'lsa, 2-chini ololmaydi."""
    pid = await _make_platform(session)
    # Applicant'ni boshqa tenant'ning OWNER'i qilamiz.
    other = await TenantRepo(session).create_tenant(
        slug="other", name="Other", owner_telegram_id=APPLICANT
    )
    assert other.id != pid
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name="New Co"
    )
    assert outcome == ApprovalOutcome.REJECTED_TOO_MANY


async def test_rate_limit_3_per_24h(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    # 3 ta yangi pending so'rov yaratamiz
    for i in range(DEFAULT_RATE_LIMIT_24H):
        await _add_signup(session, pid, business=f"Attempt {i}")
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name="4th try"
    )
    assert outcome == ApprovalOutcome.REJECTED_RATE


async def test_rate_limit_resets_after_window(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    for i in range(DEFAULT_RATE_LIMIT_24H):
        req = await _add_signup(session, pid, business=f"Old {i}")
        # 25 soat orqaga ko'chiramiz
        req.created_at = datetime.now(UTC) - timedelta(hours=25)
    await session.flush()
    outcome = await evaluate_signup(
        session, platform_tenant_id=pid, applicant_telegram_id=APPLICANT, business_name="Fresh"
    )
    # Eski so'rovlar 24h dan tashqari, rate limit reset
    assert outcome == ApprovalOutcome.APPROVED


# ─── end-to-end approval ───
async def test_approve_creates_tenant_and_assigns_owner(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    req = await _add_signup(session, pid, business="Bug Vector", industry="creator")
    result = await approve_signup_now(session, platform_tenant_id=pid, req=req)
    assert result.outcome == ApprovalOutcome.APPROVED
    assert result.new_tenant_id is not None
    assert result.new_tenant_name == "Bug Vector"
    assert result.default_ref_token  # default ref token mavjud
    # Saidakbar yangi tenant'da OWNER ekanligini tasdiqlash
    tu = (
        await session.execute(
            TenantUser.__table__.select().where(
                TenantUser.tenant_id == result.new_tenant_id,
                TenantUser.telegram_id == APPLICANT,
            )
        )
    ).first()
    assert tu is not None
    # Industry template settings'ga ko'chgan
    new_tenant = await TenantRepo(session).get(result.new_tenant_id)
    assert new_tenant is not None
    assert new_tenant.settings.get("industry") == "creator"
    assert "modules" in new_tenant.settings
    # Request status APPROVED
    assert req.status == SignupStatus.APPROVED
    assert req.created_tenant_id == result.new_tenant_id


async def test_process_request_end_to_end_auto(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    req = await _add_signup(session, pid, business="Fresh Biz")
    result = await process_signup_request(session, platform_tenant_id=pid, req=req)
    assert result.outcome == ApprovalOutcome.APPROVED
    assert req.status == SignupStatus.APPROVED


async def test_process_request_reserved_marks_rejected(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    req = await _add_signup(session, pid, business="Apple")
    result = await process_signup_request(session, platform_tenant_id=pid, req=req)
    assert result.outcome == ApprovalOutcome.REJECTED_RESERVED
    assert req.status == SignupStatus.REJECTED


async def test_process_request_rate_limited(session: AsyncSession) -> None:
    pid = await _make_platform(session)
    # 3 ta old pending → 4-chi rate limited
    for i in range(DEFAULT_RATE_LIMIT_24H):
        await _add_signup(session, pid, business=f"Old {i}")
    req = await _add_signup(session, pid, business="4th try")
    result = await process_signup_request(session, platform_tenant_id=pid, req=req)
    assert result.outcome == ApprovalOutcome.REJECTED_RATE
    assert req.status == SignupStatus.REJECTED


async def test_approve_does_not_disturb_unrelated_active_tenant(
    session: AsyncSession,
) -> None:
    """Boshqa user'ning active_tenant'i yangi signup ta'sirida o'zgarmasligini tasdiqlash."""
    pid = await _make_platform(session)
    await set_active_tenant(session, telegram_id=APPLICANT_2, tenant_id=pid)
    req = await _add_signup(session, pid, business="Bob Inc")  # applicant=APPLICANT
    await approve_signup_now(session, platform_tenant_id=pid, req=req)
    # APPLICANT_2 ning active_tenant o'zgarmagan (hech qanday spilllik yo'q)
    from tgplatform.shared.models.refs import UserActiveTenant, UserActiveTenantRepo

    rows = await UserActiveTenantRepo(session).find(UserActiveTenant.telegram_id == APPLICANT_2)
    assert len(rows) == 1 and rows[0].tenant_id == pid
