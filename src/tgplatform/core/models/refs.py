"""Tenant referral tokenlar — multi-tenant discovery + marketing attribution.

Bitta bot bir nechta tenant'ga xizmat qiladi. Foydalanuvchi
``t.me/<bot>?start=ref_<token>`` havolasini bossa, :class:`TenantRef` tomonidan
ko'rsatilgan tenant'ga "yo'naltiriladi" — :class:`UserActiveTenant` shu yerga
o'rnatiladi, mijoz Contact'i shu tenant'da yaratiladi.

Har bir tashrif :class:`RefHit` jadvaliga yoziladi (multi-touch attribution).
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.core.db.base import Base
from tgplatform.core.db.repository import BaseRepository
from tgplatform.core.db.types import BigIntPK, TelegramId, TimestampMixin
from tgplatform.core.tenancy.mixins import TenantScopedMixin

__all__ = [
    "DEFAULT_REF_SOURCE",
    "REF_PREFIX",
    "RESERVED_VANITY",
    "VANITY_SOURCE",
    "Membership",
    "RefHit",
    "RefHitRepo",
    "ResolveError",
    "ResolvedRef",
    "TenantRef",
    "TenantRefRepo",
    "UserActiveTenant",
    "UserActiveTenantRepo",
    "VanityError",
    "create_ref",
    "create_vanity",
    "generate_short_code",
    "is_token_taken",
    "list_user_memberships",
    "record_ref_hit",
    "resolve_ref_token",
    "set_active_tenant",
    "validate_custom_token",
]

REF_PREFIX = "ref_"
DEFAULT_REF_SOURCE = "default"
VANITY_SOURCE = "vanity"

# Qisqa kod alfaviti (ambiguous belgilarni chiqarib tashlaganmiz): zero/O, one/I/l yo'q.
# 32 ta belgi x 6 char = 1B+ variant — to'qnashuv ehtimoli juda past.
_SHORT_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_DEFAULT_CODE_LEN = 6

#: Vanity slug uchun ruxsat etilgan format va uzunlik.
_CUSTOM_TOKEN_RE = re.compile(r"^[A-Za-z0-9_]{4,32}$")

#: Vanity sifatida olib bo'lmaydigan so'zlar (brand, tizim, taniqli xizmatlar).
RESERVED_VANITY: frozenset[str] = frozenset(
    {
        # tizim/maxsus
        "admin",
        "administrator",
        "api",
        "auth",
        "bot",
        "bugvector",
        "help",
        "login",
        "master",
        "official",
        "register",
        "root",
        "signup",
        "start",
        "support",
        "system",
        "telegram",
        "test",
        # taniqli kompaniyalar (yangilashga ochiq ro'yxat)
        "amazon",
        "anthropic",
        "apple",
        "claude",
        "facebook",
        "google",
        "instagram",
        "meta",
        "microsoft",
        "netflix",
        "openai",
        "samsung",
        "spotify",
        "tesla",
        "tiktok",
        "twitter",
        "uber",
        "whatsapp",
        "youtube",
    }
)


def generate_short_code(length: int = _DEFAULT_CODE_LEN) -> str:
    """Stripe uslubidagi qisqa kod (`A8X4M2`) — ambiguous belgilarsiz."""
    return "".join(secrets.choice(_SHORT_ALPHABET) for _ in range(length))


def validate_custom_token(token: str) -> str | None:
    """Vanity slug formatini tekshiradi. None = OK, aks holda xato sababi."""
    if not _CUSTOM_TOKEN_RE.match(token):
        return "invalid"
    if token.lower() in RESERVED_VANITY:
        return "reserved"
    return None


async def is_token_taken(session: AsyncSession, token: str) -> bool:
    """Tokenni har qaysi tenant'da egallanganini tekshiradi (global)."""
    stmt = sa.select(sa.func.count()).select_from(TenantRef).where(TenantRef.token == token)
    return int((await session.execute(stmt)).scalar_one() or 0) > 0


class TenantRef(TimestampMixin, TenantScopedMixin, Base):
    """Tenant'ga olib boruvchi referral havola (deep-link uchun)."""

    __tablename__ = "tenant_refs"
    __table_args__ = (sa.UniqueConstraint("tenant_id", "token"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    token: Mapped[str] = mapped_column(sa.String(64), nullable=False, index=True)
    source: Mapped[str] = mapped_column(sa.String(32), default=DEFAULT_REF_SOURCE, nullable=False)
    campaign: Mapped[str | None] = mapped_column(sa.String(64))
    created_by: Mapped[int] = mapped_column(TelegramId, nullable=False)
    hits_count: Mapped[int] = mapped_column(sa.Integer, default=0, nullable=False)
    last_hit_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(sa.Boolean, default=True, nullable=False)


class RefHit(TenantScopedMixin, Base):
    """Har bir referral bosish hodisasi — to'liq tashrif tarixi (attribution log)."""

    __tablename__ = "ref_hits"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    ref_id: Mapped[int] = mapped_column(
        sa.ForeignKey("tenant_refs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    telegram_id: Mapped[int] = mapped_column(TelegramId, index=True, nullable=False)
    existing_contact: Mapped[bool] = mapped_column(sa.Boolean, default=False, nullable=False)
    hit_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True
    )


class UserActiveTenant(TimestampMixin, Base):
    """**Global** (tenant-scoped EMAS): foydalanuvchining joriy faol workspace'i.

    Telegram foydalanuvchisi bitta paytda bitta tenant'ning kontekstida turadi.
    Ref bosgan / invite ishlatgan / signup tasdiqlangan har bir hodisada
    yangilanadi. Bare ``/start`` keladi va `ref_xxx` bo'lmasa, shu jadvaldan
    o'qib tenant kontekstini tiklaymiz.
    """

    __tablename__ = "user_active_tenant"

    telegram_id: Mapped[int] = mapped_column(TelegramId, primary_key=True)
    tenant_id: Mapped[int] = mapped_column(
        sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )


# ─── repolar ───
class TenantRefRepo(BaseRepository[TenantRef]):
    model = TenantRef

    async def find_by_token(self, token: str) -> TenantRef | None:
        rows = await self.find(TenantRef.token == token, limit=1)
        return rows[0] if rows else None

    async def list_active(self, limit: int = 50) -> list[TenantRef]:
        stmt = (
            self._scope(sa.select(TenantRef))
            .where(TenantRef.active.is_(True))
            .order_by(TenantRef.id.desc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return list(rows)


class RefHitRepo(BaseRepository[RefHit]):
    model = RefHit


class UserActiveTenantRepo(BaseRepository[UserActiveTenant]):
    """Global jadval — ushbu repo `tenant_scoped=False`."""

    model = UserActiveTenant
    tenant_scoped = False


# ─── ref token mantiqi ───
class ResolveError(StrEnum):
    NOT_FOUND = "not_found"
    INACTIVE = "inactive"


@dataclass(frozen=True, slots=True)
class ResolvedRef:
    tenant_id: int
    ref_id: int
    source: str
    campaign: str | None


async def resolve_ref_token(
    session: AsyncSession, token: str
) -> ResolvedRef | ResolveError:
    """Tokenni topadi (har qaysi tenant'da) va kerakli ma'lumotni qaytaradi.

    Platforma-darajada qidiruv — chunki ref qaysi tenant'ga olib borishini
    tokendan tashqari hech narsa bilmaymiz.
    """
    stmt = (
        sa.select(TenantRef)
        .where(TenantRef.token == token)
        .limit(1)
    )
    ref = (await session.execute(stmt)).scalar_one_or_none()
    if ref is None:
        return ResolveError.NOT_FOUND
    if not ref.active:
        return ResolveError.INACTIVE
    return ResolvedRef(
        tenant_id=ref.tenant_id, ref_id=ref.id, source=ref.source, campaign=ref.campaign
    )


async def record_ref_hit(
    session: AsyncSession,
    *,
    tenant_id: int,
    ref_id: int,
    telegram_id: int,
    existing_contact: bool,
) -> None:
    """Hit'ni yozadi + ref hit counter'ini oshiradi."""
    session.add(
        RefHit(
            tenant_id=tenant_id,
            ref_id=ref_id,
            telegram_id=telegram_id,
            existing_contact=existing_contact,
        )
    )
    ref = await session.get(TenantRef, ref_id)
    if ref is not None:
        ref.hits_count += 1
        ref.last_hit_at = datetime.now(UTC)


async def create_ref(
    session: AsyncSession,
    *,
    tenant_id: int,
    created_by: int,
    source: str = DEFAULT_REF_SOURCE,
    campaign: str | None = None,
    custom_token: str | None = None,
) -> TenantRef:
    """Tenant referral havolasini yaratadi.

    ``custom_token`` berilsa — vanity slug (avval validatsiya + global uniqueness).
    Aks holda — Stripe uslubidagi qisqa kod (6 char, ambiguous belgilarsiz), to'qnashuv
    bo'lsa avtomatik retry.
    """
    if custom_token is not None:
        token = custom_token
    else:
        # To'qnashuv ehtimoli ~10⁻⁸ ammo himoyada turamiz: 5 marta retry.
        for _ in range(5):
            candidate = generate_short_code()
            if not await is_token_taken(session, candidate):
                token = candidate
                break
        else:  # pragma: no cover — amalda bu yerga yetib kelmaydi
            raise RuntimeError("qisqa kod yaratib bo'lmadi — alfavit kichik yoki collision-storm")

    repo = TenantRefRepo(session, tenant_id=tenant_id)
    return await repo.add(
        token=token,
        source=source,
        campaign=campaign,
        created_by=created_by,
    )


class VanityError(StrEnum):
    INVALID = "invalid"
    RESERVED = "reserved"
    TAKEN = "taken"


async def create_vanity(
    session: AsyncSession,
    *,
    tenant_id: int,
    created_by: int,
    slug: str,
) -> TenantRef | VanityError:
    """First-come-first-served vanity slug claim.

    Validatsiya (format/reserved) + global uniqueness check. Birinchi olgan oladi —
    trademark da'volari qo'lda ko'rib chiqiladi (appeal: support orqali).
    """
    err = validate_custom_token(slug)
    if err == "invalid":
        return VanityError.INVALID
    if err == "reserved":
        return VanityError.RESERVED
    if await is_token_taken(session, slug):
        return VanityError.TAKEN
    return await create_ref(
        session,
        tenant_id=tenant_id,
        created_by=created_by,
        source=VANITY_SOURCE,
        custom_token=slug,
    )


async def set_active_tenant(
    session: AsyncSession, *, telegram_id: int, tenant_id: int
) -> None:
    """Foydalanuvchining joriy faol tenant'ini yangilaydi (upsert, global jadval)."""
    repo = UserActiveTenantRepo(session)
    await repo.upsert(
        {
            "telegram_id": telegram_id,
            "tenant_id": tenant_id,
            "last_seen_at": datetime.now(UTC),
        },
        index_elements=["telegram_id"],
        update_cols=["tenant_id", "last_seen_at"],
    )


# ─── multi-membership lookup (workspace switcher uchun) ───
@dataclass(frozen=True, slots=True)
class Membership:
    tenant_id: int
    tenant_name: str
    role: str  # "staff" | "customer"


async def list_user_memberships(
    session: AsyncSession, telegram_id: int
) -> list[Membership]:
    """Foydalanuvchi a'zo bo'lgan barcha tenant'lar (staff yoki mijoz sifatida)."""
    # Staff a'zoligi: TenantUser
    from tgplatform.core.models.crm import Contact
    from tgplatform.core.tenancy.models import Tenant, TenantUser

    staff = (
        await session.execute(
            sa.select(Tenant.id, Tenant.name)
            .join(TenantUser, TenantUser.tenant_id == Tenant.id)
            .where(TenantUser.telegram_id == telegram_id)
        )
    ).all()
    customer = (
        await session.execute(
            sa.select(Tenant.id, Tenant.name)
            .join(Contact, Contact.tenant_id == Tenant.id)
            .where(Contact.telegram_id == telegram_id, Contact.intent == "customer")
        )
    ).all()
    seen: set[int] = set()
    out: list[Membership] = []
    for tid, tname in staff:
        if tid in seen:
            continue
        seen.add(tid)
        out.append(Membership(tenant_id=int(tid), tenant_name=str(tname), role="staff"))
    for tid, tname in customer:
        if tid in seen:
            continue
        seen.add(tid)
        out.append(Membership(tenant_id=int(tid), tenant_name=str(tname), role="customer"))
    return out
