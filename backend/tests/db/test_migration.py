import asyncio
import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine


def _run_alembic(command_name: str, target: str) -> None:
    """Run an alembic command in a thread-isolated call.

    asyncio.run() inside env.py requires a fresh thread with no running event
    loop — calling it from an async test directly raises RuntimeError.  We
    run alembic in a ThreadPoolExecutor thread where the event loop is absent.
    DATABASE_DIRECT_URL is set on the main process env before the thread starts.
    """
    from alembic import command as alembic_command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    if command_name == "upgrade":
        alembic_command.upgrade(cfg, target)
    elif command_name == "downgrade":
        alembic_command.downgrade(cfg, target)
    else:
        raise ValueError(f"Unknown alembic command: {command_name}")


@pytest.mark.asyncio
async def test_migration_creates_all_tables(test_database_url, monkeypatch):
    # Set DATABASE_DIRECT_URL so env.py reads it via os.environ directly.
    monkeypatch.setenv("DATABASE_DIRECT_URL", test_database_url)
    # Ensure it is set before spawning threads.
    os.environ["DATABASE_DIRECT_URL"] = test_database_url

    loop = asyncio.get_event_loop()

    # Wipe the schema to a clean slate before running alembic — prior test runs
    # (or the db fixture) may have left tables behind.
    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()

    # --- upgrade ---
    with ThreadPoolExecutor(max_workers=1) as pool:
        await loop.run_in_executor(pool, _run_alembic, "upgrade", "head")

    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    async with engine.connect() as conn:
        tables = await conn.run_sync(lambda c: set(inspect(c).get_table_names()))
    await engine.dispose()
    assert tables >= {"users", "sessions", "analyses", "analysis_runs", "narratives"}

    # --- downgrade ---
    with ThreadPoolExecutor(max_workers=1) as pool:
        await loop.run_in_executor(pool, _run_alembic, "downgrade", "base")

    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    async with engine.connect() as conn:
        tables = await conn.run_sync(lambda c: set(inspect(c).get_table_names()))
    await engine.dispose()
    # alembic_version table may remain after downgrade — that's fine
    assert (
        tables.intersection({"users", "sessions", "analyses", "analysis_runs", "narratives"})
        == set()
    )


@pytest.mark.asyncio
async def test_migration_adds_badge_enabled_and_drops_it_on_downgrade(
    test_database_url, monkeypatch
):
    """v1.2.0: the opt-in README badge flag, off unless its owner turns it on."""
    monkeypatch.setenv("DATABASE_DIRECT_URL", test_database_url)
    os.environ["DATABASE_DIRECT_URL"] = test_database_url
    loop = asyncio.get_event_loop()

    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    async with engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    await engine.dispose()

    with ThreadPoolExecutor(max_workers=1) as pool:
        await loop.run_in_executor(pool, _run_alembic, "upgrade", "head")

    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    async with engine.begin() as conn:
        columns = await conn.run_sync(
            lambda c: {col["name"]: col for col in inspect(c).get_columns("analyses")}
        )
        await conn.execute(
            text("INSERT INTO users (github_id, github_login) VALUES (1, 'octocat')")
        )
        await conn.execute(
            text("INSERT INTO analyses (user_id, target_login) SELECT id, 'octocat' FROM users")
        )
        enabled = (await conn.execute(text("SELECT badge_enabled FROM analyses"))).scalar_one()
        index = (
            await conn.execute(
                text(
                    "SELECT indexdef FROM pg_indexes WHERE indexname = 'idx_analyses_badge_target'"
                )
            )
        ).scalar_one_or_none()
    await engine.dispose()
    assert "badge_enabled" in columns
    assert columns["badge_enabled"]["nullable"] is False
    assert enabled is False
    # The badge lookup's index, matching the query's own `IS true`.
    assert index is not None
    assert "lower(target_login)" in index
    assert "WHERE (badge_enabled IS TRUE)" in index

    with ThreadPoolExecutor(max_workers=1) as pool:
        await loop.run_in_executor(pool, _run_alembic, "downgrade", "20260525_0002")

    engine = create_async_engine(test_database_url, connect_args={"statement_cache_size": 0})
    async with engine.connect() as conn:
        names = await conn.run_sync(
            lambda c: {col["name"] for col in inspect(c).get_columns("analyses")}
        )
    await engine.dispose()
    assert "badge_enabled" not in names

    # Leave the schema empty, as the test above does, for the fixtures that follow.
    with ThreadPoolExecutor(max_workers=1) as pool:
        await loop.run_in_executor(pool, _run_alembic, "downgrade", "base")
