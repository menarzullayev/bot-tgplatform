"""Revision ID: b7a4c2d1e9f0
Revises: f8c2e1a9b3d5
Create Date: 2026-06-14 16:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7a4c2d1e9f0"
down_revision: str | None = "f8c2e1a9b3d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_linked_accounts",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("owner_telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("linked_telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("phone_masked", sa.String(length=32), nullable=True),
        sa.Column("username", sa.String(length=64), nullable=True),
        sa.Column("first_name", sa.String(length=128), nullable=True),
        sa.Column("label", sa.String(length=64), nullable=True),
        sa.Column("session_string_enc", sa.Text(), nullable=False),
        sa.Column("media_chat_id", sa.BigInteger(), nullable=True),
        sa.Column("media_chat_username", sa.String(length=64), nullable=True),
        sa.Column("is_premium", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "link_method",
            sa.Enum("QR", "PHONE", "SYNC", name="linkmethod", native_enum=False),
            nullable=False,
        ),
        sa.Column("last_health_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_linked_accounts")),
        sa.UniqueConstraint(
            "owner_telegram_id",
            "linked_telegram_id",
            name=op.f("uq_user_linked_accounts_owner_linked"),
        ),
    )
    with op.batch_alter_table("user_linked_accounts", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_user_linked_accounts_owner_telegram_id"),
            ["owner_telegram_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_user_linked_accounts_linked_telegram_id"),
            ["linked_telegram_id"],
            unique=False,
        )


def downgrade() -> None:
    op.drop_table("user_linked_accounts")
