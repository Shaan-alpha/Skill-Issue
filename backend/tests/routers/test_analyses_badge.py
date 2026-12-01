"""v1.2.0: the owner turns their README badge on and off."""

import base64
import secrets

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.auth.sessions import create_session
from app.db.models import Analysis, User
from app.db.session import get_db
from app.main import app
from app.persistence.analyses import upsert_analysis


async def _signed_in(db, monkeypatch, *, gh_id: int, login: str) -> tuple[User, str]:
    monkeypatch.setenv(
        "SESSION_TOKEN_ENC_KEY", base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    )
    user = User(github_id=gh_id, github_login=login)
    db.add(user)
    await db.flush()
    sid = await create_session(db, user_id=user.id, github_access_token="t", ttl_days=30)
    return user, sid


async def _own_analysis(db, monkeypatch, *, target: str = "Shaan-alpha") -> tuple[str, int]:
    user, sid = await _signed_in(db, monkeypatch, gh_id=1, login="Shaan-alpha")
    analysis = await upsert_analysis(db, user_id=user.id, target_login=target)
    await db.commit()
    return sid, analysis.id


def _client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


def _use(db) -> None:
    async def _o():
        yield db

    app.dependency_overrides[get_db] = _o


async def _badge_enabled(db, analysis_id: int) -> bool:
    row = await db.scalar(select(Analysis).where(Analysis.id == analysis_id))
    await db.refresh(row)
    return row.badge_enabled


async def test_the_owner_turns_their_badge_on_and_off(db, monkeypatch):
    sid, aid = await _own_analysis(db, monkeypatch)
    _use(db)
    try:
        async with _client() as ac:
            ac.cookies.set("si_session", sid)
            on = await ac.post(f"/analyses/{aid}/badge")
            assert on.status_code == 200
            assert on.json() == {"badge_enabled": True}
            assert await _badge_enabled(db, aid) is True

            off = await ac.delete(f"/analyses/{aid}/badge")
            assert off.status_code == 204
            assert await _badge_enabled(db, aid) is False
    finally:
        app.dependency_overrides.clear()


async def test_own_profile_matching_ignores_case(db, monkeypatch):
    sid, aid = await _own_analysis(db, monkeypatch, target="shaan-alpha")
    _use(db)
    try:
        async with _client() as ac:
            ac.cookies.set("si_session", sid)
            r = await ac.post(f"/analyses/{aid}/badge")
        assert r.status_code == 200
    finally:
        app.dependency_overrides.clear()


async def test_a_badge_is_only_for_your_own_profile(db, monkeypatch):
    """Your saved analysis of someone else can't put a badge on their profile."""
    sid, aid = await _own_analysis(db, monkeypatch, target="octocat")
    _use(db)
    try:
        async with _client() as ac:
            ac.cookies.set("si_session", sid)
            r = await ac.post(f"/analyses/{aid}/badge")
        assert r.status_code == 403
        assert r.json()["error"] == "not_own_profile"
        assert await _badge_enabled(db, aid) is False
    finally:
        app.dependency_overrides.clear()


async def test_another_users_analysis_is_refused(db, monkeypatch):
    _sid, aid = await _own_analysis(db, monkeypatch)
    _other, sid_other = await _signed_in(db, monkeypatch, gh_id=2, login="mallory")
    await db.commit()
    _use(db)
    try:
        async with _client() as ac:
            ac.cookies.set("si_session", sid_other)
            r = await ac.post(f"/analyses/{aid}/badge")
        assert r.status_code == 403
        assert r.json()["error"] == "not_owner_or_missing"
    finally:
        app.dependency_overrides.clear()


async def test_turning_a_badge_on_needs_a_trusted_origin(db, monkeypatch):
    sid, aid = await _own_analysis(db, monkeypatch)
    _use(db)
    try:
        async with _client() as ac:
            ac.cookies.set("si_session", sid)
            r = await ac.post(
                f"/analyses/{aid}/badge", headers={"Origin": "https://evil.example.com"}
            )
        assert r.status_code == 403
        assert r.json()["error"] == "bad_origin"
    finally:
        app.dependency_overrides.clear()


async def test_turning_a_badge_on_needs_a_session(db, monkeypatch):
    _sid, aid = await _own_analysis(db, monkeypatch)
    _use(db)
    try:
        async with _client() as ac:
            r = await ac.post(f"/analyses/{aid}/badge")
        assert r.status_code == 401
    finally:
        app.dependency_overrides.clear()
