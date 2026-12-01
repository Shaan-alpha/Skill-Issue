"""analyses.badge_enabled: the opt-in README badge (v1.2.0)

A README badge shows its owner's tier and score only while this is on. It
defaults to off, so no badge goes live without its owner turning it on: a
badge with data would reveal that the person uses Skill Issue, which their
public report page doesn't.

Additive: the running release ignores the column, so it is applied before the
deploy that reads it.

Revision ID: 20261202_0003
Revises: 20260525_0002
Create Date: 2026-12-02 12:00:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261202_0003"
down_revision = "20260525_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "analyses",
        sa.Column("badge_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    # The badge route has no rate limiter, so its lookup reads an index rather
    # than scanning analyses. Built empty: no badge is on yet.
    op.create_index(
        "idx_analyses_badge_target",
        "analyses",
        [sa.text("lower(target_login)")],
        postgresql_where=sa.text("badge_enabled IS TRUE"),
    )


def downgrade() -> None:
    op.drop_index("idx_analyses_badge_target", table_name="analyses")
    op.drop_column("analyses", "badge_enabled")
