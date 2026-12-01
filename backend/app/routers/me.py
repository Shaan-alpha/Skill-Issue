from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select

from app.auth.dependencies import require_user
from app.db.models import Analysis, User
from app.db.session import DbSession
from app.persistence.analyses import get_user_analysis_by_target, list_user_analyses

router = APIRouter(tags=["me"])

# 200,000 analyses at 20 a page. Without a ceiling an 18-digit page pushed the
# offset past Postgres's int64 range: a DataError, so a 500.
MAX_HISTORY_PAGE = 10_000


@router.get("/me")
async def me(
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
) -> dict[str, Any]:
    count = await db.scalar(
        select(func.count()).select_from(Analysis).where(Analysis.user_id == user.id)
    )
    return {
        "user": {
            "id": user.id,
            "login": user.github_login,
            "name": user.name,
            "avatar_url": user.avatar_url,
        },
        "counts": {"analyses": int(count or 0)},
    }


@router.get("/me/analyses")
async def my_analyses(
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
    sort: Literal["recent", "score_desc", "score_asc"] = Query("recent"),
    page: int = Query(1, ge=1, le=MAX_HISTORY_PAGE),
) -> dict[str, Any]:
    rows, total = await list_user_analyses(db, user_id=user.id, sort=sort, page=page, page_size=20)
    serialised: list[dict[str, Any]] = []
    for a, run in rows:
        serialised.append(
            {
                "id": a.id,
                "target_login": a.target_login,
                "is_public": a.is_public,
                "share_slug": a.share_slug,
                "badge_enabled": a.badge_enabled,
                "latest_run": None
                if run is None
                else {
                    "total_score": run.total_score,
                    "tier_name": run.tier_name,
                    "completed_at": run.ingestion_completed_at.isoformat(),
                },
            }
        )
    return {"analyses": serialised, "page": page, "total": total}


@router.get("/me/analyses/by-target/{login}")
async def my_analysis_of(
    login: str,
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
) -> dict[str, Any]:
    """The signed-in user's saved analysis of one profile (v1.2.0).

    The report page asks this directly: scanning the first page of
    /me/analyses missed the analysis past someone's 20 most recent.
    """
    a = await get_user_analysis_by_target(db, user_id=user.id, target_login=login)
    if a is None:
        raise HTTPException(status_code=404, detail={"error": "not_found"})
    return {
        "id": a.id,
        "target_login": a.target_login,
        "is_public": a.is_public,
        "share_slug": a.share_slug,
        "badge_enabled": a.badge_enabled,
    }
