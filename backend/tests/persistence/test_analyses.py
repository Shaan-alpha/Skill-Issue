from datetime import UTC, datetime

import pytest
from sqlalchemy import event, select

from app.db.models import Analysis, User
from app.persistence.analyses import (
    AnalysisNotFound,
    get_analysis_by_slug,
    get_badge_run,
    get_user_analysis_by_target,
    list_user_analyses,
    record_run,
    revoke_share_slug,
    set_share_slug,
    upsert_analysis,
)


async def _user(db, gh_id=1, login="u") -> User:
    u = User(github_id=gh_id, github_login=login)
    db.add(u)
    await db.flush()
    return u


async def test_upsert_insert_new_analysis(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="octocat", target_github_id=583231)
    assert a.target_login == "octocat"
    assert a.target_github_id == 583231
    assert a.is_public is False


async def test_a_new_analysis_has_its_badge_off(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="octocat", target_github_id=583231)
    assert a.badge_enabled is False


async def test_the_badge_lookup_reads_its_index(db):
    """The badge route has no rate limiter, so a lookup must not scan every
    analysis: the partial index has to match the query's own `IS true`."""
    u = await _user(db, login="octocat")
    a = await upsert_analysis(db, user_id=u.id, target_login="octocat")
    a.badge_enabled = True
    await db.commit()

    statements = []

    def grab(_conn, _cursor, statement, parameters, _context, _executemany):
        statements.append((statement, parameters))

    engine = db.bind.sync_engine
    event.listen(engine, "before_cursor_execute", grab)
    try:
        await get_badge_run(db, "OctoCat")
    finally:
        event.remove(engine, "before_cursor_execute", grab)
    sql, params = statements[-1]

    conn = await db.connection()
    await conn.exec_driver_sql("SET LOCAL enable_seqscan = off")
    rows = await conn.exec_driver_sql("EXPLAIN " + sql, params)
    plan = " ".join(row[0] for row in rows)

    assert "idx_analyses_badge_target" in plan


async def test_upsert_returns_existing_on_same_user_target(db):
    u = await _user(db)
    a1 = await upsert_analysis(db, user_id=u.id, target_login="o")
    a2 = await upsert_analysis(db, user_id=u.id, target_login="o")
    assert a1.id == a2.id


async def test_record_run_attaches_run_and_updates_latest(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    run = await record_run(
        db,
        analysis_id=a.id,
        report_json={"k": "v"},
        total_score=72,
        tier_name="Senior Engineer",
        scores_hash="h",
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        latency_ms=1234,
    )
    assert run.analysis_id == a.id
    refreshed = await db.scalar(select(Analysis).where(Analysis.id == a.id))
    assert refreshed.latest_run_id == run.id


async def test_set_share_slug_marks_public_and_returns_slug(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    slug = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    assert len(slug) == 12
    refreshed = await db.scalar(select(Analysis).where(Analysis.id == a.id))
    assert refreshed.is_public is True
    assert refreshed.share_slug == slug


# v1.2.0 (F-09): a link revoked by mistake comes back. Revoking only makes it
# private; creating it again makes the same address public again.
async def test_creating_a_revoked_link_again_restores_the_same_slug(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    s1 = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id)
    s2 = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    assert s2 == s1
    refreshed = await db.scalar(select(Analysis).where(Analysis.id == a.id))
    assert refreshed.is_public is True


async def test_revoking_keeps_the_slug_but_hides_the_link(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    slug = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id)
    refreshed = await db.scalar(select(Analysis).where(Analysis.id == a.id))
    assert refreshed.share_slug == slug
    assert refreshed.is_public is False
    assert await get_analysis_by_slug(db, slug) is None


async def test_revoking_a_private_link_returns_nothing(db):
    """Nothing to clear from the share page's cache, and the slug stays."""
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    slug = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    assert await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id) == slug
    assert await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id) == ""
    refreshed = await db.scalar(select(Analysis).where(Analysis.id == a.id))
    assert refreshed.share_slug == slug


async def test_set_share_slug_wrong_owner_raises(db):
    u1 = await _user(db, 1, "u1")
    u2 = await _user(db, 2, "u2")
    a = await upsert_analysis(db, user_id=u1.id, target_login="t")
    with pytest.raises(AnalysisNotFound):
        await set_share_slug(db, analysis_id=a.id, owner_id=u2.id)


async def test_get_by_slug_returns_only_public(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    assert await get_analysis_by_slug(db, "nope") is None
    slug = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    got = await get_analysis_by_slug(db, slug)
    assert got is not None
    await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id)
    assert await get_analysis_by_slug(db, slug) is None


async def test_list_user_analyses_sorts_by_latest_run_desc(db):
    u = await _user(db)
    a1 = await upsert_analysis(db, user_id=u.id, target_login="early")
    await record_run(
        db,
        analysis_id=a1.id,
        report_json={},
        total_score=50,
        tier_name="X",
        scores_hash="h",
        started_at=datetime(2026, 5, 1, tzinfo=UTC),
        completed_at=datetime(2026, 5, 1, tzinfo=UTC),
        latency_ms=1,
    )
    a2 = await upsert_analysis(db, user_id=u.id, target_login="later")
    await record_run(
        db,
        analysis_id=a2.id,
        report_json={},
        total_score=80,
        tier_name="Y",
        scores_hash="h",
        started_at=datetime(2026, 5, 15, tzinfo=UTC),
        completed_at=datetime(2026, 5, 15, tzinfo=UTC),
        latency_ms=1,
    )
    rows, total = await list_user_analyses(db, user_id=u.id, sort="recent", page=1, page_size=20)
    assert total == 2
    # v0.9.1: list_user_analyses now returns (Analysis, AnalysisRun | None) tuples.
    assert [a.target_login for a, _run in rows] == ["later", "early"]


async def test_list_user_analyses_sort_score_desc(db):
    u = await _user(db)
    a1 = await upsert_analysis(db, user_id=u.id, target_login="lo")
    await record_run(
        db,
        analysis_id=a1.id,
        report_json={},
        total_score=20,
        tier_name="X",
        scores_hash="h",
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        latency_ms=1,
    )
    a2 = await upsert_analysis(db, user_id=u.id, target_login="hi")
    await record_run(
        db,
        analysis_id=a2.id,
        report_json={},
        total_score=90,
        tier_name="X",
        scores_hash="h",
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        latency_ms=1,
    )
    rows, _ = await list_user_analyses(db, user_id=u.id, sort="score_desc", page=1, page_size=20)
    # v0.9.1: list_user_analyses now returns (Analysis, AnalysisRun | None) tuples.
    assert [a.target_login for a, _run in rows] == ["hi", "lo"]


async def test_get_user_analysis_by_target_returns_owned_row(db):
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="octocat")
    await db.commit()

    found = await get_user_analysis_by_target(db, user_id=u.id, target_login="octocat")
    assert found is not None
    assert found.id == a.id


async def test_get_user_analysis_by_target_returns_none_when_not_owned(db):
    owner = await _user(db, gh_id=1, login="alice")
    other = await _user(db, gh_id=2, login="bob")
    await upsert_analysis(db, user_id=owner.id, target_login="octocat")
    await db.commit()

    found = await get_user_analysis_by_target(db, user_id=other.id, target_login="octocat")
    assert found is None


async def test_get_user_analysis_by_target_case_insensitive(db):
    """v0.5.0 lesson — GitHub canonical case is `Shaan-alpha` but URL slugs
    are usually lowercased. Match on lower() so case mismatches don't 404."""
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="Shaan-alpha")
    await db.commit()

    found = await get_user_analysis_by_target(db, user_id=u.id, target_login="shaan-alpha")
    assert found is not None
    assert found.id == a.id


async def test_revoke_share_slug_returns_removed_slug(db):
    """v0.8.6: caller needs the just-removed slug to bust the frontend ISR
    cache tag. Empty string when nothing was shared."""
    u = await _user(db)
    a = await upsert_analysis(db, user_id=u.id, target_login="t")
    slug = await set_share_slug(db, analysis_id=a.id, owner_id=u.id)
    await db.commit()

    removed = await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id)
    assert removed == slug
    # Second revoke (already revoked) returns "" — nothing to invalidate.
    again = await revoke_share_slug(db, analysis_id=a.id, owner_id=u.id)
    assert again == ""
