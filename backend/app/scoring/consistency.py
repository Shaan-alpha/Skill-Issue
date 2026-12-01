from datetime import UTC, datetime, timedelta
from itertools import pairwise

from app.models import Evidence, Opportunity, Profile, ScoreResult
from app.scoring.base import count_of, make_result

MAX_POINTS = 10
ONE_YEAR = timedelta(days=365)
# Cadence is judged over three back-to-back periods of this length, counted
# back from now: no calendar edge, so a daily committer never loses the points
# on the 1st of a month (v1.0.19; the rule was "each of the last 3 calendar
# months", which included the month that had just begun).
CADENCE_WINDOW = timedelta(days=30)
# A gap this long is a dry spell. A stretch shorter than this can't contain
# one, so it is never judged on its own.
DRY_SPELL_DAYS = 60
# Commit days in the last year that make for high volume.
_HIGH_VOLUME_DAYS = 30


def _aware(d: datetime) -> datetime:
    # Defensive: ingestion stores tz-aware UTC datetimes, but tests may
    # construct profiles with naive datetimes — coerce so date math stays safe.
    return d if d.tzinfo else d.replace(tzinfo=UTC)


def _longest_gap(start: datetime, dates: list[datetime], end: datetime) -> int:
    boundaries = [start, *(d for d in dates if d >= start), end]
    return max(max((later - earlier).days, 0) for earlier, later in pairwise(boundaries))


def _days(n: int) -> str:
    return f"{n} {'day' if n == 1 else 'days'}"


def _dry_spell_evidence(
    profile: Profile, dates: list[datetime], year_ago: datetime, now: datetime
) -> str | None:
    """The detail for "no dry spell in the last year", or None if not earned.

    The silence before the first commit counts, measured from the start of the
    window or from account creation, whichever is later: a dry spell cannot
    predate the account.

    Where a repo's commit page came back full, its older commits went unseen.
    They could only shorten the gaps seen, so if the commits read show no dry
    spell, the year has none. Otherwise only the stretch where the history is
    complete can be judged, and the detail says where it starts.
    """
    window_start = max(year_ago, _aware(profile.account_created_at))
    gap = _longest_gap(window_start, dates, now)
    complete_since = profile.commit_history_complete_since
    cut = complete_since is not None and _aware(complete_since) > window_start
    if gap < DRY_SPELL_DAYS:
        bound = "at most " if cut else ""
        return f"Longest gap between commits was {bound}{_days(gap)} (< {DRY_SPELL_DAYS})"
    if not cut:
        return None
    start = _aware(complete_since)
    if (now - start).days < DRY_SPELL_DAYS:
        return None
    gap = _longest_gap(start, dates, now)
    if gap >= DRY_SPELL_DAYS:
        return None
    return (
        f"Longest gap between commits since {start.day} {start:%b %Y} was {_days(gap)} "
        f"(< {DRY_SPELL_DAYS}); earlier commits were only partly read"
    )


def _cadence_met(
    dates: list[datetime],
    now: datetime,
    complete_since: datetime | None,
    account_created_at: datetime,
) -> bool:
    """A commit day in each of the three CADENCE_WINDOW periods before now.

    Periods are half-open, (start, end]. Where a commit page came back full,
    commits before `complete_since` went unread, so a period with no commit
    read that reaches back past that date is unknown and counts as met, as
    the dry-spell rule treats unread history. Never for a period the account
    didn't exist for the whole of: that one needs a commit that was read.
    """
    created = _aware(account_created_at)
    cut = _aware(complete_since) if complete_since is not None else None
    for i in range(3):
        end = now - i * CADENCE_WINDOW
        start = end - CADENCE_WINDOW
        if any(start < d <= end for d in dates):
            continue
        if cut is not None and cut > start and created <= start:
            continue
        return False
    return True


def _known_gap(
    profile: Profile, dates: list[datetime], year_ago: datetime, now: datetime
) -> int | None:
    """The longest gap the dry-spell rule judged, or None where the commits
    read can't say it: before `commit_history_complete_since` some went unread,
    so only the stretch after it is stated, and only once it is long enough to
    hold a dry spell, as `_dry_spell_evidence` judges."""
    window_start = max(year_ago, _aware(profile.account_created_at))
    complete_since = profile.commit_history_complete_since
    if complete_since is None or _aware(complete_since) <= window_start:
        return _longest_gap(window_start, dates, now)
    start = _aware(complete_since)
    if (now - start).days < DRY_SPELL_DAYS:
        return None
    return _longest_gap(start, dates, now)


def _missed(
    profile: Profile, dates: list[datetime], year_ago: datetime, now: datetime
) -> list[Opportunity]:
    """Each signal as what time brings, with where the profile stands; the
    caller drops the earned ones. None of them can be hurried into a route."""
    gap = _known_gap(profile, dates, year_ago, now) if dates else None
    complete_since = profile.commit_history_complete_since
    floor = "at least " if complete_since is not None and _aware(complete_since) > year_ago else ""
    more = count_of(_HIGH_VOLUME_DAYS - len(dates), "more day", "more days")
    return [
        Opportunity(
            signal="active_cadence",
            points=4,
            action=f"Commit in each {CADENCE_WINDOW.days}-day period for the next three months",
            effort="time",
        ),
        Opportunity(
            signal="low_dry_spell",
            points=3,
            action=f"Keep committing: a gap of {DRY_SPELL_DAYS}+ days has to leave the "
            "one-year window",
            now=f"longest gap: {_days(gap)}" if gap is not None else None,
            effort="time",
        ),
        Opportunity(
            signal="high_volume",
            points=3,
            action=f"Commit on {more} this year",
            now=f"{floor}{len(dates)} of {_HIGH_VOLUME_DAYS} days",
            effort="time",
        ),
    ]


def _fallback_note(profile: Profile) -> str:
    """Where the commit days came from when GitHub's contribution data didn't
    answer: the commit sample of the most recently pushed own repositories."""
    reason = "GitHub didn't return activity across all repositories"
    sampled = profile.commit_sample_repo_count
    own = sum(1 for repo in profile.repos if not repo.is_fork)
    if sampled == 0:
        return f"No own repositories to count commits from: {reason}"
    if profile.repo_list_capped:
        # The repo list holds only the most recently updated repos.
        which = f"the {sampled} most recently pushed of the most recently updated own repositories"
    elif sampled < own:
        which = f"the {sampled} most recently pushed own repositories"
    elif sampled == 1:
        which = "the one own repository"
    else:
        which = f"all {sampled} own repositories"
    return f"Counted from {which} only: {reason}"


def score(profile: Profile) -> ScoreResult:
    evidence: list[Evidence] = []
    if profile.commit_activity_scope == "own_recent_repos":
        evidence.append(
            Evidence(signal="commit_activity_scope", detail=_fallback_note(profile), weight=0)
        )
    points = 0

    now = datetime.now(UTC)
    # Ingestion collects two years of commit days because Learning Trajectory
    # compares the last year with the one before it. Every rule here is about
    # the last year only.
    year_ago = now - ONE_YEAR
    dates = sorted(d for d in map(_aware, profile.commit_dates) if d > year_ago)
    if not dates:
        return make_result(
            points=0,
            max_points=MAX_POINTS,
            evidence=evidence,
            missed=_missed(profile, dates, year_ago, now),
        )

    # 1. A commit in each of the last three 30-day periods -> 4 pts
    if _cadence_met(dates, now, profile.commit_history_complete_since, profile.account_created_at):
        evidence.append(
            Evidence(
                signal="active_cadence",
                detail="Committed in each of the last three 30-day periods",
                weight=4,
            )
        )
        points += 4

    # 2. No dry spell (a 60-day gap) over the last year -> 3 pts
    dry_spell = _dry_spell_evidence(profile, dates, year_ago, now)
    if dry_spell is not None:
        evidence.append(Evidence(signal="low_dry_spell", detail=dry_spell, weight=3))
        points += 3

    # 3. >= 30 commit days over the last 12 months -> 3 pts
    if len(dates) >= _HIGH_VOLUME_DAYS:
        where = (
            " across public repositories"
            if profile.commit_activity_scope == "all_public_repos"
            else ""
        )
        # Days before a cut-off page's oldest went unread: the count is a floor.
        complete_since = profile.commit_history_complete_since
        floor = (
            "at least " if complete_since is not None and _aware(complete_since) > year_ago else ""
        )
        evidence.append(
            Evidence(
                signal="high_volume",
                detail=f"Committed on {floor}{len(dates)} days in the last year{where}",
                weight=3,
            )
        )
        points += 3

    if profile.cross_repo_contribution_count and profile.cross_repo_contribution_count >= 5:
        evidence.append(
            Evidence(
                signal="cross_repo_breadth",
                detail=(
                    f"Contributed substantially to {profile.cross_repo_contribution_count} "
                    "different repos in the last year"
                ),
                weight=0,
            )
        )

    earned = {e.signal for e in evidence}
    missed = [m for m in _missed(profile, dates, year_ago, now) if m.signal not in earned]
    return make_result(points=points, max_points=MAX_POINTS, evidence=evidence, missed=missed)
