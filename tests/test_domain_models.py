"""Smoke test — har bir domain repo migratsiya qilingan schema'ga qarshi ishlaydi.

Agent-yaratgan barcha repolarni dinamik topib, tenant-scoped query bajaradi.
Bu fan-out natijasini (modellar + repolar to'g'ri) uchidan-uchiga isbotlaydi.
"""

from __future__ import annotations

import importlib
import inspect
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.tenancy import TenantRepo

MODULES = [
    "conversation",
    "crm",
    "moderation",
    "analytics",
    "billing",
    "content",
    "knowledge",
    "sessions",
]


def _repos_in(module_name: str) -> list[type[BaseRepository[Any]]]:
    mod = importlib.import_module(f"tgplatform.shared.models.{module_name}")
    return [
        obj
        for _, obj in inspect.getmembers(mod, inspect.isclass)
        if issubclass(obj, BaseRepository)
        and obj is not BaseRepository
        and obj.__module__ == mod.__name__
    ]


async def test_every_domain_repo_queries(session: AsyncSession) -> None:
    a = await TenantRepo(session).create_tenant(slug="z", name="Z", owner_telegram_id=1)

    checked = 0
    for module_name in MODULES:
        repos = _repos_in(module_name)
        assert repos, f"{module_name} da repo topilmadi"
        for repo_cls in repos:
            repo = repo_cls(session, tenant_id=a.id)
            rows = await repo.find()  # tenant-scoped SELECT — real schema'ga qarshi
            assert list(rows) == []
            checked += 1

    assert checked >= 25  # 8 modul, ~30 repo
