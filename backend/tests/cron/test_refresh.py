from __future__ import annotations

import asyncio
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app.cron import refresh as refresh_module
from app.cron.refresh import RefreshChunkSummary, run_refresh_chunk
from app.cron.tokens import TokenSource
from app.ingestion.profile import NotAnIndividualError


def _stub_analysis(analysis_id: int, target: str = "octocat", user_id: int = 1):
    return SimpleNamespace(id=analysis_id, target_login=target, user_id=user_id)


def _stub_report(target: str = "octocat", score: int = 50):
    return SimpleNamespace(
        username=target,
        total=score,
        tier=SimpleNamespace(name="Hobbyist"),
        model_dump=lambda mode="json": {"username": target, "total": score},
    )


class _FakeClock:
    def __init__(self, start: float = 0.0, step: float = 1.0):
        self.now = start
        self.step = step

    def __call__(self) -> float:
        v = self.now
        self.now += self.step
        return v


@pytest.fixture
def stub_db():
    """A no-op AsyncSession stub. Tests inject the data they need via mock returns."""
    return SimpleNamespace(
        commit=AsyncMock(return_value=None),
        flush=AsyncMock(return_value=None),
        execute=AsyncMock(),
        scalar=AsyncMock(),
        add=lambda *_args, **_kwargs: None,
        get=AsyncMock(),
        begin_nested=nullcontext,
    )


async def test_happy_path_three_rows_all_succeed(stub_db, monkeypatch):
    rows = [_stub_analysis(i, target=f"target-{i}") for i in (1, 2, 3)]

    monkeypatch.setattr(
        "app.cron.refresh._fetch_stale_analyses",
        AsyncMock(return_value=rows),
    )
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.USER_SESSION)),
    )
    monkeypatch.setattr(
        "app.cron.refresh._fetch_report",
        AsyncMock(side_effect=lambda username, **_: _stub_report(username)),
    )
    record = AsyncMock(return_value=SimpleNamespace(id=99))
    monkeypatch.setattr("app.cron.refresh._record_run", record)

    summary: RefreshChunkSummary = await run_refresh_chunk(
        stub_db, limit=10, deadline_seconds=10, now=_FakeClock(step=0.1)
    )

    assert summary.processed == 3
    assert summary.succeeded == 3
    assert summary.skipped == 0
    assert summary.rate_limited == 0
    assert summary.deadline_reached is False
    assert {o.status for o in summary.outcomes} == {"succeeded"}
    assert record.await_count == 3


async def test_the_default_run_is_bound_by_its_deadline_not_25(stub_db, monkeypatch):
    """v1.2.0: a run refreshes as many stale analyses as fit its deadline."""
    rows = [_stub_analysis(i, target=f"target-{i}") for i in range(30)]
    fetch = AsyncMock(return_value=rows)
    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", fetch)
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.USER_SESSION)),
    )
    monkeypatch.setattr(
        "app.cron.refresh._fetch_report",
        AsyncMock(side_effect=lambda username, **_: _stub_report(username)),
    )
    monkeypatch.setattr(
        "app.cron.refresh._record_run", AsyncMock(return_value=SimpleNamespace(id=99))
    )

    summary = await run_refresh_chunk(stub_db, deadline_seconds=240, now=_FakeClock(step=0.1))

    assert fetch.await_args.kwargs["limit"] == 500
    assert summary.succeeded == 30
    assert summary.deadline_reached is False


async def test_per_row_exception_is_isolated(stub_db, monkeypatch):
    rows = [_stub_analysis(i, target=f"t-{i}") for i in (1, 2, 3)]

    async def _maybe_explode(username: str, **_):
        if username == "t-2":
            raise RuntimeError("boom")
        return _stub_report(username)

    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.APP_FALLBACK)),
    )
    monkeypatch.setattr("app.cron.refresh._fetch_report", AsyncMock(side_effect=_maybe_explode))
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    summary = await run_refresh_chunk(
        stub_db, limit=10, deadline_seconds=10, now=_FakeClock(step=0.1)
    )

    assert summary.processed == 3
    assert summary.succeeded == 2
    assert summary.skipped == 1
    statuses = [o.status for o in summary.outcomes]
    assert statuses == ["succeeded", "unexpected_error", "succeeded"]


async def test_rate_limit_cliff_stops_chunk(stub_db, monkeypatch):
    rows = [_stub_analysis(i, target=f"t-{i}") for i in (1, 2, 3)]

    async def _maybe_429(username: str, **_):
        if username == "t-2":
            resp = httpx.Response(403, headers={"X-RateLimit-Remaining": "0"})
            raise httpx.HTTPStatusError(
                "rate limit", request=httpx.Request("GET", "/x"), response=resp
            )
        return _stub_report(username)

    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.APP_FALLBACK)),
    )
    monkeypatch.setattr("app.cron.refresh._fetch_report", AsyncMock(side_effect=_maybe_429))
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    summary = await run_refresh_chunk(
        stub_db, limit=10, deadline_seconds=10, now=_FakeClock(step=0.1)
    )

    assert summary.rate_limited == 1
    assert summary.succeeded == 1  # first row finished before the cliff
    assert summary.processed == 2  # third row never attempted
    assert summary.outcomes[-1].status == "rate_limited"


async def test_github_404_is_warn_skip(stub_db, monkeypatch):
    rows = [_stub_analysis(1, target="ghost-user")]

    async def _404(username: str, **_):
        resp = httpx.Response(404)
        raise httpx.HTTPStatusError("not found", request=httpx.Request("GET", "/x"), response=resp)

    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.APP_FALLBACK)),
    )
    monkeypatch.setattr("app.cron.refresh._fetch_report", AsyncMock(side_effect=_404))
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    summary = await run_refresh_chunk(
        stub_db, limit=10, deadline_seconds=10, now=_FakeClock(step=0.1)
    )

    assert summary.skipped == 1
    assert summary.succeeded == 0
    assert summary.outcomes[0].status == "not_found"


async def test_deadline_guard_exits_cleanly(stub_db, monkeypatch):
    rows = [_stub_analysis(i, target=f"t-{i}") for i in range(1, 6)]

    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.APP_FALLBACK)),
    )
    monkeypatch.setattr(
        "app.cron.refresh._fetch_report",
        AsyncMock(side_effect=lambda username, **_: _stub_report(username)),
    )
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    # Each iteration consumes 3 clock calls (budget check + iter_start +
    # duration end). step=25, deadline=240 -> 3 iters succeed using 9 calls
    # of 25 = 225s; 4th iter's budget check at t=250 trips the deadline.
    summary = await run_refresh_chunk(
        stub_db, limit=10, deadline_seconds=240, now=_FakeClock(start=0, step=25)
    )

    assert summary.deadline_reached is True
    assert summary.succeeded == 3
    assert summary.processed == 3


def _github_error(status: int, headers: dict | None = None) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://api.github.com/users/octocat")
    response = httpx.Response(status, request=request, headers=headers or {})
    return httpx.HTTPStatusError(str(status), request=request, response=response)


async def _run_through_real_ingest(monkeypatch, ingest_error: BaseException):
    """Drive the chunk through the production path, `_fetch_report` into
    `_live_ingest`, stubbing only the GitHub-facing call, so the exception the
    cron sees is exactly the one production raises. (The older tests stub
    `_fetch_report` itself with a raw httpx error, which production never
    raises: `_live_ingest` converts it to an HTTPException first.)"""
    stale = [_stub_analysis(i, target=f"user{i}") for i in range(1, 4)]
    monkeypatch.setattr(refresh_module, "_fetch_stale_analyses", AsyncMock(return_value=stale))
    monkeypatch.setattr(
        refresh_module, "_resolve_token", AsyncMock(return_value=("tok", TokenSource.USER_SESSION))
    )
    monkeypatch.setattr("app.dependencies.ingest_profile", AsyncMock(side_effect=ingest_error))
    return await run_refresh_chunk(AsyncMock())


async def test_a_spent_token_halts_the_chunk_through_the_real_path(monkeypatch):
    summary = await _run_through_real_ingest(
        monkeypatch, _github_error(403, {"X-RateLimit-Remaining": "0"})
    )
    assert summary.rate_limited == 1
    assert summary.processed == 1
    assert summary.outcomes[0].status == "rate_limited"


async def test_a_missing_user_is_not_found_through_the_real_path(monkeypatch):
    summary = await _run_through_real_ingest(monkeypatch, _github_error(404))
    assert [o.status for o in summary.outcomes] == ["not_found"] * 3


async def test_an_organisation_is_org_detected_through_the_real_path(monkeypatch):
    summary = await _run_through_real_ingest(monkeypatch, NotAnIndividualError("an Organization"))
    assert [o.status for o in summary.outcomes] == ["org_detected"] * 3


async def test_cancellation_is_not_swallowed(monkeypatch):
    stale = [_stub_analysis(1), _stub_analysis(2)]
    monkeypatch.setattr(refresh_module, "_fetch_stale_analyses", AsyncMock(return_value=stale))
    monkeypatch.setattr(
        refresh_module, "_resolve_token", AsyncMock(return_value=("tok", TokenSource.USER_SESSION))
    )
    monkeypatch.setattr(
        refresh_module, "_fetch_report", AsyncMock(side_effect=asyncio.CancelledError())
    )
    with pytest.raises(asyncio.CancelledError):
        await run_refresh_chunk(AsyncMock())


# --- v1.2.0: a run that fills its deadline commits as it goes ------------------


def _refresh_stubs(monkeypatch, fetch_report) -> None:
    monkeypatch.setattr(
        "app.cron.refresh._resolve_token",
        AsyncMock(return_value=("tok", TokenSource.APP_FALLBACK)),
    )
    monkeypatch.setattr("app.cron.refresh._fetch_report", fetch_report)


async def test_each_refreshed_row_is_committed_as_it_goes(stub_db, monkeypatch):
    """A run killed at the function's limit keeps every row it finished, and no
    owner's row stays locked for the whole run."""
    rows = [_stub_analysis(i, target=f"t-{i}") for i in (1, 2, 3)]
    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))
    _refresh_stubs(monkeypatch, AsyncMock(side_effect=lambda username, **_: _stub_report(username)))
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    summary = await run_refresh_chunk(stub_db, deadline_seconds=60)

    assert summary.succeeded == 3
    assert stub_db.commit.await_count == 3


async def test_a_row_past_its_time_limit_is_skipped_and_the_run_goes_on(stub_db, monkeypatch):
    rows = [_stub_analysis(i, target=f"t-{i}") for i in (1, 2, 3)]
    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))
    monkeypatch.setattr("app.cron.refresh.settings.analyze_ingest_deadline_seconds", 0.05)

    async def slow_second(username: str, **_):
        if username == "t-2":
            await asyncio.sleep(5)
        return _stub_report(username)

    _refresh_stubs(monkeypatch, slow_second)
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    started = asyncio.get_running_loop().time()
    summary = await run_refresh_chunk(stub_db, deadline_seconds=60)

    assert asyncio.get_running_loop().time() - started < 2
    assert [o.status for o in summary.outcomes] == ["succeeded", "timed_out", "succeeded"]
    assert (summary.succeeded, summary.skipped) == (2, 1)


async def test_a_row_never_runs_past_the_runs_deadline(stub_db, monkeypatch):
    rows = [_stub_analysis(i, target=f"t-{i}") for i in (1, 2)]
    monkeypatch.setattr("app.cron.refresh._fetch_stale_analyses", AsyncMock(return_value=rows))

    async def hangs(username: str, **_):
        await asyncio.sleep(30)

    _refresh_stubs(monkeypatch, hangs)
    monkeypatch.setattr("app.cron.refresh._record_run", AsyncMock(return_value=None))

    started = asyncio.get_running_loop().time()
    summary = await run_refresh_chunk(stub_db, deadline_seconds=0.3)

    assert asyncio.get_running_loop().time() - started < 2
    assert summary.outcomes[0].status == "timed_out"
    assert summary.deadline_reached is True


async def test_a_row_that_fails_to_save_keeps_the_rows_around_it(db, monkeypatch):
    """A database error saving one row rolls back only that row: the rows before
    and after it are saved, and the run carries on."""
    from sqlalchemy import select, text
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.db.models import Analysis, AnalysisRun, User
    from app.persistence.analyses import upsert_analysis

    user = User(github_id=1, github_login="owner")
    db.add(user)
    await db.flush()
    for target in ("t-1", "t-2", "t-3"):
        await upsert_analysis(db, user_id=user.id, target_login=target)
    await db.commit()

    _refresh_stubs(monkeypatch, AsyncMock(side_effect=lambda username, **_: _stub_report(username)))
    real_record = refresh_module._record_run

    async def fails_on_t2(session, analysis, report, *, duration_ms):
        if analysis.target_login == "t-2":
            await session.execute(text("SELECT 1/0"))  # a real database error
        return await real_record(session, analysis, report, duration_ms=duration_ms)

    monkeypatch.setattr("app.cron.refresh._record_run", fails_on_t2)

    summary = await run_refresh_chunk(db, deadline_seconds=60)

    assert (summary.succeeded, summary.skipped) == (2, 1)
    async with async_sessionmaker(db.bind)() as fresh:
        saved = await fresh.scalars(
            select(Analysis.target_login).join(AnalysisRun, AnalysisRun.analysis_id == Analysis.id)
        )
        assert sorted(saved) == ["t-1", "t-3"]
