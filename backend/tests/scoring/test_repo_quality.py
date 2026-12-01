from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.models import Opportunity, Profile, Repo, ScoreResult
from app.scoring.repo_quality import MAX_POINTS, score

FIXTURES = Path(__file__).parent.parent / "fixtures"


def _load(name: str) -> Profile:
    return Profile.model_validate_json((FIXTURES / name).read_text())


# `recent_activity` (6 pts) fires on a non-fork commit inside a rolling 90-day
# window measured from `datetime.now(UTC)`, so a fixture with a hardcoded
# `last_commit_at` silently stops earning it once the file ages past 90 days —
# the suite goes red on a calendar date with no code change. That is exactly
# what happened on 2026-07-31: `profile_oss.json`'s newest commit (2026-05-01)
# turned 91 days old overnight and this file's 20-point expectation broke.
# `profile_senior.json` (2026-05-10) was 8 days behind it.
#
# Pin the recency-sensitive dates relative to now, the way `test_consistency.py`
# and `test_learning_trajectory.py` already do for the other time-windowed
# scorers, so these tests assert the scoring rule instead of the calendar.
def _with_recent_commit(profile: Profile) -> Profile:
    """Make the profile's newest repo unambiguously inside the 90-day window."""
    profile.repos[0].last_commit_at = datetime.now(UTC) - timedelta(days=1)
    return profile


def _with_stale_commits(profile: Profile) -> Profile:
    """Push every repo well outside the 90-day window."""
    stale = datetime.now(UTC) - timedelta(days=365)
    for repo in profile.repos:
        repo.last_commit_at = stale
    return profile


def test_student_profile_scores_zero() -> None:
    result = score(_with_stale_commits(_load("profile_student.json")))

    assert result.points == 0
    assert result.max_points == MAX_POINTS == 30
    assert result.evidence == []


def test_oss_profile_scores_twenty_without_deployment_hint() -> None:
    result = score(_with_recent_commit(_load("profile_oss.json")))

    assert result.points == 20
    assert [e.signal for e in result.evidence] == [
        "readme_majority",
        "testing_or_ci",
        "recent_activity",
    ]


def test_recent_activity_does_not_fire_once_every_commit_is_stale() -> None:
    result = score(_with_stale_commits(_load("profile_oss.json")))

    assert not any(e.signal == "recent_activity" for e in result.evidence)
    assert result.points == 14


def test_senior_profile_scores_twenty_six_until_license_signal_lands() -> None:
    result = score(_with_recent_commit(_load("profile_senior.json")))

    assert result.points == 26
    assert len(result.evidence) == 4


def test_evidence_weights_sum_to_points() -> None:
    result = score(_with_recent_commit(_load("profile_oss.json")))

    assert sum(e.weight for e in result.evidence) == result.points


def test_repo_quality_license_majority_fires_when_half_or_more_licensed() -> None:
    from app.models import Profile
    from app.scoring import repo_quality

    profile = Profile.model_validate_json((FIXTURES / "profile_senior.json").read_text())
    profile.licensed_repos = [r.full_name for r in profile.repos[: len(profile.repos) // 2 + 1]]
    result = repo_quality.score(profile)
    assert any(e.signal == "license_majority" for e in result.evidence)
    assert result.points >= 4


def test_repo_quality_license_majority_does_not_fire_when_few_licensed() -> None:
    from app.models import Profile
    from app.scoring import repo_quality

    profile = Profile.model_validate_json((FIXTURES / "profile_senior.json").read_text())
    profile.licensed_repos = [profile.repos[0].full_name]
    result = repo_quality.score(profile)
    assert not any(e.signal == "license_majority" for e in result.evidence)


def test_readme_depth_is_shown_as_evidence() -> None:
    profile = _with_recent_commit(_load("profile_senior.json"))
    profile.repos[0].readme_bytes = 4096
    profile.repos[1].readme_bytes = 2048
    before = score(profile).points

    rows = [(e.detail, e.weight) for e in score(profile).evidence if e.signal == "readme_depth"]
    assert rows == [("READMEs average 3.0 KB across 2 repos", 0)]
    assert score(profile).points == before


def test_readme_majority_counts_only_repos_whose_roots_were_read() -> None:
    """Ingestion reads root listings for the 20 most recently pushed repos;
    past those a README is unknown, not missing. Dividing by every repo made a
    majority unreachable past forty repos."""
    profile = _load("profile_oss.json")
    template = profile.repos[0]
    profile.repos = [
        template.model_copy(
            update={
                "name": f"r{i}",
                "full_name": f"x/r{i}",
                "is_fork": False,
                "has_readme": i < 15,
                "root_inspected": i < 20,
            }
        )
        for i in range(50)
    ]

    rows = [(e.detail, e.weight) for e in score(profile).evidence if e.signal == "readme_majority"]

    assert rows == [("75% of the 20 most recently pushed non-fork repos have READMEs", 6)]


def test_readme_majority_speaks_for_every_repo_when_all_were_read() -> None:
    profile = _load("profile_oss.json")
    template = profile.repos[0]
    profile.repos = [
        template.model_copy(
            update={"name": f"r{i}", "full_name": f"x/r{i}", "is_fork": False, "has_readme": i < 3}
        )
        for i in range(4)
    ]

    rows = [e.detail for e in score(profile).evidence if e.signal == "readme_majority"]

    assert rows == ["75% of non-fork repos have READMEs"]


def test_evidence_names_its_scope_when_the_repo_list_was_capped() -> None:
    """Past 100 repos only the most recently updated are listed, so neither
    the licence nor the README row may read as the account's whole set, and
    the README row's push order covers only the listed repos."""
    profile = _load("profile_oss.json")
    template = profile.repos[0]
    profile.repos = [
        template.model_copy(
            update={
                "name": f"r{i}",
                "full_name": f"x/r{i}",
                "is_fork": False,
                "has_readme": True,
                "has_license": True,
            }
        )
        for i in range(12)
    ]
    profile.licensed_repos = [r.full_name for r in profile.repos[:9]]
    profile.repo_list_capped = True

    details = {e.signal: e.detail for e in score(profile).evidence}

    assert details["license_majority"] == (
        "9/12 of the most recently updated non-fork repos carry a recognised SPDX license"
    )
    assert details["readme_majority"] == (
        "100% of the 12 most recently pushed of the most recently updated non-fork repos "
        "have READMEs"
    )


# --- What's missed (v1.1.0): every unearned signal as a move -----------------


def _repo(name: str, **overrides: Any) -> Repo:
    """A repository that earns nothing unless told to."""
    fields: dict[str, Any] = {
        "name": name,
        "full_name": f"alice/{name}",
        "primary_language": "Python",
        "stars": 0,
        "forks": 0,
        "is_fork": False,
        "has_readme": False,
        "has_tests": False,
        "has_ci": False,
        "deployment_hints": [],
        "last_commit_at": datetime.now(UTC) - timedelta(days=365),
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
        "languages": {},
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
        _repo(
            name,
            has_readme=True,
            has_tests=True,
            has_ci=True,
            has_license=True,
            deployment_hints=["dockerfile"],
            last_commit_at=datetime.now(UTC) - timedelta(days=1),
        )
        for name in ("a", "b")
    ]
    profile = _profile(repos, licensed_repos=["alice/a", "alice/b"], licences_checked=True)

    result = score(profile)

    assert result.points == MAX_POINTS
    assert result.missed == []


def test_missed_points_add_up_to_the_bucket_when_nothing_is_earned() -> None:
    """Each move is worth what its signal's evidence row would be."""
    profile = _profile([_repo("a"), _repo("b")], licences_checked=True)

    result = score(profile)

    assert result.points == 0
    assert sum(o.points for o in result.missed) == MAX_POINTS


def test_a_missing_readme_majority_says_how_many_more() -> None:
    repos = [_repo("a", has_readme=True), _repo("b"), _repo("c"), _repo("d")]

    move = _move(score(_profile(repos)), "readme_majority")

    assert move == Opportunity(
        signal="readme_majority",
        points=6,
        action="Add a README to 1 more of the recently pushed repositories",
        now="1 of 4 have one",
        effort="hour",
    )


def test_no_readme_move_when_no_root_listing_was_read() -> None:
    """A README past the inspected repos is unknown, not missing, so the plan
    never suggests adding one that may already be there."""
    repos = [_repo("a", root_inspected=False), _repo("b", root_inspected=False)]

    assert _move(score(_profile(repos)), "readme_majority") is None


def test_missing_tests_or_ci_steers_toward_a_ci_workflow() -> None:
    move = _move(score(_profile([_repo("a")])), "testing_or_ci")

    assert move == Opportunity(
        signal="testing_or_ci",
        points=8,
        action="Set up a CI workflow that runs your tests or linter on one repository",
        effort="hour",
    )


def test_a_missing_deployment_config_is_an_hours_move() -> None:
    move = _move(score(_profile([_repo("a")])), "deployment_hint")

    assert move == Opportunity(
        signal="deployment_hint",
        points=6,
        action="Add a deployment config (Dockerfile, vercel.ts, fly.toml…) to a project",
        effort="hour",
    )


def test_missing_recent_activity_says_when_the_last_commit_was() -> None:
    repos = [
        _repo("a", last_commit_at=datetime.now(UTC) - timedelta(days=120)),
        _repo("b", last_commit_at=datetime.now(UTC) - timedelta(days=300)),
    ]

    move = _move(score(_profile(repos)), "recent_activity")

    assert move == Opportunity(
        signal="recent_activity",
        points=6,
        action="Push a commit to one of your own repositories",
        now="last commit 120 days ago",
        effort="hour",
    )


def test_missing_recent_activity_without_a_known_commit_states_no_now() -> None:
    move = _move(score(_profile([_repo("a", last_commit_at=None)])), "recent_activity")

    assert move is not None
    assert move.now is None


def test_a_licence_move_below_professional_unlocks_at_professional() -> None:
    """Licence points count only from Professional Developer, but ingestion
    knows every licence, so where the profile stands can still be said."""
    repos = [_repo("a", has_license=True), _repo("b"), _repo("c"), _repo("d")]

    move = _move(score(_profile(repos, licences_checked=False)), "license_majority")

    assert move == Opportunity(
        signal="license_majority",
        points=4,
        action="Add a licence to 1 more repository",
        now="1 of 4 licensed",
        effort="hour",
        unlocks_at="Professional Developer",
    )


def test_a_licence_move_once_licences_were_checked_is_an_ordinary_move() -> None:
    repos = [_repo("a", has_license=True), _repo("b"), _repo("c"), _repo("d")]
    profile = _profile(repos, licensed_repos=["alice/a"], licences_checked=True)

    move = _move(score(profile), "license_majority")

    assert move == Opportunity(
        signal="license_majority",
        points=4,
        action="Add a licence to 1 more repository",
        now="1 of 4 licensed",
        effort="hour",
    )


def test_a_licence_move_counts_what_is_left() -> None:
    profile = _profile([_repo(n) for n in "abcd"], licences_checked=True)

    move = _move(score(profile), "license_majority")

    assert move is not None
    assert move.action == "Add a licence to 2 more repositories"
    assert move.now == "0 of 4 licensed"


def test_no_licence_move_when_the_majority_is_licensed_but_not_yet_counted() -> None:
    """Below Professional the points arrive on their own at that tier: there
    is nothing to add, so nothing is suggested."""
    repos = [_repo(n, has_license=n != "d") for n in "abcd"]

    assert _move(score(_profile(repos, licences_checked=False)), "license_majority") is None


def test_without_repositories_only_the_count_free_moves_are_offered() -> None:
    """With nothing listed there is no "N more of M" to say; the moves that
    start a first repository still apply."""
    result = score(_profile([]))

    assert {o.signal for o in result.missed} == {
        "testing_or_ci",
        "deployment_hint",
        "recent_activity",
    }
