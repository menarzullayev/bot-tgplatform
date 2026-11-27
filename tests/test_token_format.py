"""Token format (E hibrid) — qisqa kod + vanity claim."""

from __future__ import annotations

import re

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.core.models.refs import (
    RESERVED_VANITY,
    VANITY_SOURCE,
    VanityError,
    create_ref,
    create_vanity,
    generate_short_code,
    is_token_taken,
    validate_custom_token,
)
from tgplatform.core.tenancy import TenantRepo

OWNER_A = 111
OWNER_B = 222

_SHORT_CHARSET_RE = re.compile(r"^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]+$")


async def _make_tenant(session: AsyncSession, slug: str = "acme") -> int:
    tenant = await TenantRepo(session).create_tenant(
        slug=slug, name=slug.upper(), owner_telegram_id=OWNER_A
    )
    return tenant.id


def test_generate_short_code_uses_safe_alphabet() -> None:
    for _ in range(50):
        code = generate_short_code()
        assert len(code) == 6
        assert _SHORT_CHARSET_RE.match(code), f"Ambiguous belgilar bor: {code}"
        # Aniq belgilar: 0, O, 1, I, l yo'q
        for bad in "0OIl1":
            assert bad not in code


def test_generate_short_code_high_entropy() -> None:
    """Kichik tartibli to'qnashuv yo'qligini tasdiqlash (statistik test)."""
    codes = {generate_short_code() for _ in range(200)}
    assert len(codes) >= 198  # 200 dan ko'pi unique (>=99%)


def test_validate_custom_token_format() -> None:
    assert validate_custom_token("aliburger") is None
    assert validate_custom_token("Ali_Burger_2026") is None
    assert validate_custom_token("ABCD") is None  # min 4
    assert validate_custom_token("a" * 32) is None  # max 32
    # Yaroqsizlar
    assert validate_custom_token("abc") == "invalid"  # juda qisqa
    assert validate_custom_token("a" * 33) == "invalid"  # juda uzun
    assert validate_custom_token("ali-burger") == "invalid"  # tire taqiqlangan
    assert validate_custom_token("ali burger") == "invalid"  # bo'sh joy
    assert validate_custom_token("ali.burger") == "invalid"  # nuqta
    assert validate_custom_token("salom!") == "invalid"


def test_validate_reserved_words_blocked() -> None:
    # 4+ char reserved: "bot" 3 char bo'lgani uchun format darajasida "invalid" qaytadi (xavfsizroq)
    for word in ["admin", "google", "apple", "BugVector", "OFFICIAL", "Telegram"]:
        assert validate_custom_token(word) == "reserved"


async def test_create_ref_default_uses_short_code(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    ref = await create_ref(session, tenant_id=tid, created_by=OWNER_A)
    assert _SHORT_CHARSET_RE.match(ref.token)
    assert len(ref.token) == 6
    assert ref.source == "default"


async def test_create_ref_custom_token_used_as_is(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    ref = await create_ref(
        session,
        tenant_id=tid,
        created_by=OWNER_A,
        custom_token="MyPromoCode",
    )
    assert ref.token == "MyPromoCode"


async def test_is_token_taken_global(session: AsyncSession) -> None:
    t_a = await _make_tenant(session, slug="ali")
    ref = await create_ref(
        session, tenant_id=t_a, created_by=OWNER_A, custom_token="UNIQUE_SLUG_X"
    )
    assert await is_token_taken(session, ref.token) is True
    assert await is_token_taken(session, "NEVER_EXISTS_YYY") is False


async def test_create_vanity_success(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    result = await create_vanity(
        session, tenant_id=tid, created_by=OWNER_A, slug="aliburger"
    )
    assert not isinstance(result, VanityError)
    assert result.token == "aliburger"
    assert result.source == VANITY_SOURCE


async def test_create_vanity_invalid_format(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    result = await create_vanity(
        session, tenant_id=tid, created_by=OWNER_A, slug="al"  # juda qisqa
    )
    assert result == VanityError.INVALID


async def test_create_vanity_reserved_blocked(session: AsyncSession) -> None:
    tid = await _make_tenant(session)
    result = await create_vanity(
        session, tenant_id=tid, created_by=OWNER_A, slug="google"
    )
    assert result == VanityError.RESERVED


async def test_create_vanity_first_come_first_served(session: AsyncSession) -> None:
    """Ikkinchi tenant bir xil vanity'ni ola olmaydi (global uniqueness)."""
    t_a = await _make_tenant(session, slug="ali")
    t_b = await _make_tenant(session, slug="bob")
    first = await create_vanity(
        session, tenant_id=t_a, created_by=OWNER_A, slug="restaurant"
    )
    assert not isinstance(first, VanityError)
    # B tenant xuddi shu vanity'ni olishga urinadi.
    second = await create_vanity(
        session, tenant_id=t_b, created_by=OWNER_B, slug="restaurant"
    )
    assert second == VanityError.TAKEN


async def test_reserved_vanity_contains_known_brands() -> None:
    """RESERVED_VANITY ro'yxati taniqli brendlarni o'z ichiga oladi."""
    for brand in ["google", "apple", "facebook", "openai", "bugvector"]:
        assert brand in RESERVED_VANITY
