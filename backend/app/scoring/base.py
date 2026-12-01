from app.models import Evidence, Opportunity, ScoreResult


def make_result(
    points: int,
    max_points: int,
    evidence: list[Evidence],
    missed: list[Opportunity] | None = None,
) -> ScoreResult:
    return ScoreResult(
        points=min(points, max_points),
        max_points=max_points,
        evidence=evidence,
        missed=missed or [],
    )
