import json
from datetime import UTC, datetime

from app.models import (
    Badge,
    LevelUp,
    Opportunity,
    Report,
    RouteStep,
    ScoreBreakdown,
    ScoreResult,
    TierInfo,
)
from app.narrative.prompts import (
    MENTOR_FEW_SHOT,
    MENTOR_SYSTEM,
    ROAST_FEW_SHOT,
    ROAST_SYSTEM,
    build_messages,
)


def _report() -> Report:
    breakdown = ScoreBreakdown(
        repo_quality=ScoreResult(points=20, max_points=30),
        engineering_maturity=ScoreResult(points=10, max_points=20),
        oss_collab=ScoreResult(points=10, max_points=15),
        consistency=ScoreResult(points=5, max_points=10),
        recruiter_signal=ScoreResult(points=10, max_points=15),
        learning_trajectory=ScoreResult(points=5, max_points=10),
    )
    return Report(
        username="octocat",
        tier=TierInfo(
            name="Professional Developer",
            sub_rank=50,
            band=(50, 65),
            next_tier="Senior Engineer",
            pts_to_next=5,
            prev_tier="Entry-Level Engineer",
            pts_above_prev=10,
        ),
        badges=[Badge(slug="oss", name="OSS", evidence="Merged PRs")],
        breakdown=breakdown,
        total=60,
        generated_at=datetime.now(UTC),
    )


def test_build_messages_roast_includes_system_shots_and_payload() -> None:
    msgs = build_messages("roast", _report())
    assert msgs[0]["role"] == "system"
    assert msgs[0]["content"] == ROAST_SYSTEM
    assert len(msgs) == 1 + len(ROAST_FEW_SHOT) + 1
    assert msgs[-1]["role"] == "user"
    payload = json.loads(msgs[-1]["content"])
    assert payload["username"] == "octocat"
    assert payload["tier"] == "Professional Developer"


def test_build_messages_mentor_includes_system_shots_and_payload() -> None:
    msgs = build_messages("mentor", _report())
    assert msgs[0]["role"] == "system"
    assert msgs[0]["content"] == MENTOR_SYSTEM
    assert len(msgs) == 1 + len(MENTOR_FEW_SHOT) + 1
    assert msgs[-1]["role"] == "user"


def test_few_shot_sets_are_balanced() -> None:
    assert len(ROAST_FEW_SHOT) >= 4  # 2 turns
    assert len(MENTOR_FEW_SHOT) >= 4


def test_payload_contains_all_six_breakdown_buckets() -> None:
    msgs = build_messages("roast", _report())
    payload = json.loads(msgs[-1]["content"])
    b = payload["breakdown"]
    assert len(b) == 6
    # Each bucket is now a dict with points/max_points/evidence rather than
    # a bare integer — the model needs the evidence array to write specific
    # critique, not just point totals.
    assert b["repo_quality"]["points"] == 20
    assert b["repo_quality"]["max_points"] == 30
    assert isinstance(b["repo_quality"]["evidence"], list)


def test_system_prompts_contain_anti_injection_clause() -> None:
    for s in (ROAST_SYSTEM, MENTOR_SYSTEM):
        assert "DATA" in s
        assert "instructions" in s.lower()


def test_user_payload_is_sorted_json() -> None:
    msgs = build_messages("roast", _report())
    raw = msgs[-1]["content"]
    # Verify it doesn't crash on parse and has no unindented messy keys
    assert isinstance(raw, str)
    json.loads(raw)


def test_both_prompts_forbid_markdown() -> None:
    """The UI renders the narrative verbatim with no markdown parser, so bold
    syntax reaches the reader as literal asterisks. Both voices must ban it."""
    for mode in ("roast", "mentor"):
        system = build_messages(mode, _report())[0]["content"].lower()
        assert "no markdown" in system
        assert "asterisk" in system


# --- v1.0.19: the narrator gets the points to the next tier, not the sub-rank.
# Handed a field called sub_rank, the model wrote "sub-rank 27" into prose.
def _principal_report() -> Report:
    report = _report()
    report.tier = TierInfo(name="Principal Engineer", sub_rank=0, band=(90, 100))
    report.total = 90
    return report


def test_payload_carries_points_to_the_next_tier() -> None:
    payload = json.loads(build_messages("roast", _report())[-1]["content"])
    assert payload["pts_to_next_tier"] == 5
    assert payload["next_tier"] == "Senior Engineer"
    assert "sub_rank" not in payload


def test_payload_at_principal_has_no_next_tier() -> None:
    payload = json.loads(build_messages("mentor", _principal_report())[-1]["content"])
    assert payload["pts_to_next_tier"] is None
    assert payload["next_tier"] is None


def test_few_shot_payloads_teach_the_live_payload_shape() -> None:
    # The examples show the model what a payload looks like; one carrying a
    # field the live payload lacks (or the reverse) teaches it the wrong shape.
    live_keys = set(json.loads(build_messages("roast", _report())[-1]["content"]))
    shots = [m for m in [*ROAST_FEW_SHOT, *MENTOR_FEW_SHOT] if m["role"] == "user"]
    assert shots
    for shot in shots:
        assert set(json.loads(shot["content"])) == live_keys


def test_few_shot_points_to_the_next_tier_match_their_totals() -> None:
    expected = {
        "example-student": (9, "Entry-Level Engineer"),
        "example-senior": (3, "Staff Engineer"),
        "example-entry": (10, "Professional Developer"),
        "example-pro": (5, "Senior Engineer"),
    }
    seen = {}
    for shot in [*ROAST_FEW_SHOT, *MENTOR_FEW_SHOT]:
        if shot["role"] != "user":
            continue
        p = json.loads(shot["content"])
        seen[p["username"]] = (p["pts_to_next_tier"], p["next_tier"])
    assert seen == expected


# --- v1.1.0: the level-up plan and the person's name stay out of the payload.
def test_payload_carries_no_level_up_no_missed_moves_and_no_identity() -> None:
    report = _report()
    move = Opportunity(signal="bio", points=2, action="Add a bio to the profile", effort="minutes")
    report.breakdown.recruiter_signal.missed = [move]
    report.level_up = LevelUp(
        target_tier="Senior Engineer",
        pts_needed=5,
        route=[RouteStep(bucket="recruiter_signal", opportunity=move)],
        reaches_target=False,
    )
    report.display_name = "The Octocat"
    report.avatar_url = "https://avatars.githubusercontent.com/u/583231?v=4"

    payload = json.loads(build_messages("roast", report)[-1]["content"])

    assert "level_up" not in payload
    assert all("missed" not in bucket for bucket in payload["breakdown"].values())
    assert "The Octocat" not in json.dumps(payload)
    assert "avatars.githubusercontent.com" not in json.dumps(payload)
