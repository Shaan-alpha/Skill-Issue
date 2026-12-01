import pathlib
from datetime import UTC, datetime, timedelta

import pytest

from app.models import Opportunity, Profile, ScoreResult
from app.scoring import consistency as consistency_module
from app.scoring.consistency import MAX_POINTS, score
from tests.clock import frozen_at


def _load(name: str) -> Profile:
    return Profile.model_validate_json(
        (pathlib.Path(__file__).parent.parent / "fixtures" / name).read_text()
    )


def test_student_profile_scores_low() -> None:
    profile = _load("profile_student.json")
    profile.commit_dates = []
    result = score(profile)
    assert result.points == 0
    assert result.max_points == MAX_POINTS


def test_consistent_profile_scores_high() -> None:
    profile = _load("profile_senior.json")
    # A commit day every 5 days across the whole last year (73 days), as
    # datetimes (matching the Profile schema and what Pydantic produces in prod
    # when ingestion passes YYYY-MM-DD strings). The window must be covered end
    # to end: a profile active only in its last 195 days had a 170-day silence.
    now = datetime.now(UTC)
    profile.commit_dates = [now - timedelta(days=i * 5) for i in range(73)]
    result = score(profile)
    assert result.points == 10  # 4 (cadence) + 3 (gap < 60) + 3 (vol >= 30)
    assert len(result.evidence) == 3


def test_dry_spell_scores_low() -> None:
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)
    profile.commit_dates = [
        now - timedelta(days=1),
        now - timedelta(days=80),
    ]
    result = score(profile)
    # Cadence: might hit 2 months but not 3 -> 0 pts
    # Gap: 79 days > 60 -> 0 pts
    # Volume: 2 < 30 -> 0 pts
    assert result.points <= 4


def _signals(profile: Profile) -> set[str]:
    return {e.signal for e in score(profile).evidence}


def test_single_recent_commit_is_not_a_low_dry_spell() -> None:
    """One commit day ten days ago means the user was silent for the ~355 days
    before it. The gap from the start of the window counts as a dry spell."""
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)
    profile.account_created_at = now - timedelta(days=5 * 365)
    profile.commit_dates = [now - timedelta(days=10)]

    assert "low_dry_spell" not in _signals(profile)


def test_volume_counts_only_commit_days_in_the_last_year() -> None:
    """Ingestion collects two years of commit days (Learning Trajectory needs the
    older year), but the volume rule and its evidence are about the last year."""
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)
    profile.account_created_at = now - timedelta(days=5 * 365)
    last_year = [now - timedelta(days=10 * i + 1) for i in range(20)]
    year_before = [now - timedelta(days=400 + 20 * i) for i in range(15)]
    profile.commit_dates = sorted(last_year + year_before)

    result = score(profile)
    assert "high_volume" not in {e.signal for e in result.evidence}
    assert not any("35" in e.detail for e in result.evidence)


def test_a_gap_older_than_a_year_does_not_cost_the_dry_spell_points() -> None:
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)
    profile.account_created_at = now - timedelta(days=5 * 365)
    steady_last_year = [now - timedelta(days=5 * i) for i in range(73)]
    old_gap = [now - timedelta(days=450), now - timedelta(days=550)]
    profile.commit_dates = sorted(steady_last_year + old_gap)

    assert "low_dry_spell" in _signals(profile)


def test_an_account_younger_than_a_year_is_judged_from_its_creation() -> None:
    """A dry spell cannot predate the account. Committing weekly since creation
    100 days ago is consistent, not a 265-day silence."""
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)
    profile.account_created_at = now - timedelta(days=100)
    profile.commit_dates = [now - timedelta(days=d) for d in range(95, 0, -7)]

    assert "low_dry_spell" in _signals(profile)


def test_a_cut_off_commit_history_is_not_read_as_a_dry_spell() -> None:
    """Ingestion reads each repo's 100 most recent commits. A developer who
    commits every three days arrives with ~300 days of history and nothing
    before it; that missing stretch is the page limit, not silence."""
    profile = _load("profile_senior.json")
    profile.account_created_at = datetime(2015, 1, 1, tzinfo=UTC)
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    profile.commit_dates = [today - timedelta(days=3 * i) for i in range(100)]
    profile.commit_history_complete_since = min(profile.commit_dates)

    assert "low_dry_spell" in _signals(profile)


def test_gaps_before_the_history_is_complete_are_not_judged() -> None:
    """A sparse repo's old commits can't show a dry spell in the months where
    a busier repo's commits were cut off."""
    profile = _load("profile_senior.json")
    profile.account_created_at = datetime(2015, 1, 1, tzinfo=UTC)
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    busy = [today - timedelta(days=i) for i in range(100)]
    profile.commit_dates = [today - timedelta(days=250), *busy]
    profile.commit_history_complete_since = min(busy)

    assert "low_dry_spell" in _signals(profile)


def test_a_one_day_gap_reads_as_one_day() -> None:
    profile = _load("profile_senior.json")
    profile.account_created_at = datetime(2015, 1, 1, tzinfo=UTC)
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    profile.commit_dates = [today - timedelta(days=i) for i in range(366)]

    details = [e.detail for e in score(profile).evidence if e.signal == "low_dry_spell"]
    assert details == ["Longest gap between commits was 1 day (< 60)"]


def _dry_spell(profile: Profile) -> list[str]:
    return [e.detail for e in score(profile).evidence if e.signal == "low_dry_spell"]


def _midnight() -> datetime:
    return datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def test_a_burst_too_short_to_hold_a_dry_spell_earns_nothing() -> None:
    """A full page of commits from the last five days says nothing about the
    rest of the year. A stretch shorter than 60 days can't show a 60-day gap,
    so judging it alone would hand out the points to any burst."""
    profile = _load("profile_senior.json")
    profile.account_created_at = datetime(2015, 1, 1, tzinfo=UTC)
    today = _midnight()
    burst = [today - timedelta(days=i) for i in range(5)]
    profile.commit_dates = [today - timedelta(days=300), today - timedelta(days=290), *burst]
    profile.commit_history_complete_since = min(burst)

    assert _dry_spell(profile) == []


def test_evidence_names_where_a_cut_off_history_was_judged_from() -> None:
    """Judged only from the day the history is complete, the evidence says so
    rather than claiming the whole year."""
    profile = _load("profile_senior.json")
    profile.account_created_at = datetime(2015, 1, 1, tzinfo=UTC)
    today = _midnight()
    profile.commit_dates = [today - timedelta(days=3 * i) for i in range(100)]
    start = min(profile.commit_dates)
    profile.commit_history_complete_since = start

    assert _dry_spell(profile) == [
        f"Longest gap between commits since {start.day} {start:%b %Y} was 3 days (< 60); "
        "earlier commits were only partly read"
    ]


def test_visible_gaps_bound_the_hidden_ones() -> None:
    """Commits a cut-off page hid could only shorten the gaps, so when the
    commits that were read already show no 60-day gap, the year is judged."""
    profile = _load("profile_senior.json")
    profile.account_created_at = datetime(2015, 1, 1, tzinfo=UTC)
    today = _midnight()
    busy = [today - timedelta(days=i) for i in range(30)]
    steady = [today - timedelta(days=20 * i) for i in range(19)]
    profile.commit_dates = sorted(set(busy + steady))
    profile.commit_history_complete_since = min(busy)

    assert _dry_spell(profile) == ["Longest gap between commits was at most 20 days (< 60)"]


def test_consistency_appends_cross_repo_evidence_when_available() -> None:
    profile = _load("profile_senior.json")
    now = datetime.now(UTC)
    profile.commit_dates = [now - timedelta(days=i * 5) for i in range(40)]
    profile.cross_repo_contribution_count = 8
    result = score(profile)
    assert any(e.signal == "cross_repo_breadth" for e in result.evidence)


_WHY = "GitHub didn't return activity across all repositories"
_FALLBACK_NOTE = f"Counted from the 5 most recently pushed own repositories only: {_WHY}"


def _every_fifth_day(profile: Profile) -> Profile:
    now = datetime.now(UTC)
    profile.commit_dates = [now - timedelta(days=i * 5) for i in range(73)]
    return profile


def test_volume_evidence_names_public_repositories() -> None:
    profile = _every_fifth_day(_load("profile_senior.json"))

    details = {e.signal: e.detail for e in score(profile).evidence}

    assert (
        details["high_volume"] == "Committed on 73 days in the last year across public repositories"
    )


def test_volume_is_a_floor_when_older_days_were_cut_off() -> None:
    """A repository's page of days was cut off inside the year: days before
    it went unread, so the count is a lower bound."""
    profile = _every_fifth_day(_load("profile_senior.json"))
    profile.commit_history_complete_since = datetime.now(UTC) - timedelta(days=100)

    details = {e.signal: e.detail for e in score(profile).evidence}

    assert details["high_volume"] == (
        "Committed on at least 73 days in the last year across public repositories"
    )


def test_volume_is_exact_when_the_cut_off_predates_the_year() -> None:
    profile = _every_fifth_day(_load("profile_senior.json"))
    profile.commit_history_complete_since = datetime.now(UTC) - timedelta(days=500)

    details = {e.signal: e.detail for e in score(profile).evidence}

    assert (
        details["high_volume"] == "Committed on 73 days in the last year across public repositories"
    )


def test_a_fallback_sample_says_what_it_counted() -> None:
    profile = _every_fifth_day(_load("profile_senior.json"))  # 6 own repos
    profile.commit_activity_scope = "own_recent_repos"
    profile.commit_sample_repo_count = 5

    result = score(profile)
    rows = {e.signal: (e.detail, e.weight) for e in result.evidence}

    assert rows["high_volume"][0] == "Committed on 73 days in the last year"
    assert rows["commit_activity_scope"] == (_FALLBACK_NOTE, 0)
    assert result.points == 10


def test_the_fallback_note_shows_even_without_commit_days() -> None:
    profile = _load("profile_senior.json")
    profile.commit_dates = []
    profile.commit_activity_scope = "own_recent_repos"
    profile.commit_sample_repo_count = 5

    result = score(profile)

    assert result.points == 0
    assert [(e.signal, e.detail) for e in result.evidence] == [
        ("commit_activity_scope", _FALLBACK_NOTE)
    ]


def _sampled(profile: Profile, own: int, sampled: int, *, capped: bool = False) -> Profile:
    """A fallback profile with `own` own repositories, `sampled` of them sampled."""
    template = profile.repos[0]
    profile.repos = [
        template.model_copy(update={"name": f"r{i}", "full_name": f"x/r{i}", "is_fork": False})
        for i in range(own)
    ]
    profile.repo_list_capped = capped
    profile.commit_activity_scope = "own_recent_repos"
    profile.commit_sample_repo_count = sampled
    return profile


@pytest.mark.parametrize(
    ("own", "sampled", "capped", "note"),
    [
        (6, 5, False, _FALLBACK_NOTE),
        (3, 3, False, f"Counted from all 3 own repositories only: {_WHY}"),
        (1, 1, False, f"Counted from the one own repository only: {_WHY}"),
        (0, 0, False, f"No own repositories to count commits from: {_WHY}"),
        (
            12,
            5,
            True,
            "Counted from the 5 most recently pushed of the most recently updated own "
            f"repositories only: {_WHY}",
        ),
    ],
)
def test_the_fallback_note_says_which_repositories_were_counted(
    own: int, sampled: int, capped: bool, note: str
) -> None:
    profile = _sampled(_load("profile_senior.json"), own, sampled, capped=capped)

    details = {e.signal: e.detail for e in score(profile).evidence}

    assert details["commit_activity_scope"] == note


# --- v1.0.19: cadence over rolling 30-day windows ---------------------------
# The calendar rule ("each of the last 3 months") counted the current month,
# so on the 1st a daily committer lost the 4 points until their next commit.
NOW = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)


def _profile_with(dates, complete_since=None) -> Profile:
    profile = _load("profile_senior.json")
    profile.account_created_at = NOW - timedelta(days=5 * 365)
    profile.commit_dates = dates
    profile.commit_history_complete_since = complete_since
    return profile


def test_a_daily_committer_keeps_the_cadence_points_on_the_first_of_a_month(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    result = score(_profile_with([NOW - timedelta(days=d) for d in range(1, 365)]))
    assert "active_cadence" in {e.signal for e in result.evidence}
    assert result.points == 10


def test_a_month_long_hole_in_the_middle_window_loses_the_cadence_points(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    days = [d for d in range(1, 365) if not 30 <= d <= 60]
    result = score(_profile_with([NOW - timedelta(days=d) for d in days]))
    assert "active_cadence" not in {e.signal for e in result.evidence}
    assert result.points == 6  # a 31-day gap is under 60, and the volume holds


def test_an_empty_third_period_loses_the_cadence_points(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    days = [d for d in range(1, 365) if not 60 <= d <= 90]
    assert "active_cadence" not in _signals(_profile_with([NOW - timedelta(days=d) for d in days]))


def test_a_commit_exactly_thirty_days_back_counts_for_the_second_window(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    dates = [NOW - timedelta(days=1), NOW - timedelta(days=30), NOW - timedelta(days=75)]
    assert "active_cadence" in _signals(_profile_with(dates))


def test_windows_before_an_unread_history_count_as_met(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    recent = [NOW - timedelta(days=d) for d in range(0, 20)]
    assert "active_cadence" in _signals(_profile_with(recent, NOW - timedelta(days=20)))
    assert "active_cadence" not in _signals(_profile_with(recent))


def test_a_period_before_the_account_existed_is_never_assumed_met(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    recent = [NOW - timedelta(days=d) for d in range(0, 20)]
    profile = _profile_with(recent, NOW - timedelta(days=20))
    profile.account_created_at = NOW - timedelta(days=40)
    assert "active_cadence" not in _signals(profile)


def test_the_cadence_evidence_names_the_thirty_day_periods(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    result = score(_profile_with([NOW - timedelta(days=d) for d in range(1, 365)]))
    row = next(e for e in result.evidence if e.signal == "active_cadence")
    assert row.detail == "Committed in each of the last three 30-day periods"
    assert row.weight == 4


# --- What's missed (v1.1.0): what only time brings ---------------------------


def _ago(*days: int) -> list[datetime]:
    return [NOW - timedelta(days=d) for d in days]


def _missed(result: ScoreResult) -> dict[str, Opportunity]:
    return {o.signal: o for o in result.missed}


def test_an_earned_signal_is_never_missed(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))

    result = score(_profile_with(_ago(*range(1, 365))))

    assert result.points == MAX_POINTS
    assert result.missed == []


def test_a_missed_cadence_is_a_time_item(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    days = [d for d in range(1, 365) if not 30 <= d <= 60]

    result = score(_profile_with(_ago(*days)))

    assert result.missed == [
        Opportunity(
            signal="active_cadence",
            points=4,
            action="Commit in each 30-day period for the next three months",
            effort="time",
        )
    ]


def test_a_dry_spell_says_how_long_the_gap_is(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    days = [*range(1, 101), *range(175, 365)]  # one 75-day gap, 100 to 175 days back

    result = score(_profile_with(_ago(*days)))

    assert result.missed == [
        Opportunity(
            signal="low_dry_spell",
            points=3,
            action="Keep committing: a gap of 60+ days has to leave the one-year window",
            now="longest gap: 75 days",
            effort="time",
        )
    ]


def test_too_few_commit_days_say_how_many_more(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    days = range(1, 361, 20)  # 18 days, never 60 apart, one in every 30-day period

    result = score(_profile_with(_ago(*days)))

    assert result.missed == [
        Opportunity(
            signal="high_volume",
            points=3,
            action="Commit on 12 more days this year",
            now="18 of 30 days",
            effort="time",
        )
    ]


def test_a_year_without_commits_misses_all_three(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))

    moves = _missed(score(_profile_with(_ago(400))))

    assert list(moves) == ["active_cadence", "low_dry_spell", "high_volume"]
    assert moves["low_dry_spell"].now is None
    assert (moves["high_volume"].action, moves["high_volume"].now) == (
        "Commit on 30 more days this year",
        "0 of 30 days",
    )


def test_a_cut_history_states_its_day_count_as_a_floor(monkeypatch) -> None:
    """Older days went unread, as the volume evidence says with "at least"."""
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    profile = _profile_with(_ago(*range(1, 361, 20)), complete_since=NOW - timedelta(days=40))

    assert _missed(score(profile))["high_volume"].now == "at least 18 of 30 days"


def test_a_cut_history_states_only_the_gap_it_read(monkeypatch) -> None:
    """Before the cut, commits went unread: the 166 days back to the window's
    start may hold some, so only the read stretch's 75-day gap is stated."""
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    days = [*range(1, 101), *range(175, 200)]
    profile = _profile_with(_ago(*days), complete_since=NOW - timedelta(days=200))

    assert _missed(score(profile))["low_dry_spell"].now == "longest gap: 75 days"


def test_a_gap_the_read_history_is_too_short_to_measure_states_no_now(monkeypatch) -> None:
    monkeypatch.setattr(consistency_module, "datetime", frozen_at(NOW))
    profile = _profile_with(_ago(*range(1, 20)), complete_since=NOW - timedelta(days=20))

    assert _missed(score(profile))["low_dry_spell"].now is None
