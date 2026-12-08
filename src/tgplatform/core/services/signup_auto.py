"""Signup auto-approval — filtrlar + tenant yaratish (shared by bot handler va CLI).

Yondashuv (CTO qaror B): manual review olib tashlangan. Har signup so'rovi
``evaluate_signup``'dan o'tadi; agar barcha filtrlar qabul qilsa,
``approve_signup_now`` darhol yangi Tenant ochadi, applicant'ni OWNER qiladi,
default referral havola yaratadi va ``user_active_tenant``'ni yangilaydi.

Filtrlar (auto-rad sabablari):

* ``signup_mode`` — platforma sozlamasi ``auto/manual/closed`` (closed → rad)
* ``too_many`` — applicant allaqachon boshqa tenant'da OWNER
* ``reserved_name`` — biznes nomi reserved ro'yxatda (BRAND/system)
* ``rate_limited`` — 24 soatda 3+ urinish (retry-spam)

Manual rejim (``signup_mode=manual``) kelajak abuse spike uchun saqlanadi —
o'sha vaziyatda eski admin alert oqimi qaytadi (handler tomonidan).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.models.refs import (
    DEFAULT_REF_SOURCE,
    RESERVED_VANITY,
    create_ref,
    set_active_tenant,
)
from tgplatform.core.models.signup import SignupRequest, SignupRequestRepo, SignupStatus
from tgplatform.core.templates import IndustryCode, get_template
from tgplatform.core.tenancy import AuditLog, TenantRepo
from tgplatform.core.tenancy.context import UserRole
from tgplatform.core.tenancy.models import Tenant, TenantUser

__all__ = [
    "DEFAULT_RATE_LIMIT_24H",
    "ApprovalOutcome",
    "ApprovalResult",
    "SignupMode",
    "approve_signup_now",
    "evaluate_signup",
    "get_signup_mode",
    "process_signup_request",
]


class SignupMode(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"
    CLOSED = "closed"


class ApprovalOutcome(StrEnum):
    APPROVED = "approved"
    REJECTED_CLOSED = "closed"
    REJECTED_TOO_MANY = "too_many"
    REJECTED_RESERVED = "reserved_name"
    REJECTED_RATE = "rate_limited"
    DEFERRED_MANUAL = "manual_mode"  # signup_mode=manual → eski oqim ishlaydi


@dataclass(frozen=True, slots=True)
class ApprovalResult:
    """Auto-approval natijasi."""

    outcome: ApprovalOutcome
    new_tenant_id: int | None = None
    new_tenant_name: str | None = None
    default_ref_token: str | None = None


DEFAULT_RATE_LIMIT_24H = 3


# ─── filtrlar ───
async def get_signup_mode(session: AsyncSession, platform_tenant_id: int) -> SignupMode:
    """Platforma tenant'idan signup_mode sozlamasini o'qiydi (default: auto)."""
    tenant = await TenantRepo(session).get(platform_tenant_id)
    if tenant is None:
        return SignupMode.AUTO
    raw = str(tenant.settings.get("signup_mode") or "auto").lower()
    try:
        return SignupMode(raw)
    except ValueError:
        return SignupMode.AUTO


async def _applicant_owner_count(session: AsyncSession, telegram_id: int) -> int:
    """Applicant qancha tenant'da OWNER ekanligini sanaydi (per-user limit uchun)."""
    stmt = (
        sa.select(sa.func.count())
        .select_from(TenantUser)
        .where(TenantUser.telegram_id == telegram_id, TenantUser.role == UserRole.OWNER)
    )
    return int((await session.execute(stmt)).scalar_one() or 0)


async def _recent_signup_count(
    session: AsyncSession, platform_tenant_id: int, telegram_id: int, hours: int = 24
) -> int:
    """24 soat ichida applicant'ning umumiy signup urinishlar soni."""
    since = datetime.now(UTC) - timedelta(hours=hours)
    stmt = (
        sa.select(sa.func.count())
        .select_from(SignupRequest)
        .where(
            SignupRequest.tenant_id == platform_tenant_id,
            SignupRequest.applicant_telegram_id == telegram_id,
            SignupRequest.created_at >= since,
        )
    )
    return int((await session.execute(stmt)).scalar_one() or 0)


def _is_reserved_name(name: str) -> bool:
    """Biznes nomi system/brand reserved bo'lsa True."""
    normalized = name.lower().strip()
    if not normalized:
        return True
    # Bitta so'zli reserved (google, apple, ...) — Vanity ro'yxatidan qayta foydalanamiz.
    if normalized in RESERVED_VANITY:
        return True
    # Boshlanish brand-squatting (masalan, "google something")
    tokens = normalized.replace("/", " ").split()
    if tokens and tokens[0] in RESERVED_VANITY:
        return True
    return False


async def evaluate_signup(
    session: AsyncSession,
    *,
    platform_tenant_id: int,
    applicant_telegram_id: int,
    business_name: str,
) -> ApprovalOutcome:
    """4 ta filterni izchil tekshiradi. APPROVED bo'lsa, keyin
    :func:`approve_signup_now` chaqirilishi kerak."""
    mode = await get_signup_mode(session, platform_tenant_id)
    if mode == SignupMode.CLOSED:
        return ApprovalOutcome.REJECTED_CLOSED
    if mode == SignupMode.MANUAL:
        return ApprovalOutcome.DEFERRED_MANUAL
    if _is_reserved_name(business_name):
        return ApprovalOutcome.REJECTED_RESERVED
    if await _applicant_owner_count(session, applicant_telegram_id) >= 1:
        return ApprovalOutcome.REJECTED_TOO_MANY
    if (
        await _recent_signup_count(session, platform_tenant_id, applicant_telegram_id)
        >= DEFAULT_RATE_LIMIT_24H
    ):
        return ApprovalOutcome.REJECTED_RATE
    return ApprovalOutcome.APPROVED


# ─── tasdiqlash mantiqi (shared) ───
def _slugify(name: str, req_id: int) -> str:
    import re

    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]
    return f"{base or 'ws'}-{req_id}"


async def approve_signup_now(
    session: AsyncSession,
    *,
    platform_tenant_id: int,
    req: SignupRequest,
    actor_id: int = 0,  # 0 = system (auto-approval); admin id (manual)
) -> ApprovalResult:
    """Yangi Tenant ochadi, OWNER + default ref + active_tenant + audit log.

    ``req.status`` allaqachon PENDING bo'lishi shart.
    """
    if req.status != SignupStatus.PENDING:
        return ApprovalResult(outcome=ApprovalOutcome.REJECTED_TOO_MANY)  # noop guard

    new_tenant: Tenant = await TenantRepo(session).create_tenant(
        slug=_slugify(req.business_name, req.id),
        name=req.business_name,
        owner_telegram_id=req.applicant_telegram_id,
        owner_username=req.applicant_username,
    )
    industry_code: str = req.industry or IndustryCode.OTHER.value
    tmpl = get_template(industry_code)
    new_tenant.settings = {
        **new_tenant.settings,
        "industry": industry_code,
        "modules": list(tmpl.modules),
        "preset_source": "industry_template",
    }
    default_ref = await create_ref(
        session,
        tenant_id=new_tenant.id,
        created_by=req.applicant_telegram_id,
        source=DEFAULT_REF_SOURCE,
    )
    await set_active_tenant(session, telegram_id=req.applicant_telegram_id, tenant_id=new_tenant.id)
    req.status = SignupStatus.APPROVED
    req.created_tenant_id = new_tenant.id
    session.add(
        AuditLog(
            tenant_id=platform_tenant_id,
            actor_id=actor_id,
            action="signup.auto_approve" if actor_id == 0 else "signup.approve",
            payload={
                "request_id": req.id,
                "new_tenant_id": new_tenant.id,
                "default_ref_token": default_ref.token,
            },
        )
    )
    return ApprovalResult(
        outcome=ApprovalOutcome.APPROVED,
        new_tenant_id=new_tenant.id,
        new_tenant_name=new_tenant.name,
        default_ref_token=default_ref.token,
    )


async def process_signup_request(
    session: AsyncSession,
    *,
    platform_tenant_id: int,
    req: SignupRequest,
) -> ApprovalResult:
    """End-to-end: filterlarni baholaydi, APPROVED bo'lsa darhol approve qiladi.

    Handler bilan CLI bu funksiyani chaqiradi — har ikkalasi bir xil
    natijaga olib boradi.
    """
    outcome = await evaluate_signup(
        session,
        platform_tenant_id=platform_tenant_id,
        applicant_telegram_id=req.applicant_telegram_id,
        business_name=req.business_name,
    )
    if outcome == ApprovalOutcome.APPROVED:
        return await approve_signup_now(session, platform_tenant_id=platform_tenant_id, req=req)
    if outcome == ApprovalOutcome.DEFERRED_MANUAL:
        return ApprovalResult(outcome=ApprovalOutcome.DEFERRED_MANUAL)
    # Rejected — request REJECTED holatiga o'tkazamiz (audit/tarix uchun)
    req.status = SignupStatus.REJECTED
    repo = SignupRequestRepo(session, tenant_id=platform_tenant_id)
    # Repo'ni yuborganimiz ham yetadi; flush asosiy session ichida bo'ladi.
    _ = repo
    session.add(
        AuditLog(
            tenant_id=platform_tenant_id,
            actor_id=0,
            action="signup.auto_reject",
            payload={"request_id": req.id, "reason": outcome.value},
        )
    )
    return ApprovalResult(outcome=outcome)
