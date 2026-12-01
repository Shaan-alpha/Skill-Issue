"""v1.2.0: the README badge, drawn without any network call."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import get_args

import pytest

from app.badge.svg import NEUTRAL_ACCENT, TIER_ACCENT, data_badge, neutral_badge, text_width
from app.models import TierName

SVG = "{http://www.w3.org/2000/svg}"
TIERS = get_args(TierName)
FRONTEND_LIB = Path(__file__).resolve().parents[3] / "frontend" / "src" / "lib"


def _halves(root: ET.Element) -> list[ET.Element]:
    """The badge's two coloured boxes, left then right."""
    return [r for r in root.iter(f"{SVG}rect") if r.get("data-part") in {"label", "value"}]


def _texts(root: ET.Element) -> list[ET.Element]:
    return list(root.iter(f"{SVG}text"))


def test_a_data_badge_names_the_tier_and_score_in_the_tiers_colour() -> None:
    root = ET.fromstring(data_badge("Staff Engineer", 82))

    assert [t.text for t in _texts(root)] == ["Skill Issue", "Staff Engineer · 82"]
    assert _halves(root)[1].get("fill") == "#a78bfa"
    assert root.get("role") == "img"
    assert root.get("aria-label") == "Skill Issue: Staff Engineer, 82"
    assert root.find(f"{SVG}title").text == "Skill Issue: Staff Engineer, 82"


def test_the_neutral_badge_invites_an_analysis() -> None:
    root = ET.fromstring(neutral_badge())

    assert [t.text for t in _texts(root)] == ["Skill Issue", "analyze →"]
    assert _halves(root)[1].get("fill") == "#a3a3a3"
    assert root.get("aria-label") == "Skill Issue: analyze this profile"


@pytest.mark.parametrize("tier", TIERS)
def test_text_never_clips_its_box(tier: str) -> None:
    root = ET.fromstring(data_badge(tier, 100))
    halves, texts = _halves(root), _texts(root)

    for box, text in zip(halves, texts, strict=True):
        assert float(box.get("width")) >= float(text.get("textLength")) + 12
    assert float(root.get("width")) == sum(float(b.get("width")) for b in halves)
    assert root.get("height") == "20"


def test_every_tier_has_its_share_card_colour() -> None:
    """The share card's palette (og-palette.ts) is the source; the badge copies it."""
    palette = (FRONTEND_LIB / "og-palette.ts").read_text(encoding="utf-8")
    block = re.search(r"const ACCENT_BY_TIER[^=]*=\s*\{(.*?)\};", palette, re.S)
    assert block is not None, "ACCENT_BY_TIER is no longer a flat object literal"
    pairs = re.findall(r'^\s*(?:"([^"]+)"|(\w+)):\s*"(#[0-9a-fA-F]{6})"', block.group(1), re.M)
    card = {quoted or bare: colour for quoted, bare, colour in pairs}

    assert set(card) == set(TIERS)
    assert card == TIER_ACCENT
    assert f'const FALLBACK_ACCENT = "{NEUTRAL_ACCENT}"' in palette


def test_the_frontends_stand_in_is_the_neutral_badge_byte_for_byte() -> None:
    """When the backend can't answer, the frontend route serves its own copy."""
    source = (FRONTEND_LIB / "badge.ts").read_text(encoding="utf-8")
    copy = re.search(r"export const NEUTRAL_BADGE_SVG = `(.*?)`;", source, re.S)
    assert copy is not None, "NEUTRAL_BADGE_SVG is no longer a template literal"

    assert copy.group(1) == neutral_badge()


def test_an_unknown_tier_falls_back_to_neutral_grey() -> None:
    assert _halves(ET.fromstring(data_badge("Wizard", 50)))[1].get("fill") == "#a3a3a3"


def test_label_text_is_white_and_value_text_dark() -> None:
    left, right = _texts(ET.fromstring(data_badge("Hobbyist", 3)))

    assert left.get("fill") == "#ffffff"
    assert right.get("fill") == "#0a0a0a"
    assert _halves(ET.fromstring(data_badge("Hobbyist", 3)))[0].get("fill") == "#111111"


def test_a_character_without_a_known_width_counts_as_an_m() -> None:
    assert text_width("€") == text_width("m")
