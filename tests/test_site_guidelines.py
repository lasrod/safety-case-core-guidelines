"""Presentation may change without changing the published guideline text."""

import re

from build_site import _render_guidelines, _render_quick_index
from sccg_common import guidelines_by_category, load_content_model


def test_guideline_boundaries_and_content():
    model = load_content_model()
    groups = guidelines_by_category(model)
    rules = [g for cat in model["categories"] for g in groups[cat["id"]]]
    sections = re.findall(
        r'<section class="rule(?: alternate)?" data-rule="([^"]+)" markdown="1">(.*?)</section>',
        _render_guidelines(model),
        re.DOTALL,
    )
    assert [key for key, _ in sections] == [g["id"] for g in rules]
    index = _render_quick_index(model)
    for (_, section), g in zip(sections, rules):
        assert index.count(f'](#{g["anchor"]})') == 1
        lines = [
            f'<a id="{g["anchor"]}"></a>',
            f'### {g["id"]}: {g["title"]}',
            "**Guideline**", g["statement"],
            "**Why**", g["rationale"],
            "**Review prompts**", *["- " + p for p in g["review_prompts"]],
        ]
        if g["distinguish_from"]:
            lines.append("**Not to be confused with**")
            for note in g["distinguish_from"]:
                key = note["id"]
                anchor = key.lower().replace(".", "")
                lines.append(f'- [{key}](#{anchor}): {note["note"]}')
        lines.append("**Example**")
        for label in ("Bad", "Problem", "Good"):
            lines.extend([f"*{label}*", g["examples"][label.lower()]])
        lines.extend(["**References**", g["references_display"]])
        text = re.sub(r'</?div[^>]*>', '', section)
        assert text.split() == " ".join(lines).split(), g["id"]
