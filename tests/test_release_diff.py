"""The catalogue difference report: what changed, by id, and who it affects."""
from __future__ import annotations

import copy
import json
import subprocess

import pytest

from conftest import ROOT
from release_diff import (
    REFERENCE,
    REVIEW,
    TOOL,
    changelog_entry,
    diff_catalogues,
    impact_of,
    render_markdown,
    unexplained,
)

FULL = ROOT / "dist" / "sccg.full.json"


def _catalogue() -> dict:
    return json.loads(FULL.read_text(encoding="utf-8"))


def _by_id(items: list[dict], item_id: str) -> dict:
    return next(item for item in items if item["id"] == item_id)


def test_identical_catalogues_have_no_changes() -> None:
    old = _catalogue()
    new = copy.deepcopy(old)
    new["sccg_version"] = new["document"]["sccg_version"] = "9.9.9"
    assert diff_catalogues(old, new) == []


def test_changes_are_reported_by_id_and_field() -> None:
    old = _catalogue()
    new = copy.deepcopy(old)
    _by_id(new["prechecks"], "check-explicit-strategy")["fires_when"] = "Something else."
    _by_id(new["guidelines"], "EV.4")["statement"] = "Another statement."
    profile = _by_id(new["review_profiles"], "claim_review")
    profile["review_passes"][0]["guideline_ids"].append("SU.3")
    changes = {(change.section, change.label): change for change in diff_catalogues(old, new)}
    assert set(changes) == {
        ("prechecks", "check-explicit-strategy"),
        ("guidelines", "EV.4"),
        ("review_profiles", "claim_review"),
    }
    assert [(f.path, f.impact) for f in changes[("prechecks", "check-explicit-strategy")].fields] == [("fires_when", TOOL)]
    assert [(f.path, f.impact) for f in changes[("guidelines", "EV.4")].fields] == [("statement", REVIEW)]
    (pass_change,) = changes[("review_profiles", "claim_review")].fields
    assert pass_change.path == f"review_passes[{profile['review_passes'][0]['id']}].guideline_ids"
    assert pass_change.impact == TOOL


def test_added_removed_and_retired_ids() -> None:
    old = _catalogue()
    new = copy.deepcopy(old)
    removed = new["guidelines"].pop()
    new["retired_guidelines"].append({**new["retired_guidelines"][0], "id": removed["id"]})
    new["data_packages"].append({**new["data_packages"][0], "id": "NEW_PACKAGE"})
    kinds = {(change.section, change.label): change.kind for change in diff_catalogues(old, new)}
    assert kinds[("guidelines", removed["id"])] == "removed"
    assert kinds[("retired_guidelines", removed["id"])] == "added"
    assert kinds[("data_packages", "NEW_PACKAGE")] == "added"


@pytest.mark.parametrize(
    ("section", "path", "impact"),
    [
        ("guidelines", "tool.markers[absolute].terms", TOOL),
        ("guidelines", "tool.detection_hints", REVIEW),
        ("guidelines", "examples.good", REVIEW),
        ("guidelines", "references", REFERENCE),
        ("guidelines", "<item>", TOOL),
        ("data_packages", "required_fields", TOOL),
        ("data_packages", "field_meanings.text", REVIEW),
        ("review_profiles", "review_passes[wording].question", REVIEW),
        ("review_profiles", "review_passes[wording].<item>", TOOL),
        ("review_pass_instruction", "", REVIEW),
        ("review_profile_diagram_layout", "center.x", REFERENCE),
        ("document", "purpose", REFERENCE),
    ],
)
def test_impact_classification(section: str, path: str, impact: str) -> None:
    assert impact_of(section, path) == impact


CHANGELOG = """## Versioning

Changes in contract `3.2.0`, from `3.1.0`: added a field to `SELECTED_CLAIM`.

Changes in content `0.12.0`, from `0.11.0`, which change behaviour (issue #40):

- **`check-explicit-strategy`** now needs two sub-claims. EV.4's statement is shorter.

Changes in content `0.11.0`, from `0.10.0`: AR.9 was mentioned here.

## Next heading
"""


def test_changelog_entry_runs_to_the_next_entry() -> None:
    entry = changelog_entry(CHANGELOG, "content", "0.12.0")
    assert entry is not None
    assert "check-explicit-strategy" in entry and "EV.4" in entry
    assert "AR.9" not in entry
    assert changelog_entry(CHANGELOG, "content", "0.13.0") is None
    assert changelog_entry(CHANGELOG, "contract", "3.2.0") is not None


def test_unexplained_lists_only_unnamed_changes() -> None:
    old = _catalogue()
    new = copy.deepcopy(old)
    _by_id(new["prechecks"], "check-explicit-strategy")["fires_when"] = "Something else."
    _by_id(new["guidelines"], "EV.4")["statement"] = "Another statement."
    _by_id(new["guidelines"], "EV.1")["statement"] = "Another statement."
    changes = diff_catalogues(old, new)
    assert unexplained(changes, changelog_entry(CHANGELOG, "content", "0.12.0")) == ["EV.1"]
    assert unexplained(changes, None) == ["EV.1", "EV.4", "check-explicit-strategy"]


def test_a_longer_id_does_not_explain_a_shorter_one() -> None:
    old = _catalogue()
    new = copy.deepcopy(old)
    _by_id(new["guidelines"], "EV.1")["statement"] = "Another statement."
    assert unexplained(diff_catalogues(old, new), "Changes in content `1.0.0`: EV.10 changed.") == ["EV.1"]


def test_report_names_changes_and_what_is_unexplained() -> None:
    old = _catalogue()
    new = copy.deepcopy(old)
    _by_id(new["prechecks"], "check-explicit-strategy")["fires_when"] = "Something else."
    changes = diff_catalogues(old, new)
    report = render_markdown(changes, "0.11.0", ("0.11.0", "0.12.0", "3.1.0", "3.1.0"), ["check-explicit-strategy"], False)
    assert "### prechecks" in report
    assert "`fires_when`" in report and "Something else." in report
    assert "**Not explained**" in report and "no changelog entry for content `0.12.0`" in report


def _released(tag: str) -> dict | None:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{tag}:dist/sccg.full.json"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return json.loads(result.stdout) if result.returncode == 0 else None


# The entry as released. CHANGELOG.md no longer goes back this far.
ENTRY_0_11_0 = """Changes in content `0.11.0`, from `0.10.0`, which change behaviour without changing the contract's shape (issue #26):

- **`check-explicit-strategy` fires on sub-claims only.** Its `fires_when` said "at least one supporting child element", and `CHILDREN` includes solutions and evidence links, so read literally every claim supported directly by evidence fired. AR.2's check description, detection hint, and bad example all concern a claim decomposed into sub-claims, and that is the question the pre-check answers: it now fires when the selected claim has at least one supporting child claim and no strategy or reasoning element between them. A claim whose only supporting children are evidence elements does not fire, and evidence children alongside a sub-claim do not change the result. This corrects an unclear definition rather than asking a new question, but a tool that implemented the literal reading must narrow it to keep reporting the pre-check's id; a tool that already ran it on sub-claims only needs no change. The pre-check id and `expected_data` are unchanged, and its `display_name` now says "sub-claims".
"""


def test_replay_of_0_10_0_to_0_11_0() -> None:
    """The plan's acceptance case: 0.11.0 changed one pre-check's name and trigger, and nothing else."""
    old, new = _released("0.10.0"), _released("0.11.0")
    if old is None or new is None:
        pytest.skip("release tags 0.10.0 and 0.11.0 are not in this clone")
    changes = diff_catalogues(old, new)
    assert [(change.section, change.label, change.kind) for change in changes] == [
        ("prechecks", "check-explicit-strategy", "changed")
    ]
    assert [(f.path, f.impact) for f in changes[0].fields] == [("display_name", REVIEW), ("fires_when", TOOL)]
    entry = changelog_entry(ENTRY_0_11_0, "content", "0.11.0")
    assert unexplained(changes, entry) == []
