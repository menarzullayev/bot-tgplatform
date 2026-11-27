"""knowledge — AI bilim bazasi (RAG).

Ikki jadval:
- KbDocument: bilim manbasi (doc/faq/url), indekslash holati bilan.
- KbChunk: hujjat bo'laklari + embedding (hozircha JSON list[float], keyin pgvector).

Hammasi tenant-scoped — har bir tenant o'z bilim bazasiga ega.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from tgplatform.core.db.base import Base
from tgplatform.core.db.repository import BaseRepository
from tgplatform.core.db.types import BigIntPK, JSONType, TimestampMixin, str_enum
from tgplatform.core.tenancy.mixins import TenantScopedMixin


class KbSourceType(StrEnum):
    DOC = "doc"
    FAQ = "faq"
    URL = "url"


class KbDocumentStatus(StrEnum):
    PENDING = "pending"
    INDEXED = "indexed"
    FAILED = "failed"


class KbDocument(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "kb_document"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    source_type: Mapped[KbSourceType] = mapped_column(
        str_enum(KbSourceType), nullable=False
    )
    title: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    source_ref: Mapped[str | None] = mapped_column(sa.String(512), nullable=True)
    status: Mapped[KbDocumentStatus] = mapped_column(
        str_enum(KbDocumentStatus),
        default=KbDocumentStatus.PENDING,
        nullable=False,
    )


class KbChunk(TimestampMixin, TenantScopedMixin, Base):
    __tablename__ = "kb_chunk"
    __table_args__ = (
        sa.UniqueConstraint(
            "tenant_id", "document_id", "ordinal", name="uq_kb_chunk_doc_ordinal"
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    document_id: Mapped[int] = mapped_column(
        sa.ForeignKey("kb_document.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    ordinal: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    embedding: Mapped[list[Any]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    token_count: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)


class KbDocumentRepo(BaseRepository[KbDocument]):
    model = KbDocument

    async def get_by_status(
        self, status: KbDocumentStatus
    ) -> Sequence[KbDocument]:
        return await self.find(KbDocument.status == status)


class KbChunkRepo(BaseRepository[KbChunk]):
    model = KbChunk

    async def get_for_document(self, document_id: int) -> Sequence[KbChunk]:
        return await self.find(KbChunk.document_id == document_id)
