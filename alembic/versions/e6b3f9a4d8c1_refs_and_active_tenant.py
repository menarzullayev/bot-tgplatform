"""tenant_refs + ref_hits + user_active_tenant + tenants.discoverable

Revision ID: e6b3f9a4d8c1
Revises: d2a8c5f3b1e7
Create Date: 2026-06-14 07:00:00.000000
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e6b3f9a4d8c1"
down_revision: str | None = "d2a8c5f3b1e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # MUHIM: tenants jadvaliga ADD COLUMN — SQLite native ALTER bilan qiladi,
    # batch_alter_table ishlatib BO'LMAYDI: batch table-rebuild qiladi va
    # tenants'ga FK CASCADE qo'ygan barcha bolalarni (tenant_bots, contacts, ...)
    # cascade orqali yo'qotadi. ADD COLUMN uchun PG/MySQL ham native ALTER qo'llaydi.
    op.add_column(
        "tenants",
        sa.Column("discoverable", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "tenants", sa.Column("public_description", sa.String(length=256), nullable=True)
    )

    # tenant_refs
    op.create_table(
        "tenant_refs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False),
        sa.Column("token", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="default"),
        sa.Column("campaign", sa.String(length=64), nullable=True),
        sa.Column("created_by", sa.BigInteger(), nullable=False),
        sa.Column("hits_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_hit_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tenant_refs")),
        sa.UniqueConstraint("tenant_id", "token", name=op.f("uq_tenant_refs_tenant_id")),
    )
    with op.batch_alter_table("tenant_refs", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_tenant_refs_token"), ["token"], unique=False)

    # ref_hits
    op.create_table(
        "ref_hits",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False),
        sa.Column("ref_id", sa.BigInteger(), nullable=False),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "existing_contact", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column(
            "hit_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ref_id"],
            ["tenant_refs.id"],
            name=op.f("fk_ref_hits_ref_id_tenant_refs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ref_hits")),
    )
    with op.batch_alter_table("ref_hits", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_ref_hits_ref_id"), ["ref_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_ref_hits_telegram_id"), ["telegram_id"], unique=False
        )
        batch_op.create_index(batch_op.f("ix_ref_hits_hit_at"), ["hit_at"], unique=False)

    # user_active_tenant (global)
    op.create_table(
        "user_active_tenant",
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenants.id"],
            name=op.f("fk_user_active_tenant_tenant_id_tenants"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("telegram_id", name=op.f("pk_user_active_tenant")),
    )


def downgrade() -> None:
    op.drop_table("user_active_tenant")
    with op.batch_alter_table("ref_hits", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_ref_hits_hit_at"))
        batch_op.drop_index(batch_op.f("ix_ref_hits_telegram_id"))
        batch_op.drop_index(batch_op.f("ix_ref_hits_ref_id"))
    op.drop_table("ref_hits")
    with op.batch_alter_table("tenant_refs", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_tenant_refs_token"))
    op.drop_table("tenant_refs")
    op.drop_column("tenants", "public_description")
    op.drop_column("tenants", "discoverable")
