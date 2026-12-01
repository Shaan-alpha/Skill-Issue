"""v1.1.0: reports carry missed signals, the level-up route and identity.

Stored runs (analysis_runs.report_json) keep the shape they were written in,
and share pages render the latest one, so a v1.0.19-shaped report must still
validate with the new fields at their defaults.
"""

import pytest
from pydantic import ValidationError

from app.models import Opportunity, Report
from app.scoring.base import make_result


def _bucket(points: int, max_points: int) -> dict:
    return {"points": points, "max_points": max_points, "evidence": []}


V1_0_19_REPORT = {
    "username": "octocat",
    "tier": {
        "name": "Student Builder",
        "sub_rank": 27,
        "band": [20, 35],
        "next_tier": "Entry-Level Engineer",
        "pts_to_next": 11,
        "prev_tier": "Hobbyist",
        "pts_above_prev": 4,
    },
    "badges": [],
    "breakdown": {
        "repo_quality": _bucket(6, 30),
        "engineering_maturity": _bucket(8, 20),
        "oss_collab": _bucket(0, 15),
        "consistency": _bucket(0, 10),
        "recruiter_signal": _bucket(7, 15),
        "learning_trajectory": _bucket(3, 10),
    },
    "total": 24,
    "generated_at": "2026-12-01T10:00:00Z",
}


def test_a_stored_v1_0_19_report_still_validates() -> None:
    report = Report.model_validate(V1_0_19_REPORT)
    assert report.level_up is None
    assert report.display_name is None
    assert report.avatar_url is None
    for bucket in (
        report.breakdown.repo_quality,
        report.breakdown.engineering_maturity,
        report.breakdown.oss_collab,
        report.breakdown.consistency,
        report.breakdown.recruiter_signal,
        report.breakdown.learning_trajectory,
    ):
        assert bucket.missed == []


def test_an_opportunity_needs_positive_points() -> None:
    with pytest.raises(ValidationError):
        Opportunity(signal="bio", points=0, action="Add a bio to the profile", effort="minutes")


def test_make_result_carries_missed() -> None:
    opp = Opportunity(signal="bio", points=2, action="Add a bio to the profile", effort="minutes")
    assert make_result(3, 15, [], missed=[opp]).missed == [opp]
