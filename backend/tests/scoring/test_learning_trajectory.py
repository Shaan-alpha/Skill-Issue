import pathlib
from datetime import UTC, datetime, timedelta

import pytest

from app.models import Opportunity, Profile, Repo, ScoreResult
from app.scoring import learning_trajectory as learning_module
from app.scoring.learning_trajectory import MAX_POINTS, score
from tests.clock import frozen_at


def _load(name: str) -> Profile:
    return Profile.model_validate_json(
        (pathlib.Path(__file__).parent.parent / "fixtures" / name).read_text()
    )


def test_student_profile_scores_low() -> None:
    profile = _load("profile_student.json")
    # Fresh account, no repos in last year, no commits
    profile.account_created_at = datetime.now(UTC) - timedelta(days=100)
    profile.repos = []
    profile.commit_dates = []

    result = score(profile)
    assert result.points == 0
    assert result.max_points == MAX_POINTS


def test_senior_profile_scores_high() -> None:
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)

    # 1. Old account
    profile.account_created_at = now - timedelta(days=365 * 5)

    # 2. Repo growth
    profile.repos = [
        Repo(
            name="r1",
            full_name="u/r1",
            primary_language="X",
            stars=0,
            forks=0,
            is_fork=False,
            has_readme=True,
            has_tests=False,
            has_ci=False,
            deployment_hints=[],
            last_commit_at=now,
            created_at=now - timedelta(days=10),
        ),
        Repo(
            name="r2",
            full_name="u/r2",
            primary_language="X",
            stars=0,
            forks=0,
            is_fork=False,
            has_readme=True,
            has_tests=False,
            has_ci=False,
            deployment_hints=[],
            last_commit_at=now,
            created_at=now - timedelta(days=20),
        ),
        Repo(
            name="r3",
            full_name="u/r3",
            primary_language="X",
            stars=0,
            forks=0,
            is_fork=False,
            has_readme=True,
            has_tests=False,
            has_ci=False,
            deployment_hints=[],
            last_commit_at=now,
            created_at=now - timedelta(days=30),
        ),
    ]

    # 3. YOY activity
    profile.commit_dates = [
        now - timedelta(days=5),
        now - timedelta(days=400),
    ]

    result = score(profile)
    assert result.points == 10
    assert len(result.evidence) == 3


def test_partial_signals() -> None:
    profile = _load("profile_oss.json")
    now = datetime.now(UTC)

    # Only account age
    profile.account_created_at = now - timedelta(days=365 * 4)
    profile.repos = []
    profile.commit_dates = [now - timedelta(days=5)]  # Only Y1

    result = score(profile)
    assert result.points == 3
    assert result.evidence[0].signal == "account_longevity"


# --- What's missed (v1.1.0): what time brings, and new projects -------------
NOW = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)


@pytest.fixture
def frozen(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(learning_module, "datetime", frozen_at(NOW))


def _learner(
    *, created: datetime, new_repos: int = 0, commit_days_ago: tuple[int, ...] = ()
) -> Profile:
    profile = _load("profile_oss.json")
    template = profile.repos[0]
    profile.account_created_at = created
    profile.repos = [
        template.model_copy(
            update={
                "name": f"n{i}",
                "full_name": f"u/n{i}",
                "is_fork": False,
                "created_at": NOW - timedelta(days=10 + i),
            }
        )
        for i in range(new_repos)
    ]
    profile.commit_dates = [NOW - timedelta(days=d) for d in commit_days_ago]
    return profile


def _move(result: ScoreResult, signal: str) -> Opportunity | None:
    return next((o for o in result.missed if o.signal == signal), None)


@pytest.mark.usefixtures("frozen")
def test_an_earned_signal_is_never_missed() -> None:
    profile = _learner(created=NOW - timedelta(days=5 * 365), new_repos=3, commit_days_ago=(5, 400))

    result = score(profile)

    assert result.points == MAX_POINTS
    assert result.missed == []


@pytest.mark.usefixtures("frozen")
def test_a_young_account_names_the_day_it_turns_three() -> None:
    profile = _learner(created=datetime(2024, 3, 1, 9, 0, tzinfo=UTC))

    assert _move(score(profile), "account_longevity") == Opportunity(
        signal="account_longevity",
        points=3,
        action="Comes with time: the account turns three on 2027-03-01",
        effort="time",
    )


@pytest.mark.usefixtures("frozen")
def test_an_account_born_on_a_leap_day_turns_three_on_the_first_of_march() -> None:
    profile = _learner(created=datetime(2024, 2, 29, 9, 0, tzinfo=UTC))

    move = _move(score(profile), "account_longevity")

    assert move is not None
    assert move.action == "Comes with time: the account turns three on 2027-03-01"


@pytest.mark.usefixtures("frozen")
def test_one_year_of_commits_waits_for_the_next() -> None:
    profile = _learner(created=NOW - timedelta(days=5 * 365), commit_days_ago=(5,))

    assert _move(score(profile), "yoy_activity") == Opportunity(
        signal="yoy_activity",
        points=4,
        action="Comes with time: commits in two consecutive years",
        effort="time",
    )


@pytest.mark.usefixtures("frozen")
def test_too_few_new_projects_say_how_many_more() -> None:
    profile = _learner(created=NOW - timedelta(days=5 * 365), new_repos=1)

    assert _move(score(profile), "repo_growth") == Opportunity(
        signal="repo_growth",
        points=3,
        action="Start 2 more projects this year",
        now="1 of 3 this year",
        effort="project",
    )


@pytest.mark.usefixtures("frozen")
def test_one_project_short_reads_in_the_singular() -> None:
    profile = _learner(created=NOW - timedelta(days=5 * 365), new_repos=2)

    move = _move(score(profile), "repo_growth")

    assert move is not None
    assert (move.action, move.now) == ("Start 1 more project this year", "2 of 3 this year")
