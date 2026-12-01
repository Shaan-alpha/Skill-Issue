import asyncio
import base64
import contextlib
import copy
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
import respx
from httpx import Response

from app.github.client import GitHubCallCapExceeded, GitHubClient, GitHubRateLimited
from app.ingestion import profile as profile_module
from app.ingestion.profile import ROOT_CONTENT_LIMIT, ingest_profile
from app.scoring import engineering_maturity, learning_trajectory
from tests.clock import frozen_at
from tests.graphql_router import graphql_router

FIXTURES = Path(__file__).parent / "fixtures" / "github_responses"


def _load_fixture(name: str) -> object:
    return json.loads((FIXTURES / name).read_text())


def _mock_user(payload: dict[str, object] | None = None) -> None:
    user_payload = payload or _load_fixture("user_octocat.json")
    respx.get("https://api.github.com/users/octocat").mock(
        return_value=Response(200, json=user_payload)
    )


def _mock_repos(payload: list[dict[str, object]] | None = None) -> list[dict[str, object]]:
    repos_payload = payload or _load_fixture("repos_octocat.json")
    respx.get("https://api.github.com/users/octocat/repos").mock(
        return_value=Response(200, json=repos_payload)
    )
    return repos_payload


def _mock_profile_readme(readme: str | None = "") -> None:
    if readme is None:
        respx.get("https://api.github.com/repos/octocat/octocat/readme").mock(
            return_value=Response(404, json={"message": "Not Found"})
        )
        return

    encoded = base64.b64encode(readme.encode("utf-8")).decode("ascii")
    respx.get("https://api.github.com/repos/octocat/octocat/readme").mock(
        return_value=Response(200, json={"content": encoded, "encoding": "base64"})
    )


def _mock_languages(
    repos_payload: list[dict[str, object]], languages: dict[str, dict[str, int]] | None = None
) -> None:
    languages = languages or {}
    for raw in repos_payload:
        if raw.get("fork"):
            continue
        owner, repo = str(raw["full_name"]).split("/", 1)
        respx.get(f"https://api.github.com/repos/{owner}/{repo}/languages").mock(
            return_value=Response(200, json=languages.get(str(raw["name"]), {}))
        )


def _mock_commits(repos_payload: list[dict[str, object]]) -> None:
    for raw in repos_payload:
        if raw.get("fork"):
            continue
        owner, repo = str(raw["full_name"]).split("/", 1)
        # Use a regex match or generic match for the commits URL because it has params
        respx.get(url__startswith=f"https://api.github.com/repos/{owner}/{repo}/commits").mock(
            return_value=Response(200, json=[])
        )


def _mock_contents(
    repos_payload: list[dict[str, object]],
    contents_by_repo: dict[str, list[dict[str, object]]] | None = None,
) -> None:
    """Mock `/repos/{owner}/{repo}/contents`. Default: empty repo (404)."""
    contents_by_repo = contents_by_repo or {}
    for raw in repos_payload:
        if raw.get("fork"):
            continue
        owner, repo = str(raw["full_name"]).split("/", 1)
        entries = contents_by_repo.get(str(raw["name"]))
        if entries is None:
            respx.get(f"https://api.github.com/repos/{owner}/{repo}/contents").mock(
                return_value=Response(404, json={"message": "This repository is empty."})
            )
        else:
            respx.get(f"https://api.github.com/repos/{owner}/{repo}/contents").mock(
                return_value=Response(200, json=entries)
            )


def _pinned_payload(count: int = 0) -> dict[str, object]:
    return {"data": {"user": {"pinnedItems": {"totalCount": count}}}}


def _external_prs_payload(
    *,
    external_prs: int = 0,
    own_repo_prs: int = 0,
    external_owners: tuple[str, ...] = (),
    sponsors: bool = True,
    star: bool = False,
    dev_program: bool = True,
) -> dict[str, object]:
    return {
        "data": {
            "user": {
                "hasSponsorsListing": sponsors,
                "isGitHubStar": star,
                "isDeveloperProgramMember": dev_program,
                # Every merged PR the user authored, their own repositories included.
                "pullRequests": {"totalCount": external_prs + own_repo_prs, "nodes": []},
            },
            # Merged PRs into repositories the user does not own.
            "search": {
                "issueCount": external_prs,
                "nodes": [{"repository": {"owner": {"login": o}}} for o in external_owners],
            },
        }
    }


def _review_count_payload(total: int = 0) -> dict[str, object]:
    return {
        "data": {
            "user": {
                "contributionsCollection": {"pullRequestReviewContributions": {"totalCount": total}}
            }
        }
    }


def _activity_payload(*last_year: str, prior_year: tuple[str, ...] = ()) -> dict[str, object]:
    """CommitActivity: one public repo holding `last_year` days, one holding `prior_year`."""

    def repo(days: tuple[str, ...]) -> list[dict[str, object]]:
        if not days:
            return []
        nodes = [{"occurredAt": f"{d}T07:00:00Z"} for d in sorted(days, reverse=True)]
        return [
            {
                "repository": {"isPrivate": False},
                "contributions": {
                    "totalCount": len(days),
                    "pageInfo": {"hasNextPage": False},
                    "nodes": nodes,
                },
            }
        ]

    return {
        "data": {
            "user": {
                "lastYear": {"commitContributionsByRepository": repo(last_year)},
                "priorYear": {"commitContributionsByRepository": repo(prior_year)},
            }
        }
    }


# GitHub could not resolve the query (not a rate limit): ingestion falls back.
_ACTIVITY_UNAVAILABLE = {
    "data": None,
    "errors": [{"type": "RESOURCE_LIMITS_EXCEEDED", "message": "Resource limits exceeded."}],
}


def _workflow_files_payload(
    repos: dict[str, dict[str, list[tuple[str, str]]]],
) -> dict[str, object]:
    """`{"r0": {"github": [("ci.yml", "blob")]}}` -> the WorkflowFiles response."""
    return {
        "data": {
            alias: {
                forge: ({"entries": [{"name": n, "type": t} for n, t in entries]})
                for forge, entries in dirs.items()
            }
            for alias, dirs in repos.items()
        }
    }


def _mock_graphql(
    *,
    pinned_count: int = 0,
    external_prs: int = 0,
    external_reviews: int = 0,
    workflow_files: dict[str, object] | Response | None = None,
    commit_activity: dict[str, object] | Response | None = None,
) -> respx.Route:
    responses: dict[str, object] = {
        "PinnedRepos": _pinned_payload(pinned_count),
        "ExternalPRs": _external_prs_payload(external_prs=external_prs),
        "ExternalReviewCount": _review_count_payload(external_reviews),
        "CommitActivity": _activity_payload() if commit_activity is None else commit_activity,
    }
    if workflow_files is not None:
        responses["WorkflowFiles"] = workflow_files
    return respx.post("https://api.github.com/graphql").mock(side_effect=graphql_router(responses))


def _one_repo_with_root(*entries: str) -> list[dict[str, object]]:
    repos_payload = [_fake_repo("lib", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_profile_readme()
    _mock_contents(repos_payload, {"lib": [{"name": e, "type": "dir"} for e in entries]})
    return repos_payload


@pytest.mark.asyncio
@respx.mock
async def test_a_dot_github_without_workflows_is_not_ci() -> None:
    """`.github` often holds only FUNDING.yml, issue templates, dependabot.yml or
    assistant instructions. Only workflow files under `.github/workflows` run CI."""
    _one_repo_with_root(".github", "README.md")
    # `.github` exists but has no workflows/ directory: GitHub answers null.
    _mock_graphql(workflow_files={"data": {"r0": {"github": None, "forgejo": None, "gitea": None}}})

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.repos[0].has_ci is False


@pytest.mark.asyncio
@respx.mock
async def test_workflow_files_mean_ci_and_are_counted() -> None:
    _one_repo_with_root(".github")
    _mock_graphql(
        workflow_files=_workflow_files_payload(
            {
                "r0": {
                    "github": [
                        ("ci.yml", "blob"),
                        ("release.yaml", "blob"),
                        ("README.md", "blob"),
                        ("templates", "tree"),
                    ]
                }
            }
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.repos[0].has_ci is True
    assert profile.workflow_counts == {"octocat/lib": 2}


@pytest.mark.asyncio
@respx.mock
async def test_forgejo_workflows_count_as_ci() -> None:
    _one_repo_with_root(".forgejo")
    _mock_graphql(
        workflow_files=_workflow_files_payload({"r0": {"forgejo": [("build.yaml", "blob")]}})
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.repos[0].has_ci is True


@pytest.mark.asyncio
@respx.mock
async def test_a_failed_workflow_probe_falls_back_to_the_dot_github_dir() -> None:
    """The probe only sharpens the CI signal; GitHub failing it must not cost
    every repo its CI credit."""
    _one_repo_with_root(".github")
    _mock_graphql(workflow_files=Response(502))

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.repos[0].has_ci is True


@pytest.mark.asyncio
@respx.mock
async def test_a_dotnet_test_project_directory_counts_as_tests() -> None:
    repos_payload = [_fake_repo("lib", language="C#")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_profile_readme()
    _mock_contents(
        repos_payload,
        {"lib": [{"name": "Lib.Tests", "type": "dir"}, {"name": ".env.test", "type": "file"}]},
    )
    _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.repos[0].has_tests is True


@pytest.mark.asyncio
@respx.mock
async def test_no_workflow_probe_without_a_workflow_directory() -> None:
    _one_repo_with_root("README.md", "tests")
    route = _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        await ingest_profile("octocat", gh)

    sent = [json.loads(call.request.content)["query"] for call in route.calls]
    assert not any("WorkflowFiles" in query for query in sent)


def _fake_repo(name: str, *, language: str | None = None) -> dict[str, object]:
    raw = copy.deepcopy(_load_fixture("repos_octocat.json")[1])
    raw["name"] = name
    raw["full_name"] = f"octocat/{name}"
    raw["language"] = language
    raw["fork"] = False
    return raw


@pytest.mark.asyncio
@respx.mock
async def test_repo_licences_come_with_the_repo_list() -> None:
    """The repo list already carries each repo's detected licence, so no
    request per repo is needed. NOASSERTION is GitHub's "a licence file we
    couldn't identify", which is not a recognised SPDX licence."""
    repos_payload = [_fake_repo("mit"), _fake_repo("unclear"), _fake_repo("bare")]
    repos_payload[0]["license"] = {"key": "mit", "spdx_id": "MIT"}
    repos_payload[1]["license"] = {"key": "other", "spdx_id": "NOASSERTION"}
    repos_payload[2]["license"] = None
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert [(r.name, r.has_license) for r in profile.repos] == [
        ("mit", True),
        ("unclear", False),
        ("bare", False),
    ]


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(("listed", "capped"), [(100, True), (99, False)])
async def test_a_full_repo_list_page_marks_the_list_capped(listed: int, capped: bool) -> None:
    """The repo list is one page of the 100 most recently updated repos. A
    full page may hide older ones, so evidence must not read as the whole
    account's repos."""
    repos_payload = [_fake_repo(f"r{i}") for i in range(listed)]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload[:ROOT_CONTENT_LIMIT])
    _mock_commits(repos_payload[:10])
    _mock_contents(repos_payload[:ROOT_CONTENT_LIMIT])
    _mock_profile_readme()
    _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.repo_list_capped is capped


@pytest.mark.asyncio
@respx.mock
async def test_repos_past_the_root_listing_limit_are_marked_uninspected() -> None:
    """Root listings are read for the most recently updated repos only. The
    rest have unknown README/tests/CI flags, not absent ones, and say so."""
    repos_payload = [_fake_repo(f"r{i}") for i in range(ROOT_CONTENT_LIMIT + 2)]
    inspected = repos_payload[:ROOT_CONTENT_LIMIT]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(inspected)
    _mock_commits(repos_payload[:10])
    _mock_contents(inspected)
    _mock_profile_readme()
    _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert [r.root_inspected for r in profile.repos] == [True] * ROOT_CONTENT_LIMIT + [False] * 2


@pytest.mark.asyncio
@respx.mock
async def test_ingest_profile_maps_to_domain() -> None:
    _mock_user()
    repos_payload = _mock_repos()
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.username == "octocat"
    assert profile.public_repos >= 0
    assert isinstance(profile.repos, list)


@pytest.mark.asyncio
@respx.mock
async def test_pinned_repo_with_tests_is_not_production_ready() -> None:
    """A pin is a curation choice, not a deployment artifact. Pinning a repo that
    has tests but no deployment config must not earn Engineering Maturity's
    "Pairs testing with deployment artifacts" signal."""
    repos_payload = [_fake_repo("tested-lib", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_profile_readme()
    _mock_contents(
        repos_payload,
        {"tested-lib": [{"name": "README.md", "type": "file"}, {"name": "tests", "type": "dir"}]},
    )
    _mock_graphql(pinned_count=1)

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    signals = {e.signal for e in engineering_maturity.score(profile).evidence}
    assert "production_ready" not in signals


@pytest.mark.asyncio
@respx.mock
async def test_ingest_profile_populates_languages_readme_and_external_counts() -> None:
    repos_payload = [
        _fake_repo("alpha-api", language="Python"),
        _fake_repo("beta-web", language="TypeScript"),
    ]
    readme = "# Octocat\n\nBuilder of sturdy example repositories.\n"

    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(
        repos_payload,
        {
            "alpha-api": {"Python": 800, "TypeScript": 200},
            "beta-web": {"Python": 200, "Rust": 300},
        },
    )
    _mock_profile_readme(readme)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_graphql(external_prs=12, external_reviews=4)

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.languages == {"Python": 1000, "TypeScript": 200, "Rust": 300}
    assert profile.profile_readme_chars == len(readme.strip())  # visible text
    assert profile.external_prs_merged == 12
    assert profile.external_reviews == 4
    assert profile.has_sponsors_listing is True
    assert profile.is_developer_program_member is True
    # v1.1.0: the report header's name and avatar, from the user record.
    assert profile.display_name == "The Octocat"
    assert profile.avatar_url == "https://avatars.githubusercontent.com/u/583231?v=4"
    # Both external queries answered, so their zeros would be real zeros.
    assert profile.external_prs_known is True
    assert profile.external_reviews_known is True
    assert profile.recognition_known is True


@pytest.mark.asyncio
@respx.mock
async def test_merged_prs_into_own_repositories_are_not_external() -> None:
    """`user.pullRequests(states: MERGED)` counts every merged PR the user
    authored, including into their own repositories, so a solo developer merging
    their own PRs looked like a prolific open-source contributor. Only PRs into
    repositories the user does not own are external. Live on 2026-10-13:
    Shaan-alpha had 141 merged PRs, 8 of them into other people's repositories."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    route = respx.post("https://api.github.com/graphql").mock(
        side_effect=graphql_router(
            {
                "PinnedRepos": _pinned_payload(),
                "CommitActivity": _activity_payload(),
                "ExternalPRs": _external_prs_payload(
                    external_prs=8,
                    own_repo_prs=133,
                    external_owners=("home-assistant", "narwhals-dev", "home-assistant"),
                ),
                "ExternalReviewCount": _review_count_payload(),
            }
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.external_prs_merged == 8
    assert profile.external_orgs == {"home-assistant", "narwhals-dev"}
    sent = [json.loads(call.request.content) for call in route.calls]
    external_query = next(body for body in sent if "ExternalPRs" in body["query"])
    assert "-user:octocat" in json.dumps(external_query["variables"])


@pytest.mark.asyncio
@respx.mock
async def test_external_pr_search_counts_public_repositories_only() -> None:
    """Search results depend on what the token can see: a token with access to
    private repositories would count private PRs, and the report cache, keyed by
    username alone, would then serve that count to everyone."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    route = _mock_graphql()

    async with GitHubClient(token="ghs_test") as gh:
        await ingest_profile("octocat", gh)

    sent = [json.loads(call.request.content) for call in route.calls]
    external_query = next(body for body in sent if "ExternalPRs" in body["query"])
    assert "is:public" in external_query["variables"]["externalMerged"].split()


@pytest.mark.asyncio
@respx.mock
async def test_readme_size_and_manifests_come_from_the_root_listing() -> None:
    """README depth and dependency manifests used to cost ten README downloads
    and five more root listings in depth enrichment; the listing ingestion
    already fetches has both."""
    repos_payload = [_fake_repo("web", language="TypeScript")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_profile_readme()
    _mock_graphql()
    respx.get("https://api.github.com/repos/octocat/web/contents").mock(
        return_value=Response(
            200,
            json=[
                {"name": "README.md", "type": "file", "size": 5120},
                {"name": "package.json", "type": "file", "size": 900},
                {"name": "App.csproj", "type": "file", "size": 300},
                {"name": "readme-assets", "type": "dir", "size": 0},
                {"name": "src", "type": "dir", "size": 0},
            ],
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    repo = profile.repos[0]
    assert repo.readme_bytes == 5120
    assert repo.manifests == ["*.csproj", "package.json"]


@pytest.mark.asyncio
@respx.mock
async def test_commit_subjects_come_from_the_users_own_commits() -> None:
    """Commit-message quality used to sample each repo's latest commits by
    anyone, bots included, at five extra calls. Ingestion already fetches the
    user's own commits; their first lines are the subjects."""
    repos_payload = [_fake_repo("lib", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql()
    respx.get(url__startswith="https://api.github.com/repos/octocat/lib/commits").mock(
        return_value=Response(
            200,
            json=[
                {
                    "commit": {
                        "author": {"date": "2026-10-02T10:00:00Z"},
                        "message": "Add retry budget\n\nBody.",
                    }
                },
                {"commit": {"author": {"date": "2026-10-01T10:00:00Z"}, "message": "wip"}},
            ],
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.commit_subjects == ["Add retry budget", "wip"]


_STARTER_PROFILE_README = """### Hi there 👋

<!--
**octocat/octocat** is a ✨ _special_ ✨ repository because its `README.md` (this file) appears on your GitHub profile.

Here are some ideas to get you started:

- 🔭 I'm currently working on ...
- 🌱 I'm currently learning ...
- 👯 I'm looking to collaborate on ...
- 🤔 I'm looking for help with ...
- 💬 Ask me about ...
- 📫 How to reach me: ...
- 😄 Pronouns: ...
- ⚡ Fun fact: ...
-->
"""


@pytest.mark.asyncio
@respx.mock
async def test_commit_days_come_from_contributions_across_every_repository() -> None:
    """Consistency used to see only the user's own repos; work in other
    people's and organisations' repositories counts now."""
    repos_payload = [_fake_repo("alpha", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql(
        commit_activity=_activity_payload("2026-09-03", "2026-08-23", prior_year=("2025-06-01",))
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert [d.date().isoformat() for d in profile.commit_dates] == [
        "2025-06-01",
        "2026-08-23",
        "2026-09-03",
    ]
    assert profile.commit_activity_scope == "all_public_repos"
    assert profile.substantial_repo_count == 0


@pytest.mark.asyncio
@respx.mock
async def test_unavailable_contributions_fall_back_to_the_commit_sample() -> None:
    repos_payload = [_fake_repo("alpha", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql(commit_activity=_ACTIVITY_UNAVAILABLE)
    respx.get(url__startswith="https://api.github.com/repos/octocat/alpha/commits").mock(
        return_value=Response(200, json=[{"commit": {"author": {"date": "2026-10-01T10:00:00Z"}}}])
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert [d.date().isoformat() for d in profile.commit_dates] == ["2026-10-01"]
    assert profile.commit_activity_scope == "own_recent_repos"
    assert profile.substantial_repo_count is None
    assert profile.commit_sample_repo_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_hidden_contributions_fall_back_to_the_commit_sample() -> None:
    """A private profile hides its contribution data from other viewers, so the
    query answers with nothing while the user's own repos hold commits it would
    count. Reading that as no activity would score a busy developer zero."""
    repos_payload = [_fake_repo("alpha", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql()  # CommitActivity answers with no repositories at all
    respx.get(url__startswith="https://api.github.com/repos/octocat/alpha/commits").mock(
        return_value=Response(200, json=[{"commit": {"author": {"date": "2026-10-01T10:00:00Z"}}}])
    )

    with patch("app.ingestion.activity.sentry_sdk") as sdk:
        async with GitHubClient(token="ghs_test") as gh:
            profile = await ingest_profile("octocat", gh)

    assert [d.date().isoformat() for d in profile.commit_dates] == ["2026-10-01"]
    assert profile.commit_activity_scope == "own_recent_repos"
    assert sdk.capture_message.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_no_public_commits_anywhere_reads_as_none() -> None:
    repos_payload = [_fake_repo("alpha", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql()

    with patch("app.ingestion.activity.sentry_sdk") as sdk:
        async with GitHubClient(token="ghs_test") as gh:
            profile = await ingest_profile("octocat", gh)

    assert profile.commit_dates == []
    assert profile.commit_activity_scope == "all_public_repos"
    assert sdk.capture_message.call_count == 0


def _rest_commit(day: datetime) -> dict[str, object]:
    stamp = day.strftime("%Y-%m-%dT12:00:00Z")
    return {"commit": {"author": {"date": stamp}, "committer": {"date": stamp}, "message": "Fix"}}


def _a_full_page_of_recent_commits() -> list[dict[str, object]]:
    today = datetime.now(UTC)
    return [_rest_commit(today - timedelta(days=i + 1)) for i in range(100)]


@pytest.mark.asyncio
@respx.mock
async def test_the_fallback_still_sees_the_year_before_past_a_full_page() -> None:
    """A busy repo's page of 100 commits can end inside the last year, hiding
    the year before, and Learning Trajectory would read a two-year contributor
    as new. The contribution data reads both years; the fallback asks for one
    older commit."""
    older = datetime.now(UTC) - timedelta(days=400)
    repos_payload = [_fake_repo("alpha", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql(commit_activity=_ACTIVITY_UNAVAILABLE)
    recent = _a_full_page_of_recent_commits()
    commits = respx.get(url__startswith="https://api.github.com/repos/octocat/alpha/commits").mock(
        side_effect=lambda request: Response(
            200,
            json=[_rest_commit(older)] if request.url.params.get("per_page") == "1" else recent,
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert commits.call_count == 2
    assert older.date() in {d.date() for d in profile.commit_dates}
    assert "yoy_activity" in {e.signal for e in learning_trajectory.score(profile).evidence}


@pytest.mark.asyncio
@respx.mock
async def test_contribution_data_needs_no_older_commit() -> None:
    repos_payload = [_fake_repo("alpha", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql(
        commit_activity=_activity_payload(
            (datetime.now(UTC) - timedelta(days=3)).date().isoformat()
        )
    )
    commits = respx.get(url__startswith="https://api.github.com/repos/octocat/alpha/commits").mock(
        return_value=Response(200, json=_a_full_page_of_recent_commits())
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert commits.call_count == 1
    assert profile.commit_activity_scope == "all_public_repos"


@pytest.mark.asyncio
@respx.mock
async def test_inspection_and_the_commit_sample_follow_push_recency() -> None:
    """The repo list comes ordered by updated_at, which stars move too. Root
    listings and the commit sample go to the most recently pushed repos."""
    repos_payload = [_fake_repo(f"r{i}") for i in range(25)]
    for i, raw in enumerate(repos_payload):
        raw["pushed_at"] = f"2026-09-{i + 1:02d}T00:00:00Z"  # r24 pushed last
    repos_payload.append(_fake_repo("never-pushed"))
    repos_payload[-1]["pushed_at"] = None
    _mock_user()
    _mock_repos(repos_payload)
    _mock_profile_readme()
    _mock_graphql()
    _mock_languages(repos_payload)
    names = [str(raw["name"]) for raw in repos_payload]
    contents = {
        n: respx.get(f"https://api.github.com/repos/octocat/{n}/contents").mock(
            return_value=Response(200, json=[])
        )
        for n in names
    }
    commits = {
        n: respx.get(url__startswith=f"https://api.github.com/repos/octocat/{n}/commits").mock(
            return_value=Response(200, json=[])
        )
        for n in names
    }

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert {n for n, route in contents.items() if route.called} == {f"r{i}" for i in range(5, 25)}
    assert {n for n, route in commits.items() if route.called} == {f"r{i}" for i in range(20, 25)}
    assert [r.name for r in profile.repos if r.root_inspected] == [f"r{i}" for i in range(5, 25)]
    assert profile.commit_sample_repo_count == 5


@pytest.mark.asyncio
@respx.mock
async def test_an_untouched_starter_profile_readme_counts_as_almost_empty() -> None:
    """GitHub creates the profile README from a template that is nearly all
    HTML comment. Only text a visitor can see counts toward its length."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_graphql()
    _mock_profile_readme(_STARTER_PROFILE_README)

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.profile_readme_chars == len("### Hi there 👋")


@pytest.mark.asyncio
@respx.mock
async def test_pinned_repositories_are_counted() -> None:
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    _mock_graphql(pinned_count=4)

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.pinned_count == 4


_RESOURCE_LIMIT_ERROR = {
    "data": None,
    "errors": [
        {
            "type": "RESOURCE_LIMITS_EXCEEDED",
            "path": ["user", "contributionsCollection", "pullRequestReviewContributions"],
            "message": "Resource limits for this query exceeded.",
        }
    ],
}


@pytest.mark.asyncio
@respx.mock
async def test_ingest_profile_keeps_pr_count_when_review_query_hits_resource_limit() -> None:
    """Regression for SKILL-ISSUE-BACKEND-4: GitHub rejects the isolated review-count
    query with RESOURCE_LIMITS_EXCEEDED for hyper-active accounts (e.g. antfu). Because
    the review count lives in its own query (Fix C), the merged-PR count and account
    badges survive — only the review count degrades to 0, and no 500 reaches the user."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    # EXTERNAL_PRS succeeds (137 merged PRs); EXTERNAL_REVIEW_COUNT is rejected
    # with RESOURCE_LIMITS_EXCEEDED.
    respx.post("https://api.github.com/graphql").mock(
        side_effect=graphql_router(
            {
                "PinnedRepos": _pinned_payload(),
                "CommitActivity": _activity_payload(),
                "ExternalPRs": _external_prs_payload(
                    external_prs=137, sponsors=True, star=True, dev_program=False
                ),
                "ExternalReviewCount": _RESOURCE_LIMIT_ERROR,
            }
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.username == "octocat"
    # Merged-PR count and badges survived the review-count rejection…
    assert profile.external_prs_merged == 137
    assert profile.has_sponsors_listing is True
    assert profile.is_github_star is True
    # …and only the review count degraded to 0 rather than 500-ing the request.
    assert profile.external_reviews == 0
    # v1.1.0: that 0 is recorded as unknown, so no "review a PR" move is offered.
    assert profile.external_reviews_known is False
    assert profile.external_prs_known is True


@pytest.mark.asyncio
@respx.mock
async def test_ingest_profile_keeps_review_count_when_pr_query_fails() -> None:
    """The split degrades both directions independently: if the EXTERNAL_PRS half
    fails entirely, the review count (its own query) still comes through."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    respx.post("https://api.github.com/graphql").mock(
        side_effect=graphql_router(
            {
                "PinnedRepos": _pinned_payload(),
                "CommitActivity": _activity_payload(),
                "ExternalPRs": _RESOURCE_LIMIT_ERROR,
                "ExternalReviewCount": _review_count_payload(9),
            }
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.username == "octocat"
    # EXTERNAL_PRS half degraded to defaults…
    assert profile.external_prs_merged == 0
    assert profile.external_orgs == set()
    assert profile.has_sponsors_listing is False
    # …but the independent review-count query still delivered.
    assert profile.external_reviews == 9
    # v1.1.0: the PR half's zeros are recorded as unknown, recognition with them.
    assert profile.external_prs_known is False
    assert profile.recognition_known is False
    assert profile.external_reviews_known is True


def _partial(data: dict[str, object]) -> dict[str, object]:
    """GitHub's usual failure shape for a heavy field: HTTP 200, the field null and
    an error beside it. The client keeps partial data on purpose (v1.0.3)."""
    return {
        "data": data,
        "errors": [
            {
                "type": "RESOURCE_LIMITS_EXCEEDED",
                "message": "Resource limits for this query exceeded.",
            }
        ],
    }


def _mock_external_queries(external_prs: dict[str, object], reviews: dict[str, object]) -> None:
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    respx.post("https://api.github.com/graphql").mock(
        side_effect=graphql_router(
            {
                "PinnedRepos": _pinned_payload(),
                "CommitActivity": _activity_payload(),
                "ExternalPRs": external_prs,
                "ExternalReviewCount": reviews,
            }
        )
    )


# v1.1.0: a zero GitHub didn't actually send is unknown, so the plan never
# suggests a review or a merged PR that may already exist.
@pytest.mark.parametrize(
    "partial",
    [
        {"user": None},
        {"user": {"contributionsCollection": None}},
        {"user": {"contributionsCollection": {"pullRequestReviewContributions": None}}},
    ],
)
@pytest.mark.asyncio
@respx.mock
async def test_a_partial_review_count_response_is_unknown_not_zero(
    partial: dict[str, object],
) -> None:
    _mock_external_queries(_external_prs_payload(external_prs=3), _partial(partial))

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.external_reviews == 0
    assert profile.external_reviews_known is False
    assert profile.external_prs_known is True


@pytest.mark.asyncio
@respx.mock
async def test_a_null_merged_pr_search_is_unknown_not_zero() -> None:
    """`search` carries the merged-PR count and organisations."""
    data = dict(_external_prs_payload(external_prs=7)["data"])  # type: ignore[arg-type]
    data["search"] = None
    _mock_external_queries(_partial(data), _review_count_payload(2))

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.external_prs_merged == 0
    assert profile.external_prs_known is False
    # The recognition flags GitHub did send stand.
    assert profile.recognition_known is True
    assert profile.has_sponsors_listing is True
    assert profile.external_reviews_known is True


@pytest.mark.asyncio
@respx.mock
async def test_a_null_user_leaves_recognition_unknown_and_keeps_the_merged_prs() -> None:
    """`user` carries Stars, Sponsors and the Developer Program. The merged-PR
    count GitHub did send still counts: dropping it would lower the score."""
    data = dict(_external_prs_payload(external_prs=7)["data"])  # type: ignore[arg-type]
    data["user"] = None
    _mock_external_queries(_partial(data), _review_count_payload(2))

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.external_prs_merged == 7
    assert profile.external_prs_known is True
    assert profile.recognition_known is False
    assert profile.has_sponsors_listing is False


@pytest.mark.asyncio
@respx.mock
async def test_ingest_profile_detects_readme_tests_ci_and_deployment_hints() -> None:
    """The previously-dormant signals must be populated from per-repo root contents.

    Regression guard for the bug where `_repo_from_rest` hardcoded these flags to
    `False`, silently making ~28 of 100 scoring points unreachable in production.
    """
    repos_payload = [
        _fake_repo("polished", language="TypeScript"),
        _fake_repo("bare", language="Go"),
    ]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_profile_readme()
    # Only "polished" has .github, so it is the probe's r0; it runs a ci.yml.
    _mock_graphql(workflow_files=_workflow_files_payload({"r0": {"github": [("ci.yml", "blob")]}}))
    _mock_contents(
        repos_payload,
        {
            "polished": [
                {"name": "README.md", "type": "file"},
                {"name": "tests", "type": "dir"},
                {"name": ".github", "type": "dir"},
                {"name": "Dockerfile", "type": "file"},
                {"name": "vercel.json", "type": "file"},
            ],
            # "bare" gets the default 404 -> empty contents, so it stays all-False.
        },
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    by_name = {r.name: r for r in profile.repos}
    polished = by_name["polished"]
    assert polished.has_readme is True
    assert polished.has_tests is True
    assert polished.has_ci is True
    assert "dockerfile" in polished.deployment_hints
    assert "vercel" in polished.deployment_hints

    bare = by_name["bare"]
    assert bare.has_readme is False
    assert bare.has_tests is False
    assert bare.has_ci is False
    assert bare.deployment_hints == []


_DMCA_BLOCKED = Response(
    451, json={"message": "Repository access blocked", "block": {"reason": "dmca"}}
)


def _two_repo_profile(
    commit_activity: dict[str, object] | None = None,
) -> list[dict[str, object]]:
    repos_payload = [
        _fake_repo("healthy", language="Python"),
        _fake_repo("taken-down", language="Go"),
    ]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_profile_readme()
    _mock_contents(repos_payload)
    _mock_graphql(commit_activity=commit_activity)
    return repos_payload


@pytest.mark.asyncio
@respx.mock
async def test_one_unavailable_repo_does_not_sink_the_languages() -> None:
    repos_payload = _two_repo_profile()
    _mock_commits(repos_payload)
    respx.get("https://api.github.com/repos/octocat/healthy/languages").mock(
        return_value=Response(200, json={"Python": 1000})
    )
    respx.get("https://api.github.com/repos/octocat/taken-down/languages").mock(
        return_value=_DMCA_BLOCKED
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.languages == {"Python": 1000}


@pytest.mark.asyncio
@respx.mock
async def test_one_unavailable_repo_does_not_sink_the_commit_history() -> None:
    repos_payload = _two_repo_profile(commit_activity=_ACTIVITY_UNAVAILABLE)
    _mock_languages(repos_payload)
    respx.get(url__startswith="https://api.github.com/repos/octocat/healthy/commits").mock(
        return_value=Response(200, json=[{"commit": {"author": {"date": "2026-10-01T10:00:00Z"}}}])
    )
    respx.get(url__startswith="https://api.github.com/repos/octocat/taken-down/commits").mock(
        return_value=_DMCA_BLOCKED
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert [d.date().isoformat() for d in profile.commit_dates] == ["2026-10-01"]


@pytest.mark.asyncio
@respx.mock
async def test_a_rate_limited_repo_read_fails_the_ingest_instead_of_scoring_it_low() -> None:
    """Treating a rate-limited read as "no README, no tests, no CI" produced a
    silently low score that the report cache then kept for six hours."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_profile_readme()
    _mock_graphql()
    respx.get("https://api.github.com/repos/octocat/alpha-api/contents").mock(
        return_value=Response(
            403,
            json={"message": "API rate limit exceeded for user ID 1."},
            headers={"Retry-After": "0", "X-RateLimit-Remaining": "0"},
        )
    )

    async with GitHubClient(token="ghs_test", max_retries=1) as gh:
        with pytest.raises(httpx.HTTPStatusError):
            await ingest_profile("octocat", gh)


_GRAPHQL_PRIMARY_LIMIT = Response(
    200,
    json={
        "data": None,
        "errors": [{"type": "RATE_LIMITED", "message": "API rate limit exceeded for user ID 1."}],
    },
    headers={"X-RateLimit-Remaining": "0"},
)
_GRAPHQL_SECONDARY_LIMIT = Response(
    403,
    json={"message": "You have exceeded a secondary rate limit. Please wait a few minutes."},
    headers={"Retry-After": "0"},
)


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize(
    "operation",
    ["PinnedRepos", "ExternalPRs", "ExternalReviewCount", "WorkflowFiles", "CommitActivity"],
)
@pytest.mark.parametrize(
    "limit", [_GRAPHQL_PRIMARY_LIMIT, _GRAPHQL_SECONDARY_LIMIT], ids=["primary", "secondary"]
)
async def test_a_rate_limited_graphql_query_fails_the_ingest(
    operation: str, limit: Response
) -> None:
    """The external-PR, review-count and workflow reads degrade when GitHub
    can't answer them, but a rate limit read as "none" scored up to 14 points
    low, and the report cache kept that for six hours."""
    _one_repo_with_root(".github")
    responses: dict[str, object] = {
        "PinnedRepos": _pinned_payload(),
        "CommitActivity": _activity_payload(),
        "ExternalPRs": _external_prs_payload(external_prs=40),
        "ExternalReviewCount": _review_count_payload(4),
        "WorkflowFiles": _workflow_files_payload({"r0": {"github": [("ci.yml", "blob")]}}),
    }
    responses[operation] = limit
    respx.post("https://api.github.com/graphql").mock(side_effect=graphql_router(responses))

    async with GitHubClient(token="ghs_test", max_retries=1) as gh:
        with pytest.raises(GitHubRateLimited):
            await ingest_profile("octocat", gh)


@pytest.mark.asyncio
@respx.mock
@pytest.mark.parametrize("operation", ["ExternalPRs", "ExternalReviewCount", "CommitActivity"])
async def test_the_call_cap_stops_an_ingest_inside_a_fail_soft_read(
    operation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The external reads degrade when GitHub can't answer, but reaching the
    per-analysis call cap there must stop the analysis like anywhere else."""
    _one_repo_with_root(".github")
    respx.post("https://api.github.com/graphql").mock(
        side_effect=graphql_router(
            {
                "PinnedRepos": _pinned_payload(),
                "CommitActivity": _activity_payload(),
                "ExternalPRs": _external_prs_payload(external_prs=40),
                "ExternalReviewCount": _review_count_payload(4),
                "WorkflowFiles": _workflow_files_payload({"r0": {"github": [("ci.yml", "blob")]}}),
            }
        )
    )
    real_graphql = GitHubClient.graphql

    async def graphql(self: GitHubClient, query: str, variables: dict[str, object]) -> object:
        if f"query {operation}(" in query:
            raise GitHubCallCapExceeded(151, 150)
        return await real_graphql(self, query, variables)

    monkeypatch.setattr(GitHubClient, "graphql", graphql)

    async with GitHubClient(token="ghs_test") as gh:
        with pytest.raises(GitHubCallCapExceeded):
            await ingest_profile("octocat", gh)


def _commit(day: datetime, *, committed: datetime | None = None) -> dict[str, object]:
    return {
        "commit": {
            "author": {"date": day.strftime("%Y-%m-%dT12:00:00Z")},
            "committer": {"date": (committed or day).strftime("%Y-%m-%dT12:00:00Z")},
            "message": "Fix",
        }
    }


@pytest.mark.asyncio
@respx.mock
async def test_repeating_an_analysis_the_same_day_is_answered_from_cache(
    fake_cache, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The contributions query and the commit sample ask for whole UTC days,
    so the same analysis repeated later that day (a retry after a timeout, say)
    is answered from the cache."""
    repos_payload = [_fake_repo("busy", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_contents(repos_payload)
    _mock_profile_readme()
    graphql = _mock_graphql(commit_activity=_activity_payload("2026-09-03"))
    commits = respx.get(url__startswith="https://api.github.com/repos/octocat/busy/commits").mock(
        return_value=Response(200, json=[])
    )
    morning = datetime.now(UTC).replace(hour=8, minute=15, second=42, microsecond=123456)

    async def analyse_at(moment: datetime) -> None:
        monkeypatch.setattr(profile_module, "datetime", frozen_at(moment))
        async with GitHubClient(token="ghs_test", cache=fake_cache) as gh:
            await ingest_profile("octocat", gh)

    await analyse_at(morning)
    graphql_calls = graphql.call_count
    await analyse_at(morning.replace(hour=19, minute=3, second=7, microsecond=654321))

    asked = [c for c in graphql.calls if b"query CommitActivity(" in c.request.content]
    assert len(asked) == 1
    assert graphql.call_count == graphql_calls
    assert commits.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_an_empty_profile_readme_repo_reads_as_no_readme() -> None:
    """`<user>/<user>` created but never pushed answers 409, like any empty repo."""
    repos_payload = [_fake_repo("alpha-api", language="Python")]
    _mock_user()
    _mock_repos(repos_payload)
    _mock_languages(repos_payload)
    _mock_commits(repos_payload)
    _mock_contents(repos_payload)
    _mock_graphql()
    respx.get("https://api.github.com/repos/octocat/octocat/readme").mock(
        return_value=Response(409, json={"message": "Git Repository is empty."})
    )

    async with GitHubClient(token="ghs_test") as gh:
        profile = await ingest_profile("octocat", gh)

    assert profile.profile_readme_chars == 0


@pytest.mark.asyncio
@respx.mock
async def test_ingest_profile_rejects_organizations() -> None:
    """
    GitHub orgs respond to /users/{login} with the same shape as users but
    `type: "Organization"`. The scoring engine assumes individual-developer
    semantics (pinned repos, contribution graph, PRs opened by user) and the
    GraphQL `user(login:)` query returns null for orgs, which previously
    null-deref'd in profile.py and surfaced as a generic 500 to the user.
    Now we detect early and raise NotAnIndividualError so the API layer
    can map it to a clean 422 with a helpful message.
    """
    from app.ingestion.profile import NotAnIndividualError

    respx.get("https://api.github.com/users/apache").mock(
        return_value=Response(
            200,
            json={
                "login": "apache",
                "id": 47359,
                "node_id": "MDEyOk9yZ2FuaXphdGlvbjQ3MzU5",
                "type": "Organization",
                "avatar_url": "https://avatars.githubusercontent.com/u/47359",
                "html_url": "https://github.com/apache",
            },
        )
    )

    async with GitHubClient(token="ghs_test") as gh:
        with pytest.raises(NotAnIndividualError) as excinfo:
            await ingest_profile("apache", gh)

    msg = str(excinfo.value)
    assert "apache" in msg
    assert "organization" in msg.lower()
    assert "username instead" in msg.lower() or "individual" in msg.lower()


# ─── Ingestion parallelism ───────────────────────────────────────────
#
# Ingestion issues every independent read at once and leaves the bound on
# in-flight requests to GitHubClient (tests/github/test_client.py), so the
# fake below is deliberately unbounded: it records what overlapped.


class FakeGitHubClient:
    """GitHubClient stand-in that records which reads were in flight together.

    A tiny `asyncio.sleep` inside every call forces genuine interleaving;
    without it fast coroutines could finish one by one and every overlap
    assertion would fail for the wrong reason.
    """

    def __init__(self, *, repo_count: int) -> None:
        self.repo_count = repo_count
        self.in_flight: list[str] = []
        self.overlapped: dict[str, set[str]] = {}
        self.peak_by_method: dict[str, int] = {}

    @contextlib.asynccontextmanager
    async def _call(self, method: str) -> AsyncIterator[None]:
        for other in self.in_flight:
            self.overlapped.setdefault(method, set()).add(other)
            self.overlapped.setdefault(other, set()).add(method)
        self.in_flight.append(method)
        self.peak_by_method[method] = max(
            self.peak_by_method.get(method, 0), self.in_flight.count(method)
        )
        try:
            await asyncio.sleep(0.005)
            yield
        finally:
            self.in_flight.remove(method)

    def ran_together(self, a: str, b: str) -> bool:
        return b in self.overlapped.get(a, set())

    async def get_user(self, login: str) -> dict[str, object]:
        async with self._call("get_user"):
            return {
                "login": login,
                "type": "User",
                "bio": None,
                "followers": 0,
                "public_repos": self.repo_count,
                "created_at": "2020-01-01T00:00:00Z",
                "company": None,
                "blog": None,
                "hireable": False,
            }

    async def list_repos(self, login: str) -> list[dict[str, object]]:
        async with self._call("list_repos"):
            return [
                {
                    "name": f"repo-{i}",
                    "full_name": f"{login}/repo-{i}",
                    "language": "Python",
                    "stargazers_count": 0,
                    "forks_count": 0,
                    "fork": False,
                    "size": 100,
                    "pushed_at": "2026-01-01T00:00:00Z",
                    "created_at": "2024-01-01T00:00:00Z",
                    "owner": {"login": login},
                }
                for i in range(self.repo_count)
            ]

    async def graphql(self, query: str, variables: dict[str, object]) -> dict[str, object]:
        operation = query.split("(", 1)[0].split()[-1]
        async with self._call(f"graphql:{operation}"):
            return {
                "user": {
                    "pinnedItems": {"totalCount": 0},
                    "hasSponsorsListing": False,
                    "isGitHubStar": False,
                    "isDeveloperProgramMember": False,
                    "contributionsCollection": {
                        "pullRequestReviewContributions": {"totalCount": 0}
                    },
                },
                "search": {"issueCount": 0, "nodes": []},
            }

    async def get_profile_readme(self, login: str) -> str | None:
        async with self._call("get_profile_readme"):
            return None

    async def get_repo_root_contents(self, owner: str, name: str) -> list[str]:
        async with self._call("get_repo_root_contents"):
            return []

    async def list_languages(self, owner: str, name: str) -> dict[str, int]:
        async with self._call("list_languages"):
            return {"Python": 100}

    async def list_commits(
        self,
        owner: str,
        name: str,
        author: str,
        since: str,
        per_page: int = 100,
        until: str | None = None,
    ) -> list[dict[str, object]]:
        async with self._call("list_commits"):
            return []


@pytest.mark.asyncio
async def test_independent_profile_reads_run_concurrently() -> None:
    """Repos, pinned items, external signals and the profile README don't
    depend on each other, so none of them should wait for another."""
    fake = FakeGitHubClient(repo_count=3)
    await ingest_profile("octocat", fake)

    assert fake.ran_together("list_repos", "get_profile_readme")
    assert fake.ran_together("list_repos", "graphql:PinnedRepos")
    assert fake.ran_together("graphql:ExternalPRs", "graphql:ExternalReviewCount")


@pytest.mark.asyncio
async def test_language_reads_run_concurrently() -> None:
    """Twenty repos' languages used to be fetched one after another."""
    fake = FakeGitHubClient(repo_count=20)
    await ingest_profile("octocat", fake)

    assert fake.peak_by_method["list_languages"] > 1


@pytest.mark.asyncio
async def test_per_repo_phases_overlap() -> None:
    fake = FakeGitHubClient(repo_count=12)
    await ingest_profile("octocat", fake)

    assert fake.ran_together("get_repo_root_contents", "list_languages")
    assert fake.ran_together("list_languages", "list_commits")
    assert fake.ran_together("list_languages", "graphql:CommitActivity")


@pytest.mark.asyncio
async def test_languages_keep_repo_order_when_fetched_concurrently() -> None:
    fake = FakeGitHubClient(repo_count=5)
    profile = await ingest_profile("octocat", fake)

    assert profile.languages == {"Python": 500}
