from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import asc, func, nulls_first, select
from sqlalchemy.orm import aliased

from app.db.models import Analysis, AnalysisRun, User

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


async def iter_stale_analyses(
    db: AsyncSession,
    *,
    limit: int = 25,
    stale_after_hours: int = 24,
) -> list[Analysis]:
    """Return up to `limit` analyses whose latest run completed > N hours ago
    (or whose run set is empty).

    Live README badges come first, then analyses of the owner's own profile,
    then the rest (v1.2.0), so a badge never waits behind a backlog. Within
    each group the oldest come first, and rows with no run before any row with
    a run.
    """
    latest = aliased(AnalysisRun)
    cutoff = datetime.now(UTC) - timedelta(hours=stale_after_hours)
    stmt = (
        select(Analysis)
        .join(latest, Analysis.latest_run_id == latest.id, isouter=True)
        .join(User, User.id == Analysis.user_id)
        .where((latest.ingestion_completed_at.is_(None)) | (latest.ingestion_completed_at < cutoff))
        .order_by(
            Analysis.badge_enabled.desc(),
            (func.lower(User.github_login) == func.lower(Analysis.target_login)).desc(),
            nulls_first(asc(latest.ingestion_completed_at)),
        )
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return list(rows)
