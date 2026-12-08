"""BaseRepository — tenant-xavfsizlik choke point + DB-agnostik upsert.

Ikki vazifa (loyihaga xos):
1. TENANT XAVFSIZLIK: tenant-scoped repo har query'ga `tenant_id` filtrini avtomatik
   qo'shadi va write'da stamp qiladi. Handler cross-tenant query yoza OLMAYDI.
2. DIALEKT HELPER: upsert() yagona joyda dialektga qarab ishlaydi — app kodida
   hech qachon `INSERT OR REPLACE`/`ON CONFLICT` qo'lda yozilmaydi.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from tgplatform.shared.db.base import Base


class TenantLeakError(RuntimeError):
    """Tenant-scoped repo tenant_id'siz yaratildi — cross-tenant sizish xavfi."""


class BaseRepository[T: Base]:
    model: type[T]
    #: Tenant-scoped modellar uchun True (default). Platforma-darajadagi jadvallar
    #: (tenants) uchun subklassda False qilinadi.
    tenant_scoped: bool = True

    def __init__(self, session: AsyncSession, tenant_id: int | None = None) -> None:
        if self.tenant_scoped and tenant_id is None:
            raise TenantLeakError(f"{type(self).__name__} tenant-scoped, lekin tenant_id berilmadi")
        self.session = session
        self.tenant_id = tenant_id

    # ─── scoping ───
    def _scope[*Ts](self, stmt: sa.Select[*Ts]) -> sa.Select[*Ts]:
        # getattr: generic model type has no tenant_id; models without it are not scoped.
        tenant_col = getattr(self.model, "tenant_id", None)
        if self.tenant_scoped and tenant_col is not None:
            stmt = stmt.where(tenant_col == self.tenant_id)
        return stmt

    def _stamp(self, values: dict[str, Any]) -> dict[str, Any]:
        if self.tenant_scoped and hasattr(self.model, "tenant_id"):
            values = {**values, "tenant_id": self.tenant_id}
        return values

    # ─── reads ───
    async def get(self, pk: Any) -> T | None:
        obj = await self.session.get(self.model, pk)
        if obj is None:
            return None
        if self.tenant_scoped and getattr(obj, "tenant_id", None) != self.tenant_id:
            return None  # boshqa tenant'niki — ko'rinmaydi
        return obj

    async def find(self, *where: sa.ColumnElement[bool], limit: int | None = None) -> Sequence[T]:
        stmt = self._scope(sa.select(self.model))
        for clause in where:
            stmt = stmt.where(clause)
        if limit is not None:
            stmt = stmt.limit(limit)
        rows: Sequence[T] = (await self.session.execute(stmt)).scalars().all()
        return rows

    # ─── writes ───
    async def add(self, **values: Any) -> T:
        obj = self.model(**self._stamp(values))
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def upsert(
        self,
        values: dict[str, Any],
        *,
        index_elements: list[str],
        update_cols: list[str],
    ) -> None:
        """DB-agnostik upsert. tenant_id avtomatik qo'shiladi va konflikt kalitiga kiritiladi."""
        values = self._stamp(values)
        if (
            self.tenant_scoped
            and hasattr(self.model, "tenant_id")
            and "tenant_id" not in index_elements
        ):
            index_elements = ["tenant_id", *index_elements]

        dialect = self.session.get_bind().dialect.name
        if dialect == "postgresql":
            pg_stmt = pg_insert(self.model).values(**values)
            await self.session.execute(
                pg_stmt.on_conflict_do_update(
                    index_elements=index_elements,
                    set_={c: getattr(pg_stmt.excluded, c) for c in update_cols},
                )
            )
        elif dialect == "sqlite":
            sl_stmt = sqlite_insert(self.model).values(**values)
            await self.session.execute(
                sl_stmt.on_conflict_do_update(
                    index_elements=index_elements,
                    set_={c: getattr(sl_stmt.excluded, c) for c in update_cols},
                )
            )
        elif dialect == "mysql":
            my_stmt = mysql_insert(self.model).values(**values)
            await self.session.execute(
                my_stmt.on_duplicate_key_update(
                    **{c: getattr(my_stmt.inserted, c) for c in update_cols}
                )
            )
        else:  # pragma: no cover
            raise NotImplementedError(f"upsert qo'llab-quvvatlanmaydi: {dialect}")

    async def delete(self, obj: T) -> None:
        if self.tenant_scoped and getattr(obj, "tenant_id", None) != self.tenant_id:
            raise TenantLeakError("boshqa tenant obyektini o'chirib bo'lmaydi")
        await self.session.delete(obj)
