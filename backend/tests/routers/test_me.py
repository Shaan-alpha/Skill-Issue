import base64
import secrets
from datetime import UTC, datetime

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.auth.sessions import create_session
from app.db.models import User
from app.main import app
from app.persistence.analyses import record_run, upsert_analysis


async def _setup_signed_in(db, monkeypatch) -> str:
    monkeypatch.setenv(
        "SESSION_TOKEN_ENC_KEY", base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    )
    u = User(github_id=1, github_login="alice", name="A", avatar_url=None)
    db.add(u)
    await db.flush()
    sid = await create_session(db, user_id=u.id, github_access_token="t", ttl_days=30)
    await db.commit()
    return sid


async def _client():
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_me_returns_user_and_count(db, monkeypatch):
    sid = await _setup_signed_in(db, monkeypatch)
    from app.db.session import get_db

    async def _o():
        yield db

    app.dependency_overrides[get_db] = _o

    async with await _client() as ac:
        ac.cookies.set("si_session", sid)
        r = await ac.get("/me")
    app.dependency_overrides.clear()

    assert r.status_code == 200
    body = r.json()
    assert body["user"]["login"] == "alice"
    assert body["counts"]["analyses"] == 0


async def test_me_returns_401_without_session():
    async with await _client() as ac:
        r = await ac.get("/me")
    assert r.status_code == 401


async def test_me_analyses_paginated(db, monkeypatch):
    sid = await _setup_signed_in(db, monkeypatch)
    user = await db.scalar(select(User).where(User.github_login == "alice"))
    for i, target in enumerate(("a", "b", "c")):
        a = await upsert_analysis(db, user_id=user.id, target_login=target)
        await record_run(
            db,
            analysis_id=a.id,
            report_json={},
            total_score=10 * i,
            tier_name="X",
            scores_hash="h",
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            latency_ms=1,
        )
    await db.commit()

    from app.db.session import get_db

    async def _o():
        yield db

    app.dependency_overrides[get_db] = _o

    async with await _client() as ac:
        ac.cookies.set("si_session", sid)
        r = await ac.get("/me/analyses?sort=score_desc&page=1")
    app.dependency_overrides.clear()
    body = r.json()
    assert body["total"] == 3
    assert body["analyses"][0]["target_login"] == "c"


async def test_me_analyses_rejects_a_page_past_the_ceiling(db, monkeypatch):
    # An 18-digit page pushed the query's offset past Postgres's int64 range
    # (DataError, a 500); the frontend's /me showed its error page.
    sid = await _setup_signed_in(db, monkeypatch)
    from app.db.session import get_db

    async def _o():
        yield db

    app.dependency_overrides[get_db] = _o
    async with await _client() as ac:
        ac.cookies.set("si_session", sid)
        huge = await ac.get("/me/analyses?page=999999999999999999")
        ceiling = await ac.get("/me/analyses?page=10000")
    app.dependency_overrides.clear()

    assert huge.status_code == 422
    assert ceiling.status_code == 200
    assert ceiling.json()["analyses"] == []


# --- v1.2.0: the report page looks up your own analysis of a profile directly.
# Scanning page 1 of /me/analyses missed it past your 20 most recent.


async def _saved(db, user, target: str, *, score: int = 10):
    a = await upsert_analysis(db, user_id=user.id, target_login=target)
    await record_run(
        db,
        analysis_id=a.id,
        report_json={},
        total_score=score,
        tier_name="X",
        scores_hash="h",
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        latency_ms=1,
    )
    return a


async def _get(db, sid: str | None, path: str):
    from app.db.session import get_db

    async def _o():
        yield db

    app.dependency_overrides[get_db] = _o
    try:
        async with await _client() as ac:
            if sid:
                ac.cookies.set("si_session", sid)
            return await ac.get(path)
    finally:
        app.dependency_overrides.clear()


async def test_by_target_finds_your_analysis_in_any_case(db, monkeypatch):
    sid = await _setup_signed_in(db, monkeypatch)
    user = await db.scalar(select(User).where(User.github_login == "alice"))
    a = await _saved(db, user, "Octocat")
    await db.commit()

    r = await _get(db, sid, "/me/analyses/by-target/octocat")

    assert r.status_code == 200
    assert r.json() == {
        "id": a.id,
        "target_login": "Octocat",
        "is_public": False,
        "share_slug": None,
        "badge_enabled": False,
    }


async def test_by_target_finds_an_analysis_past_the_first_page(db, monkeypatch):
    sid = await _setup_signed_in(db, monkeypatch)
    user = await db.scalar(select(User).where(User.github_login == "alice"))
    oldest = await _saved(db, user, "t00")
    for i in range(1, 25):
        await _saved(db, user, f"t{i:02d}")
    await db.commit()

    first_page = await _get(db, sid, "/me/analyses?page=1")
    found = await _get(db, sid, "/me/analyses/by-target/t00")

    assert "t00" not in {a["target_login"] for a in first_page.json()["analyses"]}
    assert found.status_code == 200
    assert found.json()["id"] == oldest.id


async def test_by_target_for_a_profile_you_never_saved_is_404(db, monkeypatch):
    sid = await _setup_signed_in(db, monkeypatch)

    r = await _get(db, sid, "/me/analyses/by-target/nobody")

    assert r.status_code == 404
    assert r.json()["error"] == "not_found"


async def test_by_target_needs_a_session(db):
    r = await _get(db, None, "/me/analyses/by-target/octocat")

    assert r.status_code == 401


async def test_me_analyses_items_carry_badge_enabled(db, monkeypatch):
    sid = await _setup_signed_in(db, monkeypatch)
    user = await db.scalar(select(User).where(User.github_login == "alice"))
    await _saved(db, user, "alice")
    await db.commit()

    r = await _get(db, sid, "/me/analyses")

    assert r.json()["analyses"][0]["badge_enabled"] is False
