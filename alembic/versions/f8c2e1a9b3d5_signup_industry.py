"""signup_requests.industry

Revision ID: f8c2e1a9b3d5
Revises: e6b3f9a4d8c1
Create Date: 2026-06-14 08:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f8c2e1a9b3d5"
down_revision: str | None = "e6b3f9a4d8c1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Native ADD COLUMN — batch_alter_table ishlatish XAVFLI emas bu yerda
    # (signup_requests parent emas), ammo izchillik uchun native ishlatamiz.
    op.add_column("signup_requests", sa.Column("industry", sa.String(length=32), nullable=True))


def downgrade() -> None:
    op.drop_column("signup_requests", "industry")
