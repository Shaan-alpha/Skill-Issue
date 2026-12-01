from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from app.models import Profile, Repo
from app.scoring.depth import enrich_for_tier


def _repo(name: str, *, has_license: bool = False) -> Repo:
    return Repo(
        name=name,
        full_name=f"alice/{name}",
        primary_language="Python",
        stars=10,
        forks=0,
        is_fork=False,
        has_readme=True,
        has_tests=False,
        has_ci=True,
        has_license=has_license,
        deployment_hints=[],
        size_kb=100,
        last_commit_at=None,
        created_at=datetime.now(UTC),
    )


def _bare_profile() -> Profile:
    return Profile(
        username="alice",
        bio=None,
        profile_readme_chars=0,
        followers=0,
        public_repos=2,
        languages={},
        repos=[_repo("a", has_license=True)],
        external_prs_merged=0,
        external_reviews=0,
        commit_dates=[],
        account_created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_hobbyist_tier_does_no_enrichment() -> None:
    profile = _bare_profile()
    gh = AsyncMock()
    await enrich_for_tier(profile, "Hobbyist", gh)
    assert profile.licensed_repos == []
    assert profile.workflow_counts == {}
    assert profile.review_avg_comments is None
    assert gh.mock_calls == []


@pytest.mark.asyncio
async def test_professional_tier_credits_licences_without_asking_github() -> None:
    """Licences arrive with the repo list, so unlocking them costs no request."""
    profile = _bare_profile()
    gh = AsyncMock()

    await enrich_for_tier(profile, "Professional Developer", gh)

    assert profile.licensed_repos == ["alice/a"]
    assert gh.mock_calls == []


@pytest.mark.asyncio
async def test_professional_tier_records_that_licences_were_checked() -> None:
    """An empty licensed list means "none licensed" only once they were checked;
    the level-up route needs to tell that from "not looked at"."""
    profile = _bare_profile()

    await enrich_for_tier(profile, "Professional Developer", AsyncMock())

    assert profile.licences_checked is True


@pytest.mark.asyncio
async def test_licences_stay_unchecked_below_professional() -> None:
    profile = _bare_profile()

    await enrich_for_tier(profile, "Entry-Level Engineer", AsyncMock())

    assert profile.licences_checked is False


@pytest.mark.asyncio
async def test_licence_credit_covers_every_repo_not_only_the_top_ten() -> None:
    """Repo Quality divides licensed repos by every non-fork repo. Checking only
    the top ten made a majority unreachable past twenty repos."""
    profile = _bare_profile()
    profile.repos = [_repo(f"r{i}", has_license=i % 4 != 0) for i in range(30)]

    await enrich_for_tier(profile, "Professional Developer", AsyncMock())

    assert len(profile.licensed_repos) == 22


@pytest.mark.asyncio
async def test_depth_keeps_the_workflow_counts_ingestion_already_found() -> None:
    """Ingestion counts every repo's workflow files in one GraphQL probe, so the
    old per-repo `.github/workflows` listing (one call each for the top ten)
    would only repeat the work, and overwrite the result."""
    profile = _bare_profile()
    profile.workflow_counts = {"alice/a": 2}
    gh = AsyncMock()

    await enrich_for_tier(profile, "Staff Engineer", gh)

    assert profile.workflow_counts == {"alice/a": 2}
    gh.list_workflow_files.assert_not_called()


@pytest.mark.asyncio
async def test_senior_tier_adds_review_depth() -> None:
    profile = _bare_profile()
    gh = AsyncMock()
    gh.get_review_depth.return_value = 250

    await enrich_for_tier(profile, "Senior Engineer", gh)

    assert profile.review_avg_comments == 250


@pytest.mark.asyncio
async def test_staff_tier_takes_cross_repo_breadth_from_ingestion() -> None:
    """Ingestion already counted the public repos with 10+ commits; unlocking
    breadth costs no request, and private repos never count."""
    profile = _bare_profile()
    profile.substantial_repo_count = 12
    gh = AsyncMock()
    gh.get_review_depth.return_value = None

    await enrich_for_tier(profile, "Staff Engineer", gh)

    assert profile.cross_repo_contribution_count == 12
    assert [call[0] for call in gh.mock_calls] == ["get_review_depth"]


@pytest.mark.asyncio
async def test_breadth_stays_locked_below_staff() -> None:
    profile = _bare_profile()
    profile.substantial_repo_count = 12
    gh = AsyncMock()
    gh.get_review_depth.return_value = None

    await enrich_for_tier(profile, "Senior Engineer", gh)

    assert profile.cross_repo_contribution_count is None


@pytest.mark.asyncio
async def test_depth_spends_no_calls_on_data_ingestion_already_has() -> None:
    """README size, manifests and commit subjects come from ingestion's own
    reads now: ten README downloads, five root listings and five commit
    samples per Staff-tier analysis were spent on nothing."""
    profile = _bare_profile()
    gh = AsyncMock()
    gh.get_review_depth.return_value = None

    await enrich_for_tier(profile, "Staff Engineer", gh)

    gh.get_repo_readme_text.assert_not_called()
    gh.get_repo_root_contents.assert_not_called()
    gh.list_recent_commits_sample.assert_not_called()
