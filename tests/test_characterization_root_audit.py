"""Characterization: ROOT audit gate and audit-log writes, pinned before the L3 move.

Written against the pre-L3 code. Session and repository are fakes; no database.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, ClassVar, cast

import pytest

from tgplatform.modules.linked_accounts.application import audit
from tgplatform.modules.platform_setup.application import setup_mode
from tgplatform.shared.tenancy.models import AuditLog


class _Session:
    def __init__(self, scalar: object = None) -> None:
        self.added: list[Any] = []
        self._scalar = scalar

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def execute(self, _stmt: object) -> SimpleNamespace:
        return SimpleNamespace(scalar_one_or_none=lambda: self._scalar)


class _Repo:
    tenants: ClassVar[dict[str, object]] = {}

    def __init__(self, _session: object) -> None:
        pass

    async def get_by_slug(self, slug: str) -> object | None:
        return self.tenants.get(slug)


@pytest.fixture
def root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(audit, "is_root_admin", lambda uid: uid == 1)
    monkeypatch.setattr(audit, "TenantRepo", _Repo)
    _Repo.tenants = {}


def test_require_root_refuses_non_root(root: None) -> None:
    with pytest.raises(audit.RootForbiddenError, match="Faqat ROOT"):
        audit.require_root(2)
    audit.require_root(1)  # root passes


async def test_non_root_action_writes_nothing(root: None) -> None:
    session = _Session()
    with pytest.raises(audit.RootForbiddenError):
        await audit.log_root_action(cast(Any, session), actor_id=2, action="x")
    assert session.added == []


async def test_root_action_is_prefixed_and_defaults_payload_to_empty(root: None) -> None:
    _Repo.tenants = {setup_mode.DEFAULT_PLATFORM_SLUG: SimpleNamespace(id=7)}
    session = _Session()

    await audit.log_root_action(cast(Any, session), actor_id=1, action="unlink")

    (row,) = session.added
    assert isinstance(row, AuditLog)
    assert row.tenant_id == 7
    assert row.actor_id == 1
    assert row.action == "root.unlink"
    assert row.payload == {}


async def test_falls_back_to_platform_slug_then_first_tenant(root: None) -> None:
    _Repo.tenants = {"platform": SimpleNamespace(id=9)}
    session = _Session()
    await audit.log_root_action(cast(Any, session), actor_id=1, action="a", payload={"k": 1})
    assert session.added[0].tenant_id == 9
    assert session.added[0].payload == {"k": 1}


async def test_no_tenant_at_all_is_a_runtime_error(root: None) -> None:
    session = _Session(scalar=None)
    with pytest.raises(RuntimeError, match="bootstrap"):
        await audit.log_root_action(cast(Any, session), actor_id=1, action="a")
    assert session.added == []
