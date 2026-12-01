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


def count_of(n: int, one: str, many: str) -> str:
    """A count with its noun agreeing: "1 more repository", "2 more repositories"."""
    return f"{n} {one if n == 1 else many}"
