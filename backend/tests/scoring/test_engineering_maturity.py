import pathlib
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.models import Opportunity, Profile, Repo, ScoreResult
from app.scoring.engineering_maturity import MAX_POINTS, score


def _load(name: str) -> Profile:
    return Profile.model_validate_json(
        (pathlib.Path(__file__).parent.parent / "fixtures" / name).read_text()
    )


def test_student_profile_scores_low() -> None:
    profile = _load("profile_student.json")
    result = score(profile)
    # The student profile gets 4 pts for Python (typed language)
    # But lacks size, CI, deployment+tests, and significant language diversity
    assert 0 <= result.points <= 8
    assert result.max_points == MAX_POINTS == 20


def test_senior_profile_scores_high() -> None:
    profile = _load("profile_senior.json")
    profile.repos[0].size_kb = 250  # Give it the size points
    result = score(profile)
    assert result.points >= 16
    assert len(result.evidence) >= 4


def test_evidence_weights_sum_to_points() -> None:
    profile = _load("profile_oss.json")
    profile.repos[0].size_kb = 250
    result = score(profile)
    assert sum(e.weight for e in result.evidence) == result.points


def test_engineering_maturity_uses_workflow_count_when_available() -> None:
    profile = _load("profile_senior.json")
    profile.workflow_counts = {profile.repos[0].full_name: 3, profile.repos[1].full_name: 2}
    result = score(profile)
    ci_evidence = next(e for e in result.evidence if e.signal == "ci_culture")
    assert "workflows" in ci_evidence.detail.lower()


def _signals_for_primary_language(language: str) -> set[str]:
    profile = _load("profile_student.json")
    for repo in profile.repos:
        repo.primary_language = language
    return {e.signal for e in score(profile).evidence}


# Exact GitHub Linguist names (2026-10-13 research). Compile-time type checking
# is mandatory or the ecosystem default for each of these.
@pytest.mark.parametrize(
    "language",
    [
        "TypeScript",
        "Rust",
        "Go",
        "Dart",
        "Scala",
        "Haskell",
        "Zig",
        "OCaml",
        "F#",
        "Elm",
        "Gleam",
        "Crystal",
        "Nim",
        "D",
        "Fortran",
        "Ada",
        "Solidity",
        "Apex",
        "Visual Basic .NET",
        "Pascal",
        "PureScript",
        "ReScript",
        "Reason",
        "Haxe",
        "Vala",
        "V",
        "Odin",
        "Mojo",
        "Idris",
        "Lean",
        "Move",
        "Cairo",
        "Standard ML",
        "Agda",
        "Chapel",
        "Ballerina",
        "Objective-C",
        "Objective-C++",
        "Hack",
    ],
)
def test_statically_typed_primary_language_earns_the_typed_signal(language: str) -> None:
    assert "typed_language" in _signals_for_primary_language(language)


# Dynamic, or typing that is opt-in rather than the default.
@pytest.mark.parametrize(
    "language", ["JavaScript", "Ruby", "PHP", "Elixir", "Julia", "Groovy", "Luau", "Shell"]
)
def test_dynamic_primary_language_does_not_earn_the_typed_signal(language: str) -> None:
    assert "typed_language" not in _signals_for_primary_language(language)


def _evidence(profile: Profile, signal: str) -> list[tuple[str, int]]:
    return [(e.detail, e.weight) for e in score(profile).evidence if e.signal == signal]


def test_commit_subject_quality_is_shown_as_evidence() -> None:
    profile = _load("profile_student.json")
    profile.commit_subjects = ["Add retry budget to the GitHub client"] * 9 + ["wip"] * 3

    assert _evidence(profile, "commit_quality") == [
        ("75% of 12 commit subjects are specific and fit in 72 characters", 0)
    ]


def test_too_few_commits_to_judge_shows_no_commit_quality() -> None:
    profile = _load("profile_student.json")
    profile.commit_subjects = ["Add retry budget to the GitHub client"] * 9

    assert _evidence(profile, "commit_quality") == []


def test_dependency_manifests_are_shown_as_evidence() -> None:
    profile = _load("profile_senior.json")
    profile.repos[0].manifests = ["package.json", "pyproject.toml"]
    profile.repos[1].manifests = ["Cargo.toml"]

    assert _evidence(profile, "dependency_hygiene") == [
        ("Dependency manifests in 2 repos: Cargo.toml, package.json, pyproject.toml", 0)
    ]


def test_one_repo_with_manifests_reads_as_one_repo() -> None:
    profile = _load("profile_senior.json")
    profile.repos[0].manifests = ["package.json"]

    assert _evidence(profile, "dependency_hygiene") == [
        ("Dependency manifests in 1 repo: package.json", 0)
    ]


def test_evidence_rows_add_no_points() -> None:
    profile = _load("profile_senior.json")
    before = score(profile).points
    profile.commit_subjects = ["Add retry budget to the GitHub client"] * 20
    profile.repos[0].manifests = ["package.json"]

    assert score(profile).points == before


def test_a_single_workflow_is_not_pluralised() -> None:
    # The evidence read "1 workflows across top repos".
    profile = _load("profile_senior.json")
    profile.workflow_counts = {profile.repos[0].full_name: 1}
    ci = next(e for e in score(profile).evidence if e.signal == "ci_culture")
    assert "1 workflow across" in ci.detail
    assert "1 workflows" not in ci.detail


# --- What's missed (v1.1.0): every unearned signal as a move -----------------


def _repo(name: str, **overrides: Any) -> Repo:
    """A JavaScript repository that earns nothing unless told to."""
    fields: dict[str, Any] = {
        "name": name,
        "full_name": f"alice/{name}",
        "primary_language": "JavaScript",
        "stars": 0,
        "forks": 0,
        "is_fork": False,
        "has_readme": False,
        "has_tests": False,
        "has_ci": False,
        "deployment_hints": [],
        "size_kb": 10,
        "last_commit_at": None,
        "created_at": datetime.now(UTC) - timedelta(days=400),
    }
    return Repo(**{**fields, **overrides})


def _profile(repos: list[Repo], **overrides: Any) -> Profile:
    fields: dict[str, Any] = {
        "username": "alice",
        "bio": None,
        "profile_readme_chars": 0,
        "followers": 0,
        "public_repos": len(repos),
        "languages": {"JavaScript": 1000} if repos else {},
        "repos": repos,
        "external_prs_merged": 0,
        "external_reviews": 0,
        "commit_dates": [],
        "account_created_at": datetime.now(UTC) - timedelta(days=400),
    }
    return Profile(**{**fields, **overrides})


def _move(result: ScoreResult, signal: str) -> Opportunity | None:
    return next((o for o in result.missed if o.signal == signal), None)


def test_an_earned_signal_is_never_missed() -> None:
    repos = [
        _repo("a", primary_language="TypeScript", has_ci=True, size_kb=250),
        _repo("b", has_ci=True, has_tests=True, deployment_hints=["dockerfile"]),
        _repo("c", has_ci=True),
    ]
    profile = _profile(repos, languages={"TypeScript": 900, "JavaScript": 100})

    result = score(profile)

    assert result.points == MAX_POINTS
    assert result.missed == []


def test_missed_points_add_up_to_the_bucket_when_nothing_is_earned() -> None:
    result = score(_profile([_repo("a")]))

    assert result.points == 0
    assert sum(o.points for o in result.missed) == MAX_POINTS


def test_a_missing_typed_language_is_a_project() -> None:
    move = _move(score(_profile([_repo("a")])), "typed_language")

    assert move == Opportunity(
        signal="typed_language",
        points=4,
        action="Build a project in a statically typed language (TypeScript, Go, Rust…)",
        effort="project",
    )


def test_a_missing_second_language_is_a_project() -> None:
    move = _move(score(_profile([_repo("a")])), "language_diversity")

    assert move == Opportunity(
        signal="language_diversity",
        points=4,
        action="Write at least 5% of your code in a second language",
        effort="project",
    )


def test_a_missing_substantial_repo_names_the_largest_one() -> None:
    repos = [_repo("a", size_kb=120), _repo("b", size_kb=40)]

    move = _move(score(_profile(repos)), "multi_folder_structure")

    assert move == Opportunity(
        signal="multi_folder_structure",
        points=4,
        action="Build a project past 200 KB of code",
        now="largest: 120 KB",
        effort="project",
    )


def test_a_missing_ci_culture_says_how_many_more_repositories() -> None:
    repos = [_repo("a", has_ci=True), _repo("b"), _repo("c")]

    move = _move(score(_profile(repos)), "ci_culture")

    assert move == Opportunity(
        signal="ci_culture",
        points=4,
        action="Add CI to 2 more repositories",
        now="1 of 3",
        effort="hour",
    )


def test_one_repository_short_of_ci_culture_reads_in_the_singular() -> None:
    repos = [_repo("a", has_ci=True), _repo("b", has_ci=True), _repo("c")]

    move = _move(score(_profile(repos)), "ci_culture")

    assert move is not None
    assert (move.action, move.now) == ("Add CI to 1 more repository", "2 of 3")


def test_missing_production_readiness_is_a_project() -> None:
    move = _move(score(_profile([_repo("a")])), "production_ready")

    assert move == Opportunity(
        signal="production_ready",
        points=4,
        action="Add tests to a project that has deployment files",
        effort="project",
    )


def test_without_repositories_every_move_starts_from_nothing() -> None:
    result = score(_profile([]))

    assert [o.signal for o in result.missed] == [
        "typed_language",
        "language_diversity",
        "multi_folder_structure",
        "ci_culture",
        "production_ready",
    ]
    assert _move(result, "multi_folder_structure").now is None  # type: ignore[union-attr]
    assert _move(result, "ci_culture").now == "0 of 3"  # type: ignore[union-attr]
