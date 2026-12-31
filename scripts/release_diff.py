"""What changed in the catalogue since a release, by stable id, and who it affects.

The release guard says whether a change is versioned. This says what the
change is, so that a maintainer can decide whether it is intended and a
consumer can see what to do about it:

- every added, removed and changed id, and within each the fields that changed,
  with the old and new value where they are short enough to read;
- for each changed field, who it affects: a tool that implements it in code
  (`tool`), a reviewer who is given its text (`review`), or neither, because it
  is documentation, metadata or site layout (`reference`);
- whether every change is explained in the tool-integration.md changelog entry
  of the current version.

Run it to print the report for the last release (or any ref):

    python scripts/release_diff.py
    python scripts/release_diff.py --release-ref 0.10.0
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VERSION_KEYS = ("schema_version", "sccg_version")
# The key that identifies an item in a list, in order of preference.
ITEM_KEYS = ("id", "element", "kind")
SHORT = 160

# Who a change affects, by section and field. The first match wins; a
# section's "*" entry covers its other fields, and an item added or removed
# counts as a change to the item's "<item>" field.
TOOL, REVIEW, REFERENCE = "tool", "review", "reference"
IMPACT_RULES: dict[str, list[tuple[str, str]]] = {
    "guidelines": [
        ("<item>", TOOL),
        ("category", TOOL),
        ("tool.detection_hints", REVIEW),
        ("tool", TOOL),
        ("references", REFERENCE),
        ("*", REVIEW),
    ],
    "prechecks": [
        ("<item>", TOOL),
        ("fires_when", TOOL),
        ("expected_data", TOOL),
        ("result_type", TOOL),
        ("related_guideline_ids", TOOL),
        ("*", REVIEW),
    ],
    "review_profiles": [
        ("<item>", TOOL),
        ("applies_to", TOOL),
        ("guideline_ids", TOOL),
        ("required_data", TOOL),
        ("optional_data", TOOL),
        ("when_absent", TOOL),
        ("review_passes.<item>", TOOL),
        ("review_passes.guideline_ids", TOOL),
        ("*", REVIEW),
    ],
    "data_packages": [
        ("<item>", TOOL),
        ("required_fields", TOOL),
        ("optional_fields", TOOL),
        ("role", TOOL),
        ("element_role", TOOL),
        ("max_items", TOOL),
        ("field_types", TOOL),
        ("*", REVIEW),
    ],
    "availability_states": [("<item>", TOOL), ("*", REVIEW)],
    "selectable_elements": [("*", TOOL)],  # Removed in contract 6.
    "element_types": [("*", TOOL)],
    "retired_guidelines": [("*", TOOL)],
    "review_pass_instruction": [("*", REVIEW)],
    "review_pass_merge": [("*", REVIEW)],
    "review_result": [("instruction", REVIEW), ("*", TOOL)],
    "when_unavailable": [("*", REVIEW)],
    "when_partial": [("*", REVIEW)],
    "value_types": [("*", TOOL)],
    "marker_matching": [("*", TOOL)],
    "item_types": [("*", TOOL)],
    "authoring_guidance": [("*", REVIEW)],
}
IMPACT_MEANING = {
    TOOL: "A tool that implements this in code, such as pre-checks, packet building, profile lookup or "
    "availability, must check whether its implementation still matches.",
    REVIEW: "Text that a reviewer, person or AI, is given changed. Compare review results on the "
    "baseline cases before release; reviews that cite these ids under the old version may warrant "
    "reassessment.",
    REFERENCE: "Documentation, sources, metadata or site layout only; no review or tool behaviour changes.",
}


@dataclass
class FieldChange:
    path: str
    before: Any
    after: Any
    impact: str = REFERENCE


@dataclass
class ItemChange:
    section: str
    item: str | None
    kind: str  # added, removed, changed, reordered
    fields: list[FieldChange] = field(default_factory=list)

    @property
    def label(self) -> str:
        """The name a changelog entry has to mention: the id, or the section key."""
        return self.item if self.item is not None else self.section

    @property
    def impacts(self) -> set[str]:
        return {change.impact for change in self.fields}


def _item_key(items: list[Any]) -> str | None:
    if not items or not all(isinstance(item, dict) for item in items):
        return None
    for key in ITEM_KEYS:
        values = [item.get(key) for item in items]
        if all(isinstance(value, str) for value in values) and len(set(values)) == len(values):
            return key
    return None


def _keyed(before: Any, after: Any) -> str | None:
    if not (isinstance(before, list) and isinstance(after, list)):
        return None
    # Each side must be keyed, and unique, on its own; the two share ids.
    keys = {_item_key(side) for side in (before, after) if side}
    return keys.pop() if len(keys) == 1 else None


def _field_changes(before: Any, after: Any, path: str) -> list[FieldChange]:
    if before == after:
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        changes = []
        for key in sorted(set(before) | set(after)):
            sub = f"{path}.{key}" if path else key
            if key not in before or key not in after:
                changes.append(FieldChange(sub, before.get(key), after.get(key)))
            else:
                changes.extend(_field_changes(before[key], after[key], sub))
        return changes
    key = _keyed(before, after)
    if key is not None:
        old = {item[key]: item for item in before}
        new = {item[key]: item for item in after}
        changes = []
        for item_id in list(old) + [item_id for item_id in new if item_id not in old]:
            sub = f"{path}[{item_id}]"
            if item_id not in new:
                changes.append(FieldChange(f"{sub}.<item>", "present", None))
            elif item_id not in old:
                changes.append(FieldChange(f"{sub}.<item>", None, "added"))
            else:
                changes.extend(_field_changes(old[item_id], new[item_id], sub))
        if not changes and [item[key] for item in before] != [item[key] for item in after]:
            changes.append(FieldChange(f"{path}.<order>", [item[key] for item in before], [item[key] for item in after]))
        return changes
    return [FieldChange(path, before, after)]


def _rule_path(path: str) -> str:
    """`review_passes[wording].guideline_ids` -> `review_passes.guideline_ids`."""
    return re.sub(r"\[[^\]]*\]", "", path)


def impact_of(section: str, path: str) -> str:
    rule_path = _rule_path(path)
    for prefix, impact in IMPACT_RULES.get(section, []):
        if prefix == "*" or rule_path == prefix or rule_path.startswith(prefix + "."):
            return impact
    return REFERENCE


def _without_versions(catalogue: dict[str, Any]) -> dict[str, Any]:
    stripped = {key: value for key, value in catalogue.items() if key not in VERSION_KEYS}
    if isinstance(catalogue.get("document"), dict):
        stripped["document"] = {
            key: value for key, value in catalogue["document"].items() if key not in VERSION_KEYS
        }
    return stripped


def diff_catalogues(old: dict[str, Any], new: dict[str, Any]) -> list[ItemChange]:
    """Every difference between two catalogues other than their versions."""
    old, new = _without_versions(old), _without_versions(new)
    result: list[ItemChange] = []
    for section in sorted(set(old) | set(new)):
        before, after = old.get(section), new.get(section)
        if before == after:
            continue
        key = _keyed(before, after)
        if key is None:
            fields = _field_changes(before, after, "")
            for change in fields:
                change.impact = impact_of(section, change.path)
            result.append(ItemChange(section, None, "changed", fields))
            continue
        old_items = {item[key]: item for item in before}
        new_items = {item[key]: item for item in after}
        for item_id in list(old_items) + [item_id for item_id in new_items if item_id not in old_items]:
            if item_id not in new_items:
                change = ItemChange(section, item_id, "removed", [FieldChange("<item>", "present", None)])
            elif item_id not in old_items:
                change = ItemChange(section, item_id, "added", [FieldChange("<item>", None, "added")])
            elif old_items[item_id] != new_items[item_id]:
                change = ItemChange(section, item_id, "changed", _field_changes(old_items[item_id], new_items[item_id], ""))
            else:
                continue
            for field_change in change.fields:
                field_change.impact = impact_of(section, field_change.path)
            result.append(change)
        if [item[key] for item in before] != [item[key] for item in after] and set(old_items) == set(new_items):
            result.append(
                ItemChange(section, None, "reordered", [FieldChange("<order>", list(old_items), list(new_items), REFERENCE)])
            )
    return result


# Changelog -----------------------------------------------------------------

CHANGELOG_HEAD = re.compile(r"^Changes in ", re.MULTILINE)


def changelog_entry(text: str, kind: str, version: str) -> str | None:
    """The tool-integration.md changelog paragraph for one version, or None.

    `kind` is "content" (for sccg_version) or "contract" (for schema_version).
    An entry runs from its "Changes in ..." line to the next one or the next
    heading.
    """
    if kind == "content":
        head = re.compile(rf"^Changes in content `{re.escape(version)}`", re.MULTILINE)
    else:
        head = re.compile(rf"^Changes in (?:contract )?`{re.escape(version)}`", re.MULTILINE)
    match = head.search(text)
    if not match:
        return None
    rest = text[match.end():]
    ends = [m.start() for m in (CHANGELOG_HEAD.search(rest), re.search(r"^#", rest, re.MULTILINE)) if m]
    return text[match.start(): match.end() + (min(ends) if ends else len(rest))]


def _mentions(text: str, label: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(label)}(?![\w])", text) is not None


def unexplained(changes: list[ItemChange], entry: str | None) -> list[str]:
    """Labels of changes that the changelog entry does not mention."""
    labels = sorted({change.label for change in changes if change.kind != "reordered"})
    if entry is None:
        return labels
    return [label for label in labels if not _mentions(entry, label)]


# Report --------------------------------------------------------------------


def _short(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= SHORT else text[: SHORT - 1] + "…"


def _text_delta(before: str, after: str, context: int = 40) -> tuple[str, str]:
    """The part of two long texts that differs, with a little context either side."""
    before, after = " ".join(before.split()), " ".join(after.split())
    prefix = 0
    while prefix < min(len(before), len(after)) and before[prefix] == after[prefix]:
        prefix += 1
    suffix = 0
    while (
        suffix < min(len(before), len(after)) - prefix
        and before[len(before) - 1 - suffix] == after[len(after) - 1 - suffix]
    ):
        suffix += 1
    start = max(0, prefix - context)

    def cut(text: str) -> str:
        end = min(len(text), len(text) - suffix + context)
        return ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")

    return cut(before), cut(after)


def _describe(change: FieldChange) -> str:
    path = change.path.replace(".<item>", "") or "text"
    if change.path.endswith("<item>"):
        return f"`{path}` {'added' if change.before is None else 'removed'}"
    if change.path.endswith("<order>"):
        return f"`{path.replace('.<order>', '')}` reordered"
    if isinstance(change.before, list) and isinstance(change.after, list) and all(
        isinstance(value, (str, int, float)) for value in change.before + change.after
    ):
        added = [value for value in change.after if value not in change.before]
        removed = [value for value in change.before if value not in change.after]
        parts = []
        if added:
            parts.append("added " + ", ".join(f"`{value}`" for value in added))
        if removed:
            parts.append("removed " + ", ".join(f"`{value}`" for value in removed))
        return f"`{path}`: " + ("; ".join(parts) if parts else "order changed")
    if change.before is None:
        return f"`{path}` added: {_short(change.after)}"
    if change.after is None:
        return f"`{path}` removed (was: {_short(change.before)})"
    if isinstance(change.before, str) and isinstance(change.after, str) and (
        len(change.before) > SHORT or len(change.after) > SHORT
    ):
        before, after = _text_delta(change.before, change.after)
        return f"`{path}`: {_short(before)} → {_short(after)}"
    return f"`{path}`: {_short(change.before)} → {_short(change.after)}"


def render_markdown(
    changes: list[ItemChange],
    ref: str,
    versions: tuple[str, str, str, str],
    missing: list[str],
    entry_found: bool,
) -> str:
    old_sccg, new_sccg, old_schema, new_schema = versions
    lines = [
        f"## Catalogue changes since release {ref}",
        "",
        f"Content `{old_sccg}` → `{new_sccg}`, contract `{old_schema}` → `{new_schema}`.",
        "",
    ]
    if not changes:
        lines.append("No difference in the catalogue other than the versions.")
        return "\n".join(lines) + "\n"

    for impact in (TOOL, REVIEW, REFERENCE):
        labels = sorted({change.label for change in changes if impact in change.impacts})
        if labels:
            lines.append(f"- **{impact}** ({len(labels)}): " + ", ".join(f"`{label}`" for label in labels))
            lines.append(f"  {IMPACT_MEANING[impact]}")
    lines.append("")

    if missing:
        where = (
            f"the changelog entry for content `{new_sccg}` in tool-integration.md"
            if entry_found
            else f"tool-integration.md, which has no changelog entry for content `{new_sccg}` yet"
        )
        lines.append(f"**Not explained** in {where}: " + ", ".join(f"`{label}`" for label in missing))
    else:
        lines.append(f"Every change is named in the changelog entry for content `{new_sccg}`.")
    lines.append("")

    sections: dict[str, list[ItemChange]] = {}
    for change in changes:
        sections.setdefault(change.section, []).append(change)
    for section, items in sections.items():
        lines.append(f"### {section}")
        lines.append("")
        for change in items:
            name = f"`{change.item}`" if change.item else "(section)"
            tags = ", ".join(sorted(change.impacts))
            if change.kind in ("added", "removed"):
                lines.append(f"- {name} **{change.kind}** ({tags})")
                continue
            lines.append(f"- {name} {change.kind} ({tags})")
            for field_change in change.fields:
                lines.append(f"  - {_describe(field_change)} — {field_change.impact}")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_dist import build_outputs
    from release_guard import ReleaseRefError, find_release_ref, read_release_catalogue
    from sccg_common import DIST, ROOT, load_content_model

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--release-ref", help="git ref of the release (default: the nearest x.y.z tag)")
    args = parser.parse_args(argv)
    try:
        ref = args.release_ref or find_release_ref(ROOT)
        old = read_release_catalogue(ROOT, ref)
    except ReleaseRefError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    new = json.loads(build_outputs(load_content_model())[DIST / "sccg.full.json"])
    changes = diff_catalogues(old, new)
    entry = changelog_entry((ROOT / "tool-integration.md").read_text(encoding="utf-8"), "content", new["sccg_version"])
    missing = unexplained(changes, entry) if changes else []
    versions = (old["sccg_version"], new["sccg_version"], old["schema_version"], new["schema_version"])
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(render_markdown(changes, ref, versions, missing, entry is not None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
