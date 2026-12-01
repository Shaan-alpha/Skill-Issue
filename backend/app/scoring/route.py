"""The quickest route to the next tier (spec §5.3).

Every bucket reports what it missed; this picks the cheapest set of those
moves that reaches the next tier. Moves that only time brings, and moves that
unlock at a higher tier, are never part of a route.
"""

from app.models import Effort, LevelUp, RouteStep, ScoreBreakdown, TierInfo

# The spec's §5.3 tie-break order, verbatim: profile settings, then practices
# in a repository, then projects.
PREFERENCE = (
    "curated_pins",
    "profile_readme",
    "bio",
    "professional_presence",
    "pro_verification",
    "recent_activity",
    "testing_or_ci",
    "ci_culture",
    "readme_majority",
    "deployment_hint",
    "code_review",
    "oss_contributions",
    "org_diversity",
    "production_ready",
    "typed_language",
    "language_diversity",
    "multi_folder_structure",
    "repo_growth",
    "popular_repo",
)

# What a move costs the person, by effort. "time" never enters a route.
_COST: dict[Effort, int] = {"minutes": 1, "hour": 3, "project": 10}

_BUCKETS = (
    "repo_quality",
    "engineering_maturity",
    "oss_collab",
    "consistency",
    "recruiter_signal",
    "learning_trajectory",
)


def _rank(signal: str) -> int:
    # A move the order doesn't name (licences, once checked) goes after the rest.
    return PREFERENCE.index(signal) if signal in PREFERENCE else len(PREFERENCE)


def _candidates(breakdown: ScoreBreakdown) -> list[RouteStep]:
    """Every move that can be made now, in display order: minutes, then hours,
    then projects, each by preference."""
    steps = [
        RouteStep(bucket=name, opportunity=move)
        for name in _BUCKETS
        for move in getattr(breakdown, name).missed
        if move.effort != "time" and move.unlocks_at is None
    ]
    return sorted(steps, key=lambda s: (_COST[s.opportunity.effort], _rank(s.opportunity.signal)))


def quickest_route(breakdown: ScoreBreakdown, pts_needed: int) -> tuple[list[RouteStep], bool]:
    """The cheapest moves worth at least `pts_needed`, and whether they reach it.

    Cheapest by effort cost; ties go to fewer moves, then more points, then the
    earliest-preferred move. The search is exact: a branch and bound over the
    candidates (a report has about twenty at most) that never extends a set
    already reaching the target, since every move adds cost. When every move
    together falls short, the route is all of them.
    """
    candidates = _candidates(breakdown)
    points = [s.opportunity.points for s in candidates]
    if sum(points) < pts_needed:
        return candidates, False

    costs = [_COST[s.opportunity.effort] for s in candidates]
    ranks = [_rank(s.opportunity.signal) for s in candidates]
    # Points still on offer from index i on, to drop sets that can't reach.
    left = [sum(points[i:]) for i in range(len(candidates) + 1)]
    best: tuple[tuple[int, int, int, tuple[int, ...]], list[int]] | None = None

    def search(i: int, chosen: list[int], cost: int, pts: int) -> None:
        nonlocal best
        if pts >= pts_needed:
            key = (cost, len(chosen), -pts, tuple(sorted(ranks[j] for j in chosen)))
            if best is None or key < best[0]:
                best = (key, list(chosen))
            return
        if pts + left[i] < pts_needed or (best is not None and cost >= best[0][0]):
            return
        chosen.append(i)
        search(i + 1, chosen, cost + costs[i], pts + points[i])
        chosen.pop()
        search(i + 1, chosen, cost, pts)

    search(0, [], 0, 0)
    assert best is not None  # the full set reaches, so some set does
    return [candidates[i] for i in best[1]], True


def level_up_for(breakdown: ScoreBreakdown, tier: TierInfo) -> LevelUp | None:
    """The route to the next tier; None at the top tier."""
    if tier.next_tier is None or tier.pts_to_next is None:
        return None
    route, reaches = quickest_route(breakdown, tier.pts_to_next)
    return LevelUp(
        target_tier=tier.next_tier,
        pts_needed=tier.pts_to_next,
        route=route,
        reaches_target=reaches,
    )
