"""v1.2.0: GET /badge/<login>.svg — always an image, never an analysis."""

import asyncio
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import User
from app.main import app
from app.persistence.analyses import record_run, upsert_analysis

# The CDN lifetime travels in a header Vercel's edge passes on, for the
# frontend route to set as its own Vercel-CDN-Cache-Control.
DATA = {"cache-control": "max-age=300", "x-badge-cdn-max-age": "600"}
NEUTRAL = {"cache-control": "max-age=60", "x-badge-cdn-max-age": "60"}
FAILED = {"cache-control": "no-store", "x-badge-cdn-max-age": None}


@pytest_asyncio.fixture
async def badge_db(db, test_database_url, monkeypatch):
    """The badge route opens its own sessions; point them at the test database."""
    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    monkeypatch.setattr(
        "app.routers.badge.SessionLocal", async_sessionmaker(engine, expire_on_commit=False)
    )
    yield db
    await engine.dispose()


async def _saved(db, *, owner: str, target: str, gh_id: int, badge: bool) -> None:
    user = User(github_id=gh_id, github_login=owner)
    db.add(user)
    await db.flush()
    analysis = await upsert_analysis(db, user_id=user.id, target_login=target)
    await record_run(
        db,
        analysis_id=analysis.id,
        report_json={},
        total_score=82,
        tier_name="Staff Engineer",
        scores_hash="h",
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        latency_ms=1,
    )
    analysis.badge_enabled = badge
    await db.commit()


async def _get(path: str):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        return await ac.get(path)


def _headers(r) -> dict[str, str | None]:
    assert "vercel-cdn-cache-control" not in r.headers
    return {k: r.headers.get(k) for k in ("cache-control", "x-badge-cdn-max-age")}


def _is_neutral(r) -> bool:
    return r.status_code == 200 and "analyze →" in r.text


@pytest.mark.parametrize("path", ["/badge/Shaan-alpha.svg", "/badge/shaan-alpha.svg"])
async def test_an_opted_in_owner_gets_their_tier_and_score(badge_db, path):
    await _saved(badge_db, owner="Shaan-alpha", target="Shaan-alpha", gh_id=1, badge=True)

    r = await _get(path)

    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/svg+xml")
    assert "Staff Engineer · 82" in r.text
    assert _headers(r) == DATA
    assert "set-cookie" not in r.headers


async def test_a_badge_that_is_off_is_neutral(badge_db):
    await _saved(badge_db, owner="Shaan-alpha", target="Shaan-alpha", gh_id=1, badge=False)

    r = await _get("/badge/Shaan-alpha.svg")

    assert _is_neutral(r)
    assert _headers(r) == NEUTRAL


async def test_someone_elses_save_never_feeds_the_badge(badge_db):
    await _saved(badge_db, owner="mallory", target="Shaan-alpha", gh_id=2, badge=True)

    assert _is_neutral(await _get("/badge/Shaan-alpha.svg"))


async def test_a_profile_never_saved_is_neutral(badge_db):
    r = await _get("/badge/octocat.svg")

    assert _is_neutral(r)
    assert r.headers["content-type"].startswith("image/svg+xml")


@pytest.mark.parametrize("login", ["-bad", "bad-", "a--b", "a" * 40, "a%20b", ""])
async def test_an_invalid_login_is_neutral_without_a_query(badge_db, monkeypatch, login):
    async def _no_query(*_args, **_kwargs):
        raise AssertionError("an invalid login must not reach the database")

    monkeypatch.setattr("app.routers.badge.get_badge_run", _no_query)

    r = await _get(f"/badge/{login}.svg")

    assert _is_neutral(r)
    assert _headers(r) == NEUTRAL


async def test_a_database_failure_is_neutral_and_never_cached(badge_db, monkeypatch):
    async def _broken(*_args, **_kwargs):
        raise SQLAlchemyError("connection refused")

    monkeypatch.setattr("app.routers.badge.get_badge_run", _broken)

    r = await _get("/badge/Shaan-alpha.svg")

    assert _is_neutral(r)
    assert _headers(r) == FAILED


async def test_a_database_that_hangs_still_gets_an_answer_in_time(badge_db, monkeypatch):
    """The frontend gives up after 5 s; the lookup must not hold a connection after it."""

    async def _hangs(*_args, **_kwargs):
        await asyncio.sleep(30)

    monkeypatch.setattr("app.routers.badge.get_badge_run", _hangs)
    monkeypatch.setattr("app.routers.badge._LOOKUP_SECONDS", 0.05)

    r = await asyncio.wait_for(_get("/badge/Shaan-alpha.svg"), timeout=5)

    assert _is_neutral(r)
    assert _headers(r) == FAILED


async def test_a_path_that_is_not_an_svg_is_not_a_badge(badge_db):
    r = await _get("/badge/octocat.png")

    assert r.status_code == 404
