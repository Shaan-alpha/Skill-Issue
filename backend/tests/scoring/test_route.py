"""The quickest route to the next tier (spec §5.3), on hand-built breakdowns."""

from app.models import (
    Effort,
    LevelUp,
    Opportunity,
    RouteStep,
    ScoreBreakdown,
    ScoreResult,
    TierInfo,
    TierName,
)
from app.scoring.route import level_up_for, quickest_route
from app.scoring.tiers import assign_tier

_MAX = {
    "repo_quality": 30,
    "engineering_maturity": 20,
    "oss_collab": 15,
    "consistency": 10,
    "recruiter_signal": 15,
    "learning_trajectory": 10,
}


def _o(signal: str, points: int, effort: Effort, unlocks_at: TierName | None = None) -> Opportunity:
    return Opportunity(
        signal=signal, points=points, action=f"do {signal}", effort=effort, unlocks_at=unlocks_at
    )


def _breakdown(**missed: list[Opportunity]) -> ScoreBreakdown:
    return ScoreBreakdown(
        **{
            name: ScoreResult(points=0, max_points=most, missed=missed.get(name, []))
            for name, most in _MAX.items()
        }
    )


def _signals(route: list[RouteStep]) -> list[str]:
    return [step.opportunity.signal for step in route]


def _shaan() -> ScoreBreakdown:
    return _breakdown(
        oss_collab=[_o("code_review", 3, "hour"), _o("oss_contributions", 5, "project")],
        recruiter_signal=[_o("popular_repo", 3, "project")],
        consistency=[_o("low_dry_spell", 3, "time")],
        learning_trajectory=[_o("yoy_activity", 4, "time")],
    )


def test_shaans_route_is_a_review_and_more_merged_pull_requests() -> None:
    route, reaches = quickest_route(_shaan(), 8)

    assert route == [
        RouteStep(bucket="oss_collab", opportunity=_o("code_review", 3, "hour")),
        RouteStep(bucket="oss_collab", opportunity=_o("oss_contributions", 5, "project")),
    ]
    assert reaches is True


def test_octocats_route_is_pins_and_ci_at_cost_four() -> None:
    """A profile README with CI also costs 4 for 11 points; pins win on the
    preference order."""
    breakdown = _breakdown(
        recruiter_signal=[
            _o("curated_pins", 3, "minutes"),
            _o("profile_readme", 3, "minutes"),
            _o("bio", 2, "minutes"),
            _o("popular_repo", 3, "project"),
        ],
        repo_quality=[
            _o("testing_or_ci", 8, "hour"),
            _o("deployment_hint", 6, "hour"),
            _o("recent_activity", 6, "hour"),
            _o("license_majority", 4, "hour", unlocks_at="Professional Developer"),
        ],
        engineering_maturity=[
            _o("ci_culture", 4, "hour"),
            _o("typed_language", 4, "project"),
            _o("production_ready", 4, "project"),
        ],
        oss_collab=[_o("code_review", 3, "hour"), _o("oss_contributions", 5, "project")],
    )

    route, reaches = quickest_route(breakdown, 11)

    assert _signals(route) == ["curated_pins", "testing_or_ci"]
    assert [step.bucket for step in route] == ["recruiter_signal", "repo_quality"]
    assert reaches is True


def test_an_unreachable_tier_routes_every_move_there_is() -> None:
    breakdown = _breakdown(
        oss_collab=[_o("code_review", 3, "hour")],
        consistency=[_o("active_cadence", 4, "time"), _o("high_volume", 3, "time")],
        learning_trajectory=[_o("account_longevity", 3, "time")],
    )

    route, reaches = quickest_route(breakdown, 8)

    assert _signals(route) == ["code_review"]
    assert reaches is False


def test_time_items_and_gated_moves_never_enter_a_route() -> None:
    """Either would reach 4 in one cheaper move; neither is something to do now."""
    breakdown = _breakdown(
        repo_quality=[_o("license_majority", 4, "hour", unlocks_at="Professional Developer")],
        learning_trajectory=[_o("yoy_activity", 4, "time")],
        recruiter_signal=[_o("bio", 2, "minutes")],
        oss_collab=[_o("code_review", 3, "hour")],
    )

    route, reaches = quickest_route(breakdown, 4)

    assert _signals(route) == ["bio", "code_review"]
    assert reaches is True


def test_the_route_reads_minutes_then_hours_then_projects_in_preference_order() -> None:
    breakdown = _breakdown(
        recruiter_signal=[
            _o("popular_repo", 3, "project"),
            _o("bio", 2, "minutes"),
            _o("curated_pins", 3, "minutes"),
        ],
        repo_quality=[
            _o("testing_or_ci", 8, "hour"),
            _o("recent_activity", 6, "hour"),
            _o("license_majority", 4, "hour"),
        ],
    )

    route, reaches = quickest_route(breakdown, 26)

    # The licence move isn't in the preference order, yet reads among the hours.
    assert _signals(route) == [
        "curated_pins",
        "bio",
        "recent_activity",
        "testing_or_ci",
        "license_majority",
        "popular_repo",
    ]
    assert reaches is True


def test_at_equal_cost_fewer_moves_win() -> None:
    breakdown = _breakdown(
        repo_quality=[_o("deployment_hint", 6, "hour")],
        recruiter_signal=[
            _o("bio", 2, "minutes"),
            _o("professional_presence", 2, "minutes"),
            _o("pro_verification", 2, "minutes"),
        ],
    )

    route, _ = quickest_route(breakdown, 6)

    assert _signals(route) == ["deployment_hint"]


def test_at_equal_cost_and_moves_more_points_beat_preference() -> None:
    breakdown = _breakdown(
        repo_quality=[_o("recent_activity", 6, "hour"), _o("testing_or_ci", 8, "hour")]
    )

    route, _ = quickest_route(breakdown, 6)

    assert _signals(route) == ["testing_or_ci"]


def test_a_move_the_preference_order_does_not_name_comes_last_in_a_tie() -> None:
    """Licences enter routes once checked; the spec's order doesn't list them."""
    breakdown = _breakdown(
        repo_quality=[_o("license_majority", 4, "hour")],
        engineering_maturity=[_o("ci_culture", 4, "hour")],
    )

    route, _ = quickest_route(breakdown, 4)

    assert _signals(route) == ["ci_culture"]


def test_the_level_up_names_the_next_tier_and_the_points_to_it() -> None:
    tier = assign_tier(82)

    assert level_up_for(_shaan(), tier) == LevelUp(
        target_tier="Principal Engineer",
        pts_needed=8,
        route=quickest_route(_shaan(), 8)[0],
        reaches_target=True,
    )


def test_the_top_tier_has_no_level_up() -> None:
    principal = TierInfo(name="Principal Engineer", sub_rank=0, band=(90, 100))

    assert level_up_for(_shaan(), principal) is None


def test_the_pruned_search_makes_the_exhaustive_searchs_choice() -> None:
    """The branch and bound may skip sets, never change the answer: on random
    breakdowns it picks what trying every subset under the §5.3 key picks."""
    import random
    from itertools import combinations

    from app.scoring.route import PREFERENCE, _candidates

    cost = {"minutes": 1, "hour": 3, "project": 10}
    rng = random.Random(20261201)
    for _ in range(150):
        signals = rng.sample(PREFERENCE, rng.randint(1, 9))
        efforts: list[Effort] = ["minutes", "hour", "project", "time"]
        missed = [_o(s, rng.randint(2, 8), rng.choice(efforts)) for s in signals]
        breakdown = _breakdown(recruiter_signal=missed)
        need = rng.randint(1, 25)
        steps = _candidates(breakdown)

        def key(subset: tuple[RouteStep, ...]) -> tuple[int, int, int, tuple[int, ...]]:
            moves = [s.opportunity for s in subset]
            return (
                sum(cost[m.effort] for m in moves),
                len(moves),
                -sum(m.points for m in moves),
                tuple(sorted(PREFERENCE.index(m.signal) for m in moves)),
            )

        reaching = [
            subset
            for size in range(len(steps) + 1)
            for subset in combinations(steps, size)
            if sum(s.opportunity.points for s in subset) >= need
        ]
        route, reaches = quickest_route(breakdown, need)
        if reaching:
            assert reaches is True
            assert key(tuple(route)) == min(key(s) for s in reaching)
        else:
            assert (route, reaches) == (steps, False)
