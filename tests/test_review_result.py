"""dist/review_result.schema.json: what a review returns, generated from the catalogue."""
from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft7Validator

from conftest import ROOT, Repo
from sccg_common import review_passes_of

CATALOGUE = json.loads((ROOT / "dist" / "sccg.full.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "dist" / "review_result.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft7Validator(SCHEMA)
PROFILES = {profile["id"]: profile for profile in CATALOGUE["review_profiles"]}


def _result(profile_id: str, code: str = "no_finding") -> dict[str, Any]:
    """A complete review under the profile, every guideline of every pass assessed with `code`."""
    profile = PROFILES[profile_id]
    passes = [
        {
            "profile_id": profile_id,
            "pass_id": pass_id,
            "status": "completed",
            "assessments": [{"guideline_id": each, "code": code} for each in ids],
        }
        for pass_id, ids in review_passes_of(profile)
    ]
    return {
        "sccg_version": CATALOGUE["sccg_version"],
        "profile_id": profile_id,
        "element_id": "G1",
        "element_type": profile["applies_to"][0],
        "status": "complete",
        "passes": passes,
    }


def _errors(result: dict[str, Any]) -> list[str]:
    return [error.message for error in VALIDATOR.iter_errors(result)]


def test_the_schema_is_valid_json_schema() -> None:
    Draft7Validator.check_schema(SCHEMA)


@pytest.mark.parametrize("profile_id", sorted(PROFILES))
def test_a_complete_review_of_every_profile_is_valid(profile_id: str) -> None:
    result = _result(profile_id)
    result["passes"].reverse()
    for element_type in PROFILES[profile_id]["applies_to"]:
        result["element_type"] = element_type
        assert _errors(result) == []


def test_partial_packages_preserve_per_field_counts_from_conformance_packets() -> None:
    fixture = json.loads((ROOT / "conformance/generated/scale-wide-300.json").read_text(encoding="utf-8"))
    packet = next(p for p in fixture["expect"]["packets"] if p["element"] == "G0" and p["state"] == "partial")
    result = _result("claim_review")
    result.update(element_id="G0", partial_packages={packet["package"]: packet["omitted"]})
    assert _errors(result) == []


def test_partial_packages_allow_multiple_required_and_optional_packages() -> None:
    result = _result("challenge_review")
    result["partial_packages"] = {"PARENT": {"parent_elements": 1}, "CHILDREN": {"child_elements": 3}}
    assert _errors(result) == []


@pytest.mark.parametrize("report", [
    None,
    {},
    {"UNKNOWN": {"child_elements": 1}},
    {"SELECTED_CLAIM": {"element_id": 1}},
    {"CHILDREN": {}},
    {"CHILDREN": {"parent_elements": 1}},
    {"CHILDREN": {"child_elements": 1, "typo": 2}},
    {"CHILDREN": {"child_elements": 0}},
    {"CHILDREN": {"child_elements": -1}},
    {"CHILDREN": {"child_elements": 1.5}},
    {"CHILDREN": {"child_elements": True}},
    {"CHILDREN": {"child_elements": "1"}},
])
def test_invalid_partial_packages_are_rejected(report) -> None:
    result = _result("claim_review")
    result["partial_packages"] = report
    assert _errors(result)


def test_partial_package_must_belong_to_profile() -> None:
    result = _result("context_review")
    result["partial_packages"] = {"CHILDREN": {"child_elements": 2}}
    assert _errors(result)


def test_a_finding_carries_its_findings() -> None:
    result = _result("claim_review")
    result["passes"][0]["assessments"][0] = {
        "guideline_id": result["passes"][0]["assessments"][0]["guideline_id"],
        "code": "finding",
        "findings": [
            {"problem": "The claim joins two properties.", "why_it_matters": "Each needs its own support.", "repair": "Split it."},
            {"problem": "A second defect.", "why_it_matters": "It matters too.", "concerns": ["G0"]},
        ],
    }
    assert _errors(result) == []


def test_cannot_judge_names_the_package_and_its_state() -> None:
    result = _result("claim_review")
    first = result["passes"][0]["assessments"][0]
    first.update(code="cannot_judge", cannot_judge={"package": "INHERITED_CONTEXT", "state": "not_implemented"})
    assert _errors(result) == []


def test_a_failed_pass_and_an_incomplete_review_are_valid_with_some_assessments() -> None:
    result = _result("claim_review")
    result["status"] = "incomplete"
    result["passes"][1]["status"] = "failed"
    result["passes"][1]["reason"] = "The request timed out."
    del result["passes"][1]["assessments"][1:]
    assert _errors(result) == []


def test_a_partial_review_can_report_only_the_failed_pass() -> None:
    result = _result("claim_review")
    result.update(status="incomplete", passes=result["passes"][:1])
    result["passes"][0].update(status="failed", reason="Timeout", assessments=[])
    assert _errors(result) == []


@pytest.mark.parametrize("conflicting", [False, True], ids=["both-failed", "completed-and-failed"])
def test_incomplete_review_rejects_repeated_pass_ids(conflicting: bool) -> None:
    result = _result("claim_review")
    first, second, third, last = result["passes"]
    last.update(status="failed", reason="Timeout", assessments=[])
    result.update(status="incomplete", passes=[second, first, third, last])
    assert _errors(result) == []
    result["passes"][1] = _result("claim_review")["passes"][-1] if conflicting else copy.deepcopy(last)
    assert _errors(result)


def test_incomplete_review_rejects_a_failed_pass_from_another_profile() -> None:
    result = _result("claim_review")
    result.update(status="incomplete", passes=_result("evidence_review")["passes"])
    result["passes"][0].update(status="failed", reason="Timeout", assessments=[])
    assert _errors(result)


def test_single_pass_profiles_cannot_exchange_passes_with_the_same_null_id() -> None:
    result = _result("strategy_review")
    result["passes"] = _result("evidence_review")["passes"]
    assert _errors(result)


def test_a_review_not_performed_has_a_reason_and_no_passes() -> None:
    result = _result("evidence_review")
    result.update(status="not_performed", passes=[], reason="SELECTED_EVIDENCE was withheld.")
    assert _errors(result) == []


@pytest.mark.parametrize("status", ["incomplete", "not_performed"])
def test_profile_must_apply_even_when_review_did_not_complete(status: str) -> None:
    result = _result("claim_review")
    result["status"] = status
    if status == "incomplete":
        result["passes"][0].update(status="failed", reason="Timeout", assessments=[])
    else:
        result.update(passes=[], reason="SELECTED_CLAIM was withheld.")
    assert _errors(result) == []
    result["element_type"] = "GSN Solution"
    assert _errors(result)


def _edit(edit) -> dict[str, Any]:
    result = copy.deepcopy(_result("claim_review"))
    edit(result)
    return result


def _first_pass(result: dict[str, Any]) -> list[dict[str, Any]]:
    return result["passes"][0]["assessments"]


def _swap_in_other_pass(result: dict[str, Any]) -> None:
    _first_pass(result)[0]["guideline_id"] = result["passes"][1]["assessments"][0]["guideline_id"]


@pytest.mark.parametrize(
    "edit",
    [
        lambda r: r["passes"].append(r["passes"][0]),
        lambda r: r.update(passes=r["passes"][:1]),
        lambda r: r.update(passes=r["passes"][:1] * len(r["passes"])),
        lambda r: r.update(passes=_result("evidence_review")["passes"]),
        lambda r: r.update(element_type="GSN Solution"),
        lambda r: _first_pass(r).pop(),
        lambda r: _first_pass(r).append(dict(_first_pass(r)[0])),
        lambda r: _first_pass(r).__setitem__(-1, dict(_first_pass(r)[0])),
        _swap_in_other_pass,
        lambda r: _first_pass(r)[0].update(guideline_id="ZZ.1"),
        lambda r: _first_pass(r)[0].update(code="looks_fine"),
        lambda r: _first_pass(r)[0].update(code="finding"),
        lambda r: _first_pass(r)[0].update(findings=[{"problem": "x", "why_it_matters": "y"}]),
        lambda r: _first_pass(r)[0].update(code="finding", findings=[{"problem": "x"}]),
        lambda r: _first_pass(r)[0].update(code="cannot_judge"),
        lambda r: _first_pass(r)[0].update(code="cannot_judge", cannot_judge={"package": "NOPE", "state": "empty"}),
        lambda r: r["passes"][0].update(status="failed"),
        lambda r: r["passes"][0].update(status="failed", reason="cut off"),
        lambda r: r["passes"][0].update(pass_id="no_such_pass"),
        lambda r: r.update(status="incomplete"),
        lambda r: r.update(status="not_performed", reason="withheld"),
        lambda r: r.update(sccg_version="0.0.1"),
        lambda r: r.update(element_type="GSN Hexagon"),
    ],
    ids=[
        "extra-claim-pass",
        "only-one-claim-pass",
        "repeated-claim-pass",
        "evidence-passes-for-claim",
        "claim-review-of-solution",
        "guideline-missing",
        "guideline-twice-extra",
        "guideline-twice-replacing-one",
        "guideline-of-another-pass",
        "unknown-guideline",
        "unknown-code",
        "finding-without-findings",
        "findings-without-finding",
        "finding-without-why",
        "cannot-judge-without-package",
        "cannot-judge-unknown-package",
        "failed-pass-without-reason",
        "complete-review-with-failed-pass",
        "unknown-pass",
        "incomplete-review-without-failed-pass",
        "not-performed-with-passes",
        "another-version",
        "unknown-element-type",
    ],
)
def test_a_wrong_result_is_rejected(edit) -> None:
    assert _errors(_edit(edit)), "the schema accepted it"


def test_the_result_vocabulary_cannot_drift_from_the_schema(repo: Repo) -> None:
    repo.replace("content/tool_support/review_profiles.yaml", "  - id: cannot_judge\n", "  - id: unsure\n")
    repo.build()
    result = repo.validate()
    assert result.returncode != 0
    assert "review_result.assessment_codes must be exactly" in result.stderr
