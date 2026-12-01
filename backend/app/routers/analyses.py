from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status

from app.auth.dependencies import require_trusted_origin, require_user
from app.db.models import User
from app.db.session import DbSession
from app.persistence.analyses import (
    AnalysisNotFound,
    NotOwnProfile,
    delete_analysis,
    revoke_share_slug,
    set_badge_enabled,
    set_share_slug,
)
from app.settings import settings
from app.share.webhook import revalidate_share_slug

router = APIRouter(prefix="/analyses", tags=["analyses"])


def _public_share_url(slug: str) -> str:
    """Construct the public-facing share URL on the frontend origin.

    Uses CORS_ALLOW_ORIGINS as the source of truth — that env var holds the
    frontend origin(s) by definition. The previous implementation derived
    the base from OAUTH_REDIRECT_URL, which on multi-service Vercel deploys
    includes the `/_/backend` service prefix and ended up pointing the share
    URL at the backend's raw JSON endpoint instead of the frontend page.
    """
    origins = [o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()]
    base = origins[0] if origins else ""
    return f"{base}/share/{slug}"


@router.post("/{analysis_id}/share")
async def share_analysis(
    analysis_id: int,
    background_tasks: BackgroundTasks,
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
    _origin: Annotated[None, Depends(require_trusted_origin)],
) -> dict[str, Any]:
    try:
        slug = await set_share_slug(db, analysis_id=analysis_id, owner_id=user.id)
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=403, detail={"error": "not_owner_or_missing"}) from exc
    # Clear the slug's cached page: sharing a revoked link again restores the
    # same slug, whose page may still be cached as the revoke's 404.
    background_tasks.add_task(revalidate_share_slug, slug)
    return {"share_slug": slug, "share_url": _public_share_url(slug)}


@router.delete("/{analysis_id}/share", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_share(
    analysis_id: int,
    background_tasks: BackgroundTasks,
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
    _origin: Annotated[None, Depends(require_trusted_origin)],
) -> Response:
    try:
        revoked_slug = await revoke_share_slug(db, analysis_id=analysis_id, owner_id=user.id)
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=403, detail={"error": "not_owner_or_missing"}) from exc
    # Clear the frontend's cached page for the revoked link so its next
    # request 404s with no stale window.
    if revoked_slug:
        background_tasks.add_task(revalidate_share_slug, revoked_slug)
    return Response(status_code=204)


async def _set_badge(db: DbSession, analysis_id: int, user: User, *, enabled: bool) -> None:
    try:
        await set_badge_enabled(db, analysis_id=analysis_id, owner=user, enabled=enabled)
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=403, detail={"error": "not_owner_or_missing"}) from exc
    except NotOwnProfile as exc:
        raise HTTPException(status_code=403, detail={"error": "not_own_profile"}) from exc


@router.post("/{analysis_id}/badge")
async def turn_badge_on(
    analysis_id: int,
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
    _origin: Annotated[None, Depends(require_trusted_origin)],
) -> dict[str, Any]:
    """v1.2.0: the owner's README badge shows their tier and score from now on."""
    await _set_badge(db, analysis_id, user, enabled=True)
    return {"badge_enabled": True}


@router.delete("/{analysis_id}/badge", status_code=status.HTTP_204_NO_CONTENT)
async def turn_badge_off(
    analysis_id: int,
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
    _origin: Annotated[None, Depends(require_trusted_origin)],
) -> Response:
    """v1.2.0: the badge goes back to "analyze →" (caches can keep the tier ~15 min)."""
    await _set_badge(db, analysis_id, user, enabled=False)
    return Response(status_code=204)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis_route(
    analysis_id: int,
    background_tasks: BackgroundTasks,
    db: DbSession,
    user: Annotated[User, Depends(require_user)],
    _origin: Annotated[None, Depends(require_trusted_origin)],
) -> Response:
    try:
        live_slug = await delete_analysis(db, analysis_id=analysis_id, owner_id=user.id)
    except AnalysisNotFound as exc:
        raise HTTPException(status_code=403, detail={"error": "not_owner_or_missing"}) from exc
    if live_slug:
        # Its link was live: clear the share page so the slug 404s.
        background_tasks.add_task(revalidate_share_slug, live_slug)
    return Response(status_code=204)
