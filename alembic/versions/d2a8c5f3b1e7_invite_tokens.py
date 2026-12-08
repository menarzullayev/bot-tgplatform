"""invite_tokens

Revision ID: d2a8c5f3b1e7
Revises: c4f1a7b9e2d0
Create Date: 2026-06-14 06:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d2a8c5f3b1e7"
down_revision: str | None = "c4f1a7b9e2d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "invite_tokens",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("tenant_id", sa.BigInteger(), nullable=False),
        sa.Column("token", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_by", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("used_by", sa.BigInteger(), nullable=True),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invite_tokens")),
        sa.UniqueConstraint("tenant_id", "token", name=op.f("uq_invite_tokens_tenant_id")),
    )
    with op.batch_alter_table("invite_tokens", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_invite_tokens_token"), ["token"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("invite_tokens", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_invite_tokens_token"))
    op.drop_table("invite_tokens")
