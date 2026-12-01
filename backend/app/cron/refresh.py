from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING, Literal

import httpx
from fastapi import HTTPException

from app.cron.tokens import TokenSource, resolve_token_for_analysis
from app.persistence.refresh import iter_stale_analyses
from app.settings import settings

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.ext.asyncio import AsyncSession

    from app.db.models import Analysis
    from app.models import Report

logger = logging.getLogger(__name__)

Status = Literal[
    "succeeded",
    "not_found",
    "org_detected",
    "rate_limited",
    "timed_out",
    "unexpected_error",
]


@dataclass
class RefreshOutcome:
    analysis_id: int
    target_login: str
    owner_user_id: int
    token_source: TokenSource
    status: Status
    duration_ms: int
    error: str | None = None


@dataclass
class RefreshChunkSummary:
    processed: int = 0
    succeeded: int = 0
    skipped: int = 0
    rate_limited: int = 0
    deadline_reached: bool = False
    outcomes: list[RefreshOutcome] = field(default_factory=list)


# ---- Indirection layer so tests can monkey-patch the underlying primitives.


async def _fetch_stale_analyses(db: AsyncSession, *, limit: int) -> list[Analysis]:
    return await iter_stale_analyses(db, limit=limit)


async def _resolve_token(db: AsyncSession, analysis: Analysis) -> tuple[str, TokenSource]:
    return await resolve_token_for_analysis(db, analysis)


async def _fetch_report(username: str, *, token: str) -> Report:
    """Run the existing ingestion+scoring pipeline write-through to Layer A."""
    import json

    from app.cache.keys import NAMESPACE_REPORT, report_key
    from app.dependencies import _live_ingest, get_cache
    from app.settings import settings

    cache = get_cache()
    cache_key = report_key(username)

    class _Sess:
        access_token = token

    report = await _live_ingest(username, _Sess(), cache=cache)  # type: ignore[arg-type]

    if cache is not None:
        try:
            await cache.set_json(
                NAMESPACE_REPORT,
                cache_key,
                json.loads(report.model_dump_json()),
                ttl_seconds=settings.cache_report_ttl_seconds,
            )
        except Exception:
            logger.warning("cron: cache set failed for %s", cache_key, exc_info=True)
    return report


async def _record_run(db: AsyncSession, analysis: Analysis, report: Report, *, duration_ms: int):
    """Write a fresh AnalysisRun + update analyses.latest_run_id."""
    import hashlib
    import json
    from datetime import UTC, datetime, timedelta

    from app.persistence.analyses import record_run

    completed_at = datetime.now(UTC)
    started_at = completed_at - timedelta(milliseconds=duration_ms)
    scores_hash = hashlib.sha256(
        json.dumps(report.model_dump(mode="json"), sort_keys=True).encode("utf-8")
    ).hexdigest()
    return await record_run(
        db,
        analysis_id=analysis.id,
        report_json=report.model_dump(mode="json"),
        total_score=report.total,
        tier_name=report.tier.name,
        scores_hash=scores_hash,
        started_at=started_at,
        completed_at=completed_at,
        latency_ms=duration_ms,
    )


# ---- Public API.


def _classify(exc: BaseException) -> Status:
    """Map an ingest failure to an outcome.

    `_live_ingest` converts GitHub errors into FastAPI HTTPExceptions before the
    cron sees them, keeping the httpx error as `__cause__`. Matching only on the
    httpx type (before v1.0.13) made every outcome `unexpected_error` in
    production, and the rate-limit halt unreachable.
    """
    if isinstance(exc, HTTPException):
        if exc.status_code == 404:
            return "not_found"
        if exc.status_code == 422:
            return "org_detected"
        if isinstance(exc.detail, dict) and exc.detail.get("error") == "service_busy":
            return "rate_limited"  # the shared-token quota breaker tripped
        if isinstance(exc.__cause__, httpx.HTTPStatusError):
            return _classify(exc.__cause__)
        return "unexpected_error"
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status == 404:
            return "not_found"
        if status == 422:
            return "org_detected"
        if status == 429 or (
            status == 403 and exc.response.headers.get("X-RateLimit-Remaining") == "0"
        ):
            return "rate_limited"
    return "unexpected_error"


async def run_refresh_chunk(
    db: AsyncSession,
    *,
    limit: int = 500,
    deadline_seconds: float = 240,
    now: Callable[[], float] | None = None,
) -> RefreshChunkSummary:
    """Refresh up to `limit` stale analyses, committing each one as it lands.

    The deadline is the real bound (v1.2.0): `limit` is only a safety cap, so a
    run refreshes as many as fit instead of a fixed 25. Committing per row means
    a run cut short keeps what it finished, and no owner's row stays locked for
    the whole run (badge owners and own profiles go first).

    `now` is injectable for tests — defaults to time.monotonic.
    """
    clock = now or time.monotonic
    started = clock()
    summary = RefreshChunkSummary()

    rows = await _fetch_stale_analyses(db, limit=limit)
    for analysis in rows:
        # Check budget BEFORE attempting the row.
        if clock() - started >= deadline_seconds:
            summary.deadline_reached = True
            break

        # Plain values: a row that fails to save rolls back its savepoint,
        # which expires that row's ORM object.
        analysis_id, target, owner_id = analysis.id, analysis.target_login, analysis.user_id
        summary.processed += 1
        token, source = await _resolve_token(db, analysis)
        iter_start = clock()

        outcome = partial(
            RefreshOutcome,
            analysis_id=analysis_id,
            target_login=target,
            owner_user_id=owner_id,
            token_source=source,
        )

        # A live analysis's time limit, cut to what is left of the run: a slow
        # row is skipped rather than the reason the function is killed.
        row_seconds = min(
            settings.analyze_ingest_deadline_seconds,
            deadline_seconds - (iter_start - started),
        )
        # Isolate every per-row failure; cancellation propagates, and a rate
        # limit is the only failure that ends the chunk.
        try:
            report = await asyncio.wait_for(
                _fetch_report(target, token=token), timeout=max(row_seconds, 0)
            )
        except TimeoutError:
            summary.outcomes.append(
                outcome(status="timed_out", duration_ms=int((clock() - iter_start) * 1000))
            )
            summary.skipped += 1
            logger.warning("cron refresh timed out target=%s analysis_id=%d", target, analysis_id)
            continue
        except Exception as exc:
            outcome_status = _classify(exc)
            duration_ms = int((clock() - iter_start) * 1000)
            summary.outcomes.append(
                outcome(status=outcome_status, duration_ms=duration_ms, error=str(exc)[:200])
            )
            if outcome_status == "rate_limited":
                summary.rate_limited += 1
                logger.error("cron rate_limit_cliff after %d analyses", summary.succeeded)
                break
            summary.skipped += 1
            logger.warning(
                "cron refresh skipped target=%s analysis_id=%d status=%s",
                target,
                analysis_id,
                outcome_status,
            )
            continue

        duration_ms = int((clock() - iter_start) * 1000)
        try:
            async with db.begin_nested():
                await _record_run(db, analysis, report, duration_ms=duration_ms)
            await db.commit()
        except Exception:
            logger.exception("cron record_run failed for analysis_id=%d", analysis_id)
            summary.outcomes.append(
                outcome(
                    status="unexpected_error", duration_ms=duration_ms, error="record_run failed"
                )
            )
            summary.skipped += 1
            continue

        summary.succeeded += 1
        summary.outcomes.append(outcome(status="succeeded", duration_ms=duration_ms))

    return summary
