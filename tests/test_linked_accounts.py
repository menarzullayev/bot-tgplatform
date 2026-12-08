"""Linked accounts — repo, root, mask phone."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.modules.linked_accounts.domain.root import is_root_admin, root_telegram_ids
from tgplatform.modules.linked_accounts.infrastructure.models import LinkMethod
from tgplatform.modules.linked_accounts.infrastructure.repo import (
    UserLinkedAccountRepo,
    mask_phone,
    normalize_phone,
)


def test_mask_phone() -> None:
    assert mask_phone("+998902336600") == "+998 *** ** 00"
    assert mask_phone(None) is None


def test_normalize_phone() -> None:
    assert normalize_phone("+998 90 233 66 00") == "+998902336600"


def test_root_admin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROOT_TELEGRAM_IDS", "1808327630,1396503733")
    root_telegram_ids.cache_clear()
    from tgplatform.shared.config.settings import get_settings

    get_settings.cache_clear()
    assert is_root_admin(1808327630)
    assert is_root_admin(1396503733)
    assert not is_root_admin(1)


@pytest.mark.asyncio
async def test_unlimited_accounts(session: AsyncSession) -> None:
    repo = UserLinkedAccountRepo(session)
    owner = 900001
    for i in range(105):
        await repo.add_account(
            owner_telegram_id=owner,
            linked_telegram_id=10_000 + i,
            session_string=f"sess-{i}",
            link_method=LinkMethod.SYNC,
        )
    assert await repo.count_by_owner(owner) == 105


@pytest.mark.asyncio
async def test_root_start_uses_normal_routing(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ROOT /start da root_home emas — panel faqat /root orqali."""
    monkeypatch.setenv("ROOT_TELEGRAM_IDS", "1808327630")
    root_telegram_ids.cache_clear()
    from tgplatform.shared.config.settings import get_settings

    get_settings.cache_clear()
    from tgplatform.presentation.bot.routing import resolve_start_view

    view = await resolve_start_view(
        session, tenant_id=1, telegram_id=1808327630, lang="uz", name="Root"
    )
    assert view.view_key != "root_home"
    assert view.view_key == "intent"


@pytest.mark.asyncio
async def test_root_workspace_owner_gets_staff_home(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ROOT workspace owner bo'lsa /start → staff_home (B qarori)."""
    monkeypatch.setenv("ROOT_TELEGRAM_IDS", "1808327630")
    root_telegram_ids.cache_clear()
    from tgplatform.shared.config.settings import get_settings
    from tgplatform.shared.tenancy import TenantRepo

    get_settings.cache_clear()
    from tgplatform.presentation.bot.routing import resolve_start_view

    tenant = await TenantRepo(session).create_tenant(
        slug="rootco", name="RootCo", owner_telegram_id=1808327630
    )
    tenant.settings = {**tenant.settings, "onboarding_step": "done"}
    await session.flush()
    view = await resolve_start_view(
        session, tenant_id=tenant.id, telegram_id=1808327630, lang="uz", name="Root"
    )
    assert view.view_key == "staff_home"


@pytest.mark.asyncio
async def test_list_by_owner(session: AsyncSession) -> None:
    repo = UserLinkedAccountRepo(session)
    await repo.add_account(
        owner_telegram_id=42,
        linked_telegram_id=100,
        session_string="abc",
        phone="+998901234567",
        username="u1",
    )
    rows = await repo.list_by_owner(42)
    assert len(rows) == 1
    assert rows[0].username == "u1"
    assert await repo.count_by_owner(42) == 1


def test_local_store_per_owner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "tgplatform.modules.linked_accounts.infrastructure.local_store.LINKED_ACCOUNTS_DIR",
        tmp_path / "linked_accounts",
    )
    from tgplatform.modules.linked_accounts.infrastructure import local_store

    path = local_store.save_local_account(
        owner_telegram_id=1808327630,
        linked_telegram_id=100,
        session_string="sess-abc",
        phone="+998902336600",
        username="u1",
    )
    assert path.is_file()
    ss = local_store.load_session_string(1808327630, linked_telegram_id=100)
    assert ss == "sess-abc"
    assert len(local_store.list_owner_accounts(1808327630)) == 1
    local_store.remove_local_account(1808327630, 100)
    assert local_store.load_session_string(1808327630, linked_telegram_id=100) is None
