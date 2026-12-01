from app.models import Evidence, Opportunity, Profile, ScoreResult
from app.scoring.base import count_of, make_result

MAX_POINTS = 15
# Merged external pull requests that earn the second five points.
_MANY_PRS = 10


def _missed(profile: Profile) -> list[Opportunity]:
    """The moves still open, step by step. Nothing is offered on data GitHub
    didn't return: its zeros are unknown, not zero."""
    moves: list[Opportunity] = []
    if profile.external_prs_known:
        merged = profile.external_prs_merged
        if merged < 1:
            moves.append(
                Opportunity(
                    signal="oss_contributions",
                    points=5,
                    action="Get a pull request merged into someone else's repository",
                    effort="project",
                )
            )
        elif merged < _MANY_PRS:
            more = count_of(_MANY_PRS - merged, "more pull request", "more pull requests")
            moves.append(
                Opportunity(
                    signal="oss_contributions",
                    points=5,
                    action=f"Get {more} merged into other people's repositories",
                    now=f"{merged} of {_MANY_PRS}",
                    effort="project",
                )
            )
        # The first organisation comes with the first merged pull request.
        if len(profile.external_orgs) == 1:
            moves.append(
                Opportunity(
                    signal="org_diversity",
                    points=2,
                    action="Contribute to a second organisation's repositories",
                    now="1 so far",
                    effort="project",
                )
            )
    if profile.external_reviews_known and profile.external_reviews < 1:
        moves.append(
            Opportunity(
                signal="code_review",
                points=3,
                action="Review a pull request in another project",
                effort="hour",
            )
        )
    return moves


def score(profile: Profile) -> ScoreResult:
    evidence: list[Evidence] = []
    points = 0

    # `external_prs_merged >= 1` -> 5 pts; `>= 10` -> 5 more pts (total 10)
    if profile.external_prs_merged >= 1:
        pr_points = 5
        if profile.external_prs_merged >= _MANY_PRS:
            pr_points += 5
        evidence.append(
            Evidence(
                signal="oss_contributions",
                detail=f"Merged {profile.external_prs_merged} pull requests into external repositories",
                weight=pr_points,
            )
        )
        points += pr_points

    # `external_reviews >= 1` -> 3 pts
    if profile.external_reviews >= 1:
        evidence.append(
            Evidence(
                signal="code_review",
                detail=f"Reviewed {profile.external_reviews} external pull requests",
                weight=3,
            )
        )
        points += 3

    # Cross-org diversity: >= 2 distinct orgs in external PRs -> 2 pts
    if len(profile.external_orgs) >= 2:
        evidence.append(
            Evidence(
                signal="org_diversity",
                detail=f"Collaborated across {len(profile.external_orgs)} distinct organizations",
                weight=2,
            )
        )
        points += 2

    if profile.review_avg_comments is not None and profile.review_avg_comments > 0:
        evidence.append(
            Evidence(
                signal="review_depth",
                detail=f"Reviews average {profile.review_avg_comments} chars of feedback per PR",
                weight=0,
            )
        )

    # Say why a move is missing when GitHub held the data back (spec §5.2).
    if not profile.external_prs_known:
        evidence.append(
            Evidence(
                signal="merged_prs_unavailable",
                detail="GitHub didn't return merged pull requests this time",
                weight=0,
            )
        )
    if not profile.external_reviews_known:
        evidence.append(
            Evidence(
                signal="reviews_unavailable",
                detail="GitHub didn't return pull request reviews this time",
                weight=0,
            )
        )

    return make_result(
        points=points, max_points=MAX_POINTS, evidence=evidence, missed=_missed(profile)
    )
