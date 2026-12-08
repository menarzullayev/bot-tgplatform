"""Characterization of core/billing/stars before the L3 move (0008.17).

Pins quota and Stars edge cases that test_services.py does not cover.
Must pass on the pre-move code and on the moved code unchanged.
"""

from __future__ import annotations

import re

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.billing.application import stars
from tgplatform.shared.tenancy.models import Tenant


def test_current_period_is_utc_year_month() -> None:
    assert re.fullmatch(r"\d{4}-\d{2}", stars._current_period())


async def test_check_quota_nonpositive_amount_always_true(session: AsyncSession) -> None:
    assert await stars.check_quota(session, 1, "ai_reply", 0) is True
    assert await stars.check_quota(session, 1, "ai_reply", -3) is True


async def test_consume_nonpositive_is_noop(session: AsyncSession) -> None:
    await stars.consume(session, 1, "ai_reply", 0)
    # no counter was created, so the quota check still fails for a positive amount
    assert await stars.check_quota(session, 1, "ai_reply", 1) is False


async def test_add_stars_zero_delta_returns_current_balance(session: AsyncSession) -> None:
    t = Tenant(slug="billing-zero", name="Billing zero")
    session.add(t)
    await session.flush()
    assert await stars.add_stars(session, t.id, 0, "audit") == 0
    assert await stars.add_stars(session, t.id, 5, "topup") == 5
    assert await stars.add_stars(session, t.id, 0, "audit") == 5
