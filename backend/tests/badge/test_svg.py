"""v1.2.0: the README badge, drawn without any network call."""

import xml.etree.ElementTree as ET

import pytest

from app.badge.svg import TIER_ACCENT, data_badge, neutral_badge, text_width

SVG = "{http://www.w3.org/2000/svg}"
TIERS = [
    "Hobbyist",
    "Student Builder",
    "Entry-Level Engineer",
    "Professional Developer",
    "Senior Engineer",
    "Staff Engineer",
    "Principal Engineer",
]


def _parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)


def _halves(root: ET.Element) -> list[ET.Element]:
    """The badge's two coloured boxes, left then right."""
    return [r for r in root.iter(f"{SVG}rect") if r.get("data-part") in {"label", "value"}]


def _texts(root: ET.Element) -> list[ET.Element]:
    return list(root.iter(f"{SVG}text"))


def test_a_data_badge_names_the_tier_and_score_in_the_tiers_colour() -> None:
    root = _parse(data_badge("Staff Engineer", 82))

    assert [t.text for t in _texts(root)] == ["Skill Issue", "Staff Engineer · 82"]
    assert _halves(root)[1].get("fill") == "#a78bfa"
    assert root.get("role") == "img"
    assert root.get("aria-label") == "Skill Issue: Staff Engineer, 82"
    assert root.find(f"{SVG}title").text == "Skill Issue: Staff Engineer, 82"


def test_the_neutral_badge_invites_an_analysis() -> None:
    root = _parse(neutral_badge())

    assert [t.text for t in _texts(root)] == ["Skill Issue", "analyze →"]
    assert _halves(root)[1].get("fill") == "#a3a3a3"
    assert root.get("aria-label") == "Skill Issue: analyze this profile"


@pytest.mark.parametrize("tier", TIERS)
def test_text_never_clips_its_box(tier: str) -> None:
    root = _parse(data_badge(tier, 100))
    halves, texts = _halves(root), _texts(root)

    for box, text in zip(halves, texts, strict=True):
        assert float(box.get("width")) >= float(text.get("textLength")) + 12
    assert float(root.get("width")) == sum(float(b.get("width")) for b in halves)
    assert root.get("height") == "20"


def test_every_tier_has_its_share_card_colour() -> None:
    assert TIER_ACCENT == {
        "Hobbyist": "#f59e0b",
        "Student Builder": "#fb923c",
        "Entry-Level Engineer": "#facc15",
        "Professional Developer": "#34d399",
        "Senior Engineer": "#22d3ee",
        "Staff Engineer": "#a78bfa",
        "Principal Engineer": "#818cf8",
    }


def test_an_unknown_tier_falls_back_to_neutral_grey() -> None:
    assert _halves(_parse(data_badge("Wizard", 50)))[1].get("fill") == "#a3a3a3"


def test_label_text_is_white_and_value_text_dark() -> None:
    left, right = _texts(_parse(data_badge("Hobbyist", 3)))

    assert left.get("fill") == "#ffffff"
    assert right.get("fill") == "#0a0a0a"
    assert _halves(_parse(data_badge("Hobbyist", 3)))[0].get("fill") == "#111111"


def test_a_character_without_a_known_width_counts_as_an_m() -> None:
    assert text_width("€") == text_width("m")
    assert text_width("Skill Issue") > text_width("Skill")
