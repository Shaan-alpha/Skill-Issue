"""GET /badge/<login>.svg: the README badge (v1.2.0).

GitHub fetches README images through its own proxy, from addresses it shares
with every other README, so this route has no rate limiter, never analyses,
never calls GitHub and never writes. It reads one row of stored data and always
answers with an image: a broken image in someone's README is the failure that
matters.
"""

from __future__ import annotations

import asyncio
import logging
import re

from fastapi import APIRouter, HTTPException, Response

from app.badge.svg import data_badge, neutral_badge
from app.db.engine import SessionLocal
from app.persistence.analyses import get_badge_run

logger = logging.getLogger(__name__)

router = APIRouter(tags=["badge"])

# GitHub logins: 1-39 letters, digits and single hyphens, no hyphen at either end.
_LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}")

# A tier changes slowly: GitHub's proxy and browsers keep a data badge 5
# minutes and the CDN 10, so turning it off shows within about 15; the neutral
# badge is kept a minute at each, so turning it on shows within about 2. The
# CDN lifetime rides in X-Badge-CDN-Max-Age, which the frontend route sets as
# its own Vercel-CDN-Cache-Control: Vercel's edge strips that header itself on
# the way back to the route, and the route's answer is the one worth caching.
_DATA = {"Cache-Control": "max-age=300", "X-Badge-CDN-Max-Age": "600"}
_NEUTRAL = {"Cache-Control": "max-age=60", "X-Badge-CDN-Max-Age": "60"}
# A failure is never cached, so the real badge returns on the next request.
_FAILED = {"Cache-Control": "no-store"}
# The frontend gives up after 5 s; a lookup past this answers as a failure
# instead of holding a connection for nobody.
_LOOKUP_SECONDS = 3.0


def _svg(body: str, headers: dict[str, str]) -> Response:
    return Response(content=body, media_type="image/svg+xml", headers=headers)


# The whole file name is the parameter: a `{login}.svg` route can't match an
# empty login, which would answer `/badge/.svg` with JSON instead of an image.
@router.get("/badge/{file}")
async def readme_badge(file: str) -> Response:
    if not file.endswith(".svg"):
        raise HTTPException(status_code=404, detail={"error": "not_found"})
    login = file.removesuffix(".svg")
    if not _LOGIN.fullmatch(login):
        return _svg(neutral_badge(), _NEUTRAL)
    try:
        # Its own session, not the DbSession dependency: a missing, failing or
        # hanging database must still yield an image.
        async with SessionLocal() as db:
            found = await asyncio.wait_for(get_badge_run(db, login), timeout=_LOOKUP_SECONDS)
    except Exception:
        logger.warning("badge.lookup_failed", exc_info=True)
        return _svg(neutral_badge(), _FAILED)
    if found is None:
        return _svg(neutral_badge(), _NEUTRAL)
    tier, total = found
    return _svg(data_badge(tier, total), _DATA)
