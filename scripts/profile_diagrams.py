"""Draw one diagram per review profile: what to send when an element is reviewed.

The element under review is in the middle. What it supports or is attached to is
above, its support is below, and its own context is beside it. Which packages are
drawn, and whether as required or optional, comes from the profile. Only the
captions are written here. A package without a caption or a place, or a text that
does not fit, is an error, so a profile change cannot leave a diagram wrong.
"""
from __future__ import annotations

from html import escape

WIDTH = 1060
INK, MUTE, BLUE, TEAL, GREY = "#17324a", "#52677a", "#1f6fa8", "#0b7a70", "#8796a3"

# Helvetica and Arial advance widths for the characters " " to "~", per 1000 em.
_WIDTHS = [
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, *[556] * 10, 278, 278, 584, 584,
    584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667,
    611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222,
    222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584,
]
_BOLD = 1.1  # bold is at most about a tenth wider over a phrase

NAMES = {
    "claim": "a claim", "strategy": "a strategy", "evidence": "evidence", "assumption": "an assumption",
    "justification": "a justification", "context": "a context element", "challenge": "a challenge",
}
# Where a required package is drawn. CONFIDENCE_OF is a note for a claim, which seldom has one.
ABOVE = ("CONFIDENCE_OF", "INHERITED_CONTEXT", "SUPPORTED_CLAIMS", "PARENT")
BESIDE = ("DIRECT_CONTEXT", "EVIDENCE_ITEM")
BELOW = ("CHILDREN", "STRATEGY", "EVIDENCE_PATH")

# A required package's heading and the line under it, for a role or for every role (None).
CARDS = {
    ("PARENT", "claim"): ("What the claim supports", "a goal, or a strategy under a goal"),
    ("PARENT", "strategy"): ("The claim it argues for", "usually the goal above"),
    ("PARENT", "evidence"): ("Directly above it", "or what it challenges"),
    ("PARENT", "challenge"): ("What it challenges", "an element, or a link between two"),
    ("PARENT", None): ("What it is attached to", "usually a goal or a strategy"),
    ("SUPPORTED_CLAIMS", None): ("Claims it supports", "past any strategy"),
    ("INHERITED_CONTEXT", "challenge"): ("Context of its target", "attached to it or above it"),
    ("INHERITED_CONTEXT", None): ("Context from above", "still applies to it"),
    ("CONFIDENCE_OF", None): ("What it is about", "for a confidence argument"),
    ("DIRECT_CONTEXT", None): ("Its own context", "attached to it"),
    ("EVIDENCE_ITEM", None): ("Its document details", "version, date, section"),
    ("CHILDREN", "strategy"): ("What it leads to", "usually goals"),
    ("CHILDREN", None): ("Its direct support", "goals, evidence"),
    ("STRATEGY", None): ("Its strategies", "if it has any"),
    ("EVIDENCE_PATH", None): ("All the evidence", "and the steps to it"),
}
OPTIONAL = {
    ("CHALLENGES", None): "Doubts raised against it",
    ("SIBLING_CLAIMS", None): "Claims beside it",
    ("PARENT", None): "What it is attached to",
    ("CHILDREN", None): "What supports it",
    ("DIRECT_CONTEXT", None): "Its own context",
    ("INHERITED_CONTEXT", None): "Context from above",
    ("STRATEGY", None): "The strategy it explains",
    ("EVIDENCE_PATH", None): "Evidence, and the steps to it",
    ("EVIDENCE_ITEM", None): "Evidence version and section",
    ("EVIDENCE_BASIS", None): "Evidence coverage and limits",
    ("PROJECT_GLOSSARY", None): "Project terms",
    ("STANDARD_LINKS", None): "Linked standards",
    ("CHANGE_HISTORY", None): "Earlier findings and changes",
}
NOTES = {
    "claim": [
        ("CONFIDENCE_OF", "is also required, but is empty for an ordinary claim."),
        (None, "Packages can overlap: a strategy right below the claim is also part of its direct support."),
    ],
    "evidence": [(None, "Packages can overlap: a claim directly above the evidence is in both PARENT and SUPPORTED_CLAIMS.")],
    "justification": [("CONFIDENCE_OF", "is empty unless this is a confidence argument.")],
}


class DiagramError(ValueError):
    pass


def _caption(table: dict, package: str, role: str):
    for key in ((package, role), (package, None)):
        if key in table:
            return table[key]
    raise DiagramError(f"scripts/profile_diagrams.py has no caption for {package} in a {role} review")


class _Drawing:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def text(self, x: float, y: float, text: str, size: int, left: float, right: float, *,
             bold: bool = False, fill: str = INK, middle: bool = False) -> float:
        """Write one line of text, which must fit between left and right. Returns its width."""
        if not all(" " <= character <= "~" for character in text):
            raise DiagramError(f"cannot measure {text!r}: use ASCII")
        width = sum(_WIDTHS[ord(character) - 32] for character in text) * size / 1000 * (_BOLD if bold else 1)
        start = x - width / 2 if middle else x
        if start < left or start + width > right:
            raise DiagramError(f"{text!r} does not fit in its box in the profile diagram; shorten it")
        self.parts.append(
            f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}"'
            + (' font-weight="700"' if bold else "") + (' text-anchor="middle"' if middle else "")
            + f">{escape(text)}</text>"
        )
        return width

    def line(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.parts.append(f'<path d="M{x1:g},{y1:g} L{x2:g},{y2:g}" stroke="{INK}" stroke-width="2"/>')

    def card(self, x: float, y: float, width: float, package: str, heading: str, detail: str, selected: bool = False) -> None:
        fill, stroke = (TEAL, TEAL) if selected else ("#eaf3fa", BLUE)
        self.parts.append(
            f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="92" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )
        box = {"left": x + 6, "right": x + width - 6, "middle": True}
        self.text(x + width / 2, y + 29, heading, 17, bold=True, fill="#fff" if selected else INK, **box)
        self.text(x + width / 2, y + 52, detail, 14, fill="#fff" if selected else MUTE, **box)
        self.text(x + width / 2, y + 77, package, 13, bold=True, fill="#fff" if selected else BLUE, **box)


def _places(packages: list[str]) -> list[tuple[str, float, float]]:
    """Each card's left edge and width. What the element hangs from is last, over the element."""
    if len(packages) == 3:
        return [(package, 140 + 190 * index, 180) for index, package in enumerate(packages)]
    left, right = (140, 220), (420, 280)
    if len(packages) == 2:
        return [(packages[0], *left), (packages[1], *right)]
    if len(packages) == 1:
        return [(packages[0], *right)]
    raise DiagramError(f"a row of the profile diagram holds one to three packages, not {packages}")


def render_profile_svg(profile: dict, package_by_id: dict[str, dict]) -> str:
    required, optional = profile["required_data"], profile["optional_data"]
    # An unknown package is reported below, where what is drawn is compared with the profile.
    selected = next((p for p in required if package_by_id.get(p, {}).get("role") == "selected_element"), None)
    if selected is None:
        raise DiagramError(f"{profile['id']} requires no selected-element package")
    role = package_by_id[selected]["element_role"]
    notes = NOTES.get(role, [])
    noted = {package for package, _ in notes if package}
    above, beside, below = ([p for p in row if p in required] for row in (ABOVE, BESIDE, BELOW))
    if role == "claim":
        above = [p for p in above if p not in noted]
    shown = {selected, *above, *beside, *below, *noted}
    if shown != set(required):
        raise DiagramError(f"{profile['id']}: the diagram shows {sorted(shown)} as required, the profile {sorted(required)}")

    draw = _Drawing()
    title = f"What to send when {NAMES[role]} is reviewed"
    draw.text(30, 42, title, 24, 30, WIDTH - 30, bold=True)
    rows = [("Above", above)] * bool(above) + [("Selected", beside)] + [("Below", below)] * bool(below)
    top = {label: 80 + 140 * index for index, (label, _) in enumerate(rows)}
    for label, y in top.items():
        draw.parts.append(f'<rect x="30" y="{y}" width="690" height="120" rx="12" fill="#f5f7f9"/>')
        draw.text(44, y + 65, label, 15, 30, 136, bold=True, fill=MUTE)
    y = top["Selected"] + 14
    for label, packages in rows:
        if label == "Selected":
            continue
        places = _places(packages)
        # To the card the element hangs from, or to the whole row when the three cards share it.
        reach = 14 if len(places) < 3 or packages[-1] == "PARENT" else 0
        if label == "Above":
            draw.line(560, top[label] + 120 - reach, 560, y)
        else:
            draw.line(560, y + 92, 560, top[label] + reach)
        if packages[-1] == "PARENT" and packages[0] == "INHERITED_CONTEXT" and len(places) == 2:
            draw.line(360, top[label] + 60, 420, top[label] + 60)
        for package, x, width in places:
            draw.card(x, top[label] + 14, width, package, *_caption(CARDS, package, role))
    if len(beside) > 1:
        raise DiagramError(f"{profile['id']}: one package fits beside the element, not {beside}")
    for package in beside:
        draw.line(360, y + 46, 420, y + 46)
        draw.card(140, y, 220, package, *_caption(CARDS, package, role))
    draw.card(420, y, 280, selected, f"The {role} under review", "what the reviewer judges", selected=True)

    bottom = 80 + 140 * len(rows) + 20
    for package, note in notes:
        x = 30.0
        if package:
            x += draw.text(x, bottom, package, 13, 30, 720, bold=True, fill=BLUE) + 8
        draw.text(x, bottom, note, 14, 30, 720, fill=MUTE)
        bottom += 26
    bottom -= 26 if notes else 40

    height = max(54 + 48 * len(optional), 140 * len(rows) - 20)
    draw.parts.append(
        f'<rect x="750" y="80" width="280" height="{height}" rx="12" fill="#fff" stroke="{GREY}" stroke-width="1.6" stroke-dasharray="7 5"/>'
    )
    draw.text(770, 110, "Optional: send if you have it", 16, 760, 1024, bold=True)
    for index, package in enumerate(optional):
        draw.text(770, 144 + index * 48, _caption(OPTIONAL, package, role), 15, 760, 1024)
        draw.text(770, 162 + index * 48, package, 12, 760, 1024, bold=True, fill=MUTE)
    page = max(bottom, 80 + height) + 24

    described = f"Required: {', '.join(required)}. Optional: {', '.join(optional)}."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {page}" role="img" aria-labelledby="t d" '
        f'font-family="Arial, Helvetica, sans-serif">\n<title id="t">{title}</title>\n<desc id="d">{described}</desc>\n'
        f'<rect width="{WIDTH}" height="{page}" fill="#fff"/>\n' + "\n".join(draw.parts) + "\n</svg>\n"
    )
