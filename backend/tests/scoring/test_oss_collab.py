import pathlib

from app.models import Evidence, Opportunity, Profile, ScoreResult
from app.scoring.oss_collab import MAX_POINTS, score


def _load(name: str) -> Profile:
    return Profile.model_validate_json(
        (pathlib.Path(__file__).parent.parent / "fixtures" / name).read_text()
    )


def test_student_profile_scores_zero() -> None:
    profile = _load("profile_student.json")
    result = score(profile)
    assert result.points == 0
    assert result.max_points == MAX_POINTS


def test_oss_profile_scores_high() -> None:
    profile = _load("profile_oss.json")
    # ensure it has the necessary fields
    profile.external_prs_merged = 12
    profile.external_reviews = 5
    profile.external_orgs = {"facebook", "google", "microsoft"}

    result = score(profile)
    assert result.points == 15
    assert len(result.evidence) == 3


def test_senior_profile_scores_mid() -> None:
    profile = _load("profile_senior.json")
    profile.external_prs_merged = 2
    profile.external_reviews = 1
    profile.external_orgs = {"some-org"}

    result = score(profile)
    assert result.points == 8  # 5 (PRs) + 3 (Reviews) + 0 (Org diversity)
    assert len(result.evidence) == 2


def test_oss_collab_appends_review_depth_evidence_when_available() -> None:
    profile = _load("profile_oss.json")
    profile.review_avg_comments = 320
    result = score(profile)
    assert any(e.signal == "review_depth" for e in result.evidence)


# --- What's missed (v1.1.0): every unearned signal as a move -----------------


def _oss(**fields: object) -> Profile:
    profile = _load("profile_student.json")
    for name, value in fields.items():
        setattr(profile, name, value)
    return profile


def _moves(result: ScoreResult, signal: str) -> list[Opportunity]:
    return [o for o in result.missed if o.signal == signal]


def test_an_earned_bucket_has_nothing_missed() -> None:
    profile = _oss(external_prs_merged=12, external_reviews=5, external_orgs={"a", "b"})

    result = score(profile)

    assert result.points == MAX_POINTS
    assert result.missed == []


def test_without_a_merged_pull_request_the_first_one_is_the_move() -> None:
    result = score(_oss(external_prs_merged=0))

    assert _moves(result, "oss_contributions") == [
        Opportunity(
            signal="oss_contributions",
            points=5,
            action="Get a pull request merged into someone else's repository",
            effort="project",
        )
    ]


def test_after_the_first_merged_pull_request_the_move_counts_toward_ten() -> None:
    result = score(_oss(external_prs_merged=8, external_orgs={"a", "b"}))

    assert _moves(result, "oss_contributions") == [
        Opportunity(
            signal="oss_contributions",
            points=5,
            action="Get 2 more pull requests merged into other people's repositories",
            now="8 of 10",
            effort="project",
        )
    ]


def test_one_pull_request_short_of_ten_reads_in_the_singular() -> None:
    (move,) = _moves(score(_oss(external_prs_merged=9)), "oss_contributions")

    assert move.action == "Get 1 more pull request merged into other people's repositories"
    assert move.now == "9 of 10"


def test_ten_merged_pull_requests_leave_no_pull_request_move() -> None:
    assert _moves(score(_oss(external_prs_merged=12)), "oss_contributions") == []


def test_a_missing_review_is_an_hours_move() -> None:
    assert _moves(score(_oss(external_reviews=0)), "code_review") == [
        Opportunity(
            signal="code_review",
            points=3,
            action="Review a pull request in another project",
            effort="hour",
        )
    ]


def test_a_second_organisation_follows_the_first() -> None:
    result = score(_oss(external_prs_merged=2, external_orgs={"acme"}))

    assert _moves(result, "org_diversity") == [
        Opportunity(
            signal="org_diversity",
            points=2,
            action="Contribute to a second organisation's repositories",
            now="1 so far",
            effort="project",
        )
    ]


def test_no_second_organisation_move_before_a_first_one() -> None:
    """The first organisation comes with the first merged pull request, which
    is already the move; "a second" would read wrong with none yet."""
    result = score(_oss(external_prs_merged=0, external_orgs=set()))

    assert _moves(result, "org_diversity") == []


def test_when_github_did_not_return_merged_prs_no_pull_request_move_is_offered() -> None:
    """GitHub refuses that query for some very active accounts; the zeros it
    leaves are unknown, so the plan never suggests what may already be done."""
    result = score(_oss(external_prs_known=False))

    assert _moves(result, "oss_contributions") == []
    assert _moves(result, "org_diversity") == []
    assert (
        Evidence(
            signal="merged_prs_unavailable",
            detail="GitHub didn't return merged pull requests this time",
            weight=0,
        )
        in result.evidence
    )
    assert result.points == 0


def test_when_github_did_not_return_reviews_no_review_move_is_offered() -> None:
    result = score(_oss(external_reviews_known=False))

    assert _moves(result, "code_review") == []
    assert (
        Evidence(
            signal="reviews_unavailable",
            detail="GitHub didn't return pull request reviews this time",
            weight=0,
        )
        in result.evidence
    )
