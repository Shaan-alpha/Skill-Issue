from __future__ import annotations

import secrets
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Literal

from sqlalchemy import desc, func, select
from sqlalchemy.orm import aliased

from app.db.models import Analysis, AnalysisRun, User

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

Sort = Literal["recent", "score_desc", "score_asc"]


class AnalysisNotFound(Exception):
    """Raised when an analysis id does not exist or the caller is not the owner."""


class NotOwnProfile(Exception):
    """Raised when a README badge is asked of an analysis of someone else's profile."""


def _new_slug() -> str:
    """12-char URL-safe slug (~72 bits of entropy)."""
    return secrets.token_urlsafe(9)[:12]


async def upsert_analysis(
    db: AsyncSession,
    *,
    user_id: int,
    target_login: str,
    target_github_id: int | None = None,
) -> Analysis:
    a = await db.scalar(
        select(Analysis).where(Analysis.user_id == user_id, Analysis.target_login == target_login)
    )
    if a is None:
        a = Analysis(
            user_id=user_id,
            target_login=target_login,
            target_github_id=target_github_id,
        )
        db.add(a)
        await db.flush()
        return a
    if target_github_id is not None and a.target_github_id is None:
        a.target_github_id = target_github_id
    a.updated_at = datetime.now(UTC)
    await db.flush()
    return a


async def record_run(
    db: AsyncSession,
    *,
    analysis_id: int,
    report_json: dict[str, Any],
    total_score: int,
    tier_name: str,
    scores_hash: str,
    started_at: datetime,
    completed_at: datetime,
    latency_ms: int,
) -> AnalysisRun:
    run = AnalysisRun(
        analysis_id=analysis_id,
        report_json=report_json,
        total_score=total_score,
        tier_name=tier_name,
        scores_hash=scores_hash,
        ingestion_started_at=started_at,
        ingestion_completed_at=completed_at,
        ingestion_latency_ms=latency_ms,
    )
    db.add(run)
    await db.flush()

    a = await db.get(Analysis, analysis_id)
    if a is not None:
        a.latest_run_id = run.id
        a.updated_at = datetime.now(UTC)
        await db.flush()
    return run


async def get_user_analysis_by_target(
    db: AsyncSession,
    *,
    user_id: int,
    target_login: str,
) -> Analysis | None:
    """Return the user's saved Analysis for this target, or None.

    Matches case-insensitively on target_login. v0.5.0 stored canonical
    GitHub case ('Shaan-alpha'); URL slugs usually arrive lowercased.
    """
    stmt = select(Analysis).where(
        Analysis.user_id == user_id,
        func.lower(Analysis.target_login) == target_login.lower(),
    )
    return await db.scalar(stmt)


async def _owned_analysis(db: AsyncSession, analysis_id: int, owner_id: int) -> Analysis:
    a = await db.scalar(
        select(Analysis).where(Analysis.id == analysis_id, Analysis.user_id == owner_id)
    )
    if a is None:
        raise AnalysisNotFound()
    return a


async def set_share_slug(db: AsyncSession, *, analysis_id: int, owner_id: int) -> str:
    """Make the analysis public and return its slug.

    v1.2.0 (F-09): a link revoked earlier keeps its slug, so sharing again
    restores the same address and every copy of it works again.
    """
    a = await _owned_analysis(db, analysis_id, owner_id)
    slug = a.share_slug or _new_slug()
    a.is_public = True
    a.share_slug = slug
    a.updated_at = datetime.now(UTC)
    await db.flush()
    return slug


async def revoke_share_slug(db: AsyncSession, *, analysis_id: int, owner_id: int) -> str:
    """Make a shared analysis private. Returns its slug if it was public, else "".

    Callers (v0.8.6+) use the returned slug to synchronously bust the frontend
    ISR cache tag rather than waiting for the 3600s fallback TTL. v1.2.0: the
    slug is kept, so sharing again restores the same address; only deleting
    the analysis removes it for good.
    """
    a = await _owned_analysis(db, analysis_id, owner_id)
    live_slug = a.share_slug if a.is_public and a.share_slug else ""
    a.is_public = False
    a.updated_at = datetime.now(UTC)
    await db.flush()
    return live_slug


async def set_badge_enabled(
    db: AsyncSession, *, analysis_id: int, owner: User, enabled: bool
) -> None:
    """Turn the owner's README badge on or off (v1.2.0).

    Only the analysis of the owner's own profile carries a badge: a saved
    analysis of anyone else can't put one on their profile.
    """
    a = await _owned_analysis(db, analysis_id, owner.id)
    if a.target_login.lower() != owner.github_login.lower():
        raise NotOwnProfile()
    a.badge_enabled = enabled
    a.updated_at = datetime.now(UTC)
    await db.flush()


async def get_badge_run(db: AsyncSession, login: str) -> tuple[str, int] | None:
    """The tier and score a README badge shows, or None (v1.2.0).

    Only the latest run of the person's own saved analysis counts, and only
    while its badge is on; another user's save of this login never does. Both
    logins match case-insensitively; a login GitHub has since given to someone
    else could leave two owners, so the newest run wins.
    """
    stmt = (
        select(AnalysisRun.tier_name, AnalysisRun.total_score)
        .join(Analysis, Analysis.latest_run_id == AnalysisRun.id)
        .join(User, User.id == Analysis.user_id)
        .where(
            func.lower(User.github_login) == login.lower(),
            func.lower(Analysis.target_login) == login.lower(),
            Analysis.badge_enabled.is_(True),
        )
        .order_by(desc(AnalysisRun.ingestion_completed_at))
        .limit(1)
    )
    row = (await db.execute(stmt)).first()
    return None if row is None else (row.tier_name, row.total_score)


async def delete_analysis(db: AsyncSession, *, analysis_id: int, owner_id: int) -> str | None:
    """Delete an owned analysis and its runs/narratives (DB cascade).

    Returns the slug of a live public link, so the caller can clear the
    frontend's cached share page, or None: a private or revoked link (which
    keeps its slug since v1.2.0) has no page cached to clear. Raises
    AnalysisNotFound if the id doesn't exist or isn't owned by owner_id.
    """
    a = await _owned_analysis(db, analysis_id, owner_id)
    live_slug = a.share_slug if a.is_public else None
    await db.delete(a)
    await db.flush()
    return live_slug


async def get_analysis_by_slug(db: AsyncSession, slug: str) -> Analysis | None:
    return await db.scalar(
        select(Analysis).where(Analysis.share_slug == slug, Analysis.is_public.is_(True))
    )


async def list_user_analyses(
    db: AsyncSession,
    *,
    user_id: int,
    sort: Sort = "recent",
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[tuple[Analysis, AnalysisRun | None]], int]:
    """Return (rows, total). 1-indexed pages.

    Each row is `(analysis, latest_run)` — the join is computed once at the
    DB level so the caller doesn't need to round-trip per row (v0.9.1: closes
    the /me/analyses N+1).
    """
    latest = aliased(AnalysisRun)
    base = (
        select(Analysis, latest)
        .where(Analysis.user_id == user_id)
        .join(latest, Analysis.latest_run_id == latest.id, isouter=True)
    )
    if sort == "recent":
        base = base.order_by(desc(latest.ingestion_completed_at))
    elif sort == "score_desc":
        base = base.order_by(desc(latest.total_score))
    elif sort == "score_asc":
        base = base.order_by(latest.total_score)

    total = await db.scalar(
        select(func.count()).select_from(Analysis).where(Analysis.user_id == user_id)
    )

    offset = max(0, (page - 1) * page_size)
    result = (await db.execute(base.offset(offset).limit(page_size))).all()
    return [(row[0], row[1]) for row in result], int(total or 0)
