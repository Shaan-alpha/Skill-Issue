from datetime import UTC, date, datetime, timedelta

from app.models import Evidence, Opportunity, Profile, Repo, ScoreResult
from app.scoring.base import count_of, make_result

MAX_POINTS = 10
# New non-fork repositories in the last year that count as growth.
_GROWTH_REPOS = 3


def _turns_three(created: datetime) -> date:
    """The account's third anniversary. One made on 29 February turns three on
    1 March, the day its age passes three years."""
    day = created.date()
    try:
        return day.replace(year=day.year + 3)
    except ValueError:
        return date(day.year + 3, 3, 1)


def _missed(profile: Profile, new_repos: list[Repo]) -> list[Opportunity]:
    """Each signal as a move, with where the profile stands; the caller drops
    the earned ones. Age and a second year of commits come only with time."""
    more = count_of(_GROWTH_REPOS - len(new_repos), "more project", "more projects")
    return [
        Opportunity(
            signal="account_longevity",
            points=3,
            action="Comes with time: the account turns three on "
            f"{_turns_three(profile.account_created_at).isoformat()}",
            effort="time",
        ),
        Opportunity(
            signal="repo_growth",
            points=3,
            action=f"Start {more} this year",
            now=f"{len(new_repos)} of {_GROWTH_REPOS} this year",
            effort="project",
        ),
        Opportunity(
            signal="yoy_activity",
            points=4,
            action="Comes with time: commits in two consecutive years",
            effort="time",
        ),
    ]


def score(profile: Profile) -> ScoreResult:
    evidence: list[Evidence] = []
    points = 0
    now = datetime.now(UTC)

    # 1. Account age > 3 years -> 3 pts
    age_days = (now - profile.account_created_at).days
    if age_days > 365 * 3:
        years = round(age_days / 365, 1)
        evidence.append(
            Evidence(
                signal="account_longevity",
                detail=f"Account age is {years} years (> 3)",
                weight=3,
            )
        )
        points += 3

    # 2. Significant growth in repository count in the last year (+3 repos) -> 3 pts
    one_year_ago = now - timedelta(days=365)
    new_repos = [r for r in profile.repos if not r.is_fork and r.created_at > one_year_ago]
    if len(new_repos) >= _GROWTH_REPOS:
        evidence.append(
            Evidence(
                signal="repo_growth",
                detail=f"Created {len(new_repos)} new repositories in the last 12 months",
                weight=3,
            )
        )
        points += 3

    # 3. Consistent year-over-year commit activity (at least some commits in each of last 2 years) -> 4 pts
    two_years_ago = now - timedelta(days=730)

    y1_commits = 0
    y2_commits = 0
    for raw_d in profile.commit_dates:
        d = raw_d if raw_d.tzinfo else raw_d.replace(tzinfo=UTC)
        if d > one_year_ago:
            y1_commits += 1
        elif d > two_years_ago:
            y2_commits += 1

    if y1_commits > 0 and y2_commits > 0:
        evidence.append(
            Evidence(
                signal="yoy_activity",
                detail="Maintained commit activity across the last 2 consecutive years",
                weight=4,
            )
        )
        points += 4

    earned = {e.signal for e in evidence}
    missed = [m for m in _missed(profile, new_repos) if m.signal not in earned]
    return make_result(points=points, max_points=MAX_POINTS, evidence=evidence, missed=missed)
