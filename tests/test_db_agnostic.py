"""DB-agnostik upsert helper testi (SQLite; CI'da PG/MySQL matritsa ham)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.db.repository import BaseRepository
from tgplatform.shared.tenancy import TenantRepo, UserRole
from tgplatform.shared.tenancy.models import TenantUser


class TenantUserRepo(BaseRepository[TenantUser]):
    model = TenantUser


async def test_upsert_insert_then_update(session: AsyncSession) -> None:
    a = await TenantRepo(session).create_tenant(slug="up", name="Up", owner_telegram_id=1)
    repo = TenantUserRepo(session, tenant_id=a.id)

    # 1-marta: insert
    await repo.upsert(
        {"telegram_id": 999, "username": "first", "role": UserRole.OPERATOR},
        index_elements=["telegram_id"],
        update_cols=["username"],
    )
    # 2-marta: bir xil kalit → update (INSERT OR REPLACE / ON CONFLICT qo'lda emas)
    await repo.upsert(
        {"telegram_id": 999, "username": "second", "role": UserRole.OPERATOR},
        index_elements=["telegram_id"],
        update_cols=["username"],
    )
    await session.flush()

    rows = await repo.find(TenantUser.telegram_id == 999)
    assert len(rows) == 1
    assert rows[0].username == "second"
