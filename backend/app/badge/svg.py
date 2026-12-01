"""The README badge (v1.2.0), drawn without any network call.

Two halves: "Skill Issue" on near-black, then the tier and score on the tier's
colour (or "analyze →" on grey). Each text carries its measured width as
`textLength`, so it fills its box whichever font the viewer has.
"""

from math import ceil
from xml.sax.saxutils import escape

from app.badge.widths import VERDANA_11

# The share card's tier colours (frontend/src/lib/og-palette.ts); a test holds the two together.
TIER_ACCENT: dict[str, str] = {
    "Hobbyist": "#f59e0b",
    "Student Builder": "#fb923c",
    "Entry-Level Engineer": "#facc15",
    "Professional Developer": "#34d399",
    "Senior Engineer": "#22d3ee",
    "Staff Engineer": "#a78bfa",
    "Principal Engineer": "#818cf8",
}
NEUTRAL_ACCENT = "#a3a3a3"

_LABEL = "Skill Issue"
_LABEL_FILL = "#111111"
_LABEL_TEXT = "#ffffff"
# Dark text keeps every tier colour at 6:1 contrast or better.
_VALUE_TEXT = "#0a0a0a"
_PADDING = 6
_HEIGHT = 20
_FONT = "Verdana,Geneva,DejaVu Sans,sans-serif"


def text_width(text: str) -> float:
    """The text's width at 11 px Verdana; an unknown character counts as an m."""
    fallback = VERDANA_11["m"]
    return round(sum(VERDANA_11.get(ch, fallback) for ch in text), 2)


def _text(x: float, fill: str, width: float, content: str) -> str:
    return (
        f'<text x="{x}" y="14" fill="{fill}" textLength="{width}" '
        f'lengthAdjust="spacingAndGlyphs">{escape(content)}</text>'
    )


def _badge(value: str, fill: str, accessible_name: str) -> str:
    label_width, value_width = text_width(_LABEL), text_width(value)
    left = ceil(label_width + 2 * _PADDING)
    right = ceil(value_width + 2 * _PADDING)
    total = left + right
    name = escape(accessible_name, {'"': "&quot;"})
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="{_HEIGHT}" '
        f'role="img" aria-label="{name}">'
        f"<title>{escape(accessible_name)}</title>"
        f'<clipPath id="r"><rect width="{total}" height="{_HEIGHT}" rx="3" fill="#fff"/></clipPath>'
        '<g clip-path="url(#r)">'
        f'<rect data-part="label" width="{left}" height="{_HEIGHT}" fill="{_LABEL_FILL}"/>'
        f'<rect data-part="value" x="{left}" width="{right}" height="{_HEIGHT}" fill="{fill}"/>'
        "</g>"
        f'<g font-family="{_FONT}" font-size="11" text-anchor="middle">'
        + _text(left / 2, _LABEL_TEXT, label_width, _LABEL)
        + _text(left + right / 2, _VALUE_TEXT, value_width, value)
        + "</g></svg>"
    )


def data_badge(tier: str, total: int) -> str:
    """The opted-in badge: tier and score on the tier's colour."""
    return _badge(
        f"{tier} · {total}",
        TIER_ACCENT.get(tier, NEUTRAL_ACCENT),
        f"Skill Issue: {tier}, {total}",
    )


def neutral_badge() -> str:
    """Every other badge: an invitation, never an error image."""
    return _badge("analyze →", NEUTRAL_ACCENT, "Skill Issue: analyze this profile")
