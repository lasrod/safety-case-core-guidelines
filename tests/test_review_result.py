"""dist/review_result.schema.json: what a review returns, generated from the catalogue."""
from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft7Validator

from conftest import ROOT, Repo
from sccg_common import compact_json_text, review_passes_of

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
        "package_availability": {
            name: {"state": "available"} for name in profile["required_data"] + profile["optional_data"]
        },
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
    result["element_id"] = "G0"
    result["package_availability"][packet["package"]] = {"state": "partial", "omitted": packet["omitted"]}
    assert _errors(result) == []


def test_partial_packages_allow_multiple_required_and_optional_packages() -> None:
    result = _result("challenge_review")
    result["package_availability"].update(
        PARENT={"state": "partial", "omitted": {"parent_elements": 1}},
        CHILDREN={"state": "partial", "omitted": {"child_elements": 3}},
    )
    assert _errors(result) == []


@pytest.mark.parametrize("report", [
    {"CHILDREN": None},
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
    for name, counts in report.items():
        result["package_availability"][name] = {"state": "partial", "omitted": counts}
    assert _errors(result)


def test_partial_package_must_belong_to_profile() -> None:
    result = _result("context_review")
    result["package_availability"]["CHILDREN"] = {"state": "partial", "omitted": {"child_elements": 2}}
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


@pytest.mark.parametrize("profile_id", sorted(PROFILES))
def test_performed_review_requires_exact_profile_packages(profile_id):
    result = _result(profile_id)
    packages = result["package_availability"]
    for name in list(packages):
        entry = packages.pop(name)
        assert _errors(result), name
        packages[name] = entry
    result.pop("package_availability")
    assert _errors(result)


@pytest.mark.parametrize("profile_id", sorted(PROFILES))
@pytest.mark.parametrize("state", ["empty", "withheld", "not_implemented"])
def test_unavailable_subject_requires_not_performed(profile_id, state):
    result = _result(profile_id)
    packages = result["package_availability"]
    selected = next(name for name in packages if name.startswith("SELECTED_"))
    packages[selected]["state"] = state
    assert _errors(result)
    result["status"] = "incomplete"
    result["passes"][0].update(status="failed", reason="Timeout", assessments=[])
    assert _errors(result)
    result.update(status="not_performed", reason="No subject", package_availability={selected: packages[selected]})
    assert _errors(result)  # passes still present
    result["passes"] = []
    assert _errors(result) == []
    result["package_availability"][selected]["state"] = "available"
    assert _errors(result)


@pytest.mark.parametrize("profile_id", sorted(PROFILES))
def test_blocker_must_be_supporting_package_of_profile(profile_id):
    result = _result(profile_id)
    packages = result["package_availability"]
    selected = next(name for name in packages if name.startswith("SELECTED_"))
    foreign = next(p["id"] for p in CATALOGUE["data_packages"] if p["role"] == "supporting" and p["id"] not in packages)
    supporting = next(name for name in packages if name != selected)
    packages[supporting]["state"] = "withheld"
    blocker = {"package": supporting, "reason": "The scope is withheld."}
    _first_pass(result)[0].update(code="cannot_judge", cannot_judge=blocker)
    assert _errors(result) == []
    for name in [selected, foreign, "SELECTED_EVIDENCE", "UNKNOWN"]:
        blocker["package"] = name
        assert _errors(result)
    packages[foreign] = {"state": "withheld"}
    blocker["package"] = supporting
    assert _errors(result)


def test_incomplete_review_still_checks_package_scope_on_retained_assessments():
    result = _result("claim_review")
    result.update(status="incomplete", passes=result["passes"][:1])
    first = _first_pass(result)[0]
    result["passes"][0].update(status="failed", reason="Timeout", assessments=[first])
    first.update(code="cannot_judge", cannot_judge={"package": "PARENT", "reason": "Scope unclear."})
    assert _errors(result) == []
    first["cannot_judge"]["package"] = "SELECTED_CLAIM"
    assert _errors(result)
    first["cannot_judge"]["package"] = "PARENT"
    del result["package_availability"]["PROJECT_GLOSSARY"]
    assert _errors(result)


def test_available_path_can_still_end_at_unavailable_citation():
    result = _result("claim_review")
    result["package_availability"]["PROJECT_GLOSSARY"] = {"state": "not_implemented"}
    ev1 = next(a for p in result["passes"] for a in p["assessments"] if a["guideline_id"] == "EV.1")
    ev1.update(code="cannot_judge", cannot_judge={"package": "EVIDENCE_PATH", "reason": "G99 is inaccessible."})
    assert _errors(result) == []


@pytest.mark.parametrize("entry", [
    {}, {"state": "unknown"}, {"state": "partial"},
    *[{"state": state, "omitted": {"path_elements": 3}}
      for state in ("available", "withheld", "not_implemented", "empty")],
])
def test_state_and_counts_must_agree(entry):
    result = _result("claim_review")
    result["package_availability"]["EVIDENCE_PATH"] = entry
    assert _errors(result)


@pytest.mark.parametrize("terms", [[], [{"term": "FCR", "definition": "Fault containment region"}]])
def test_partial_glossary_with_unsearched_terms(terms):
    # Forge skips two long candidates. The required list can still be empty.
    payloads = json.loads((ROOT / "dist/data_package_payloads.schema.json").read_text(encoding="utf-8"))
    glossary = Draft7Validator({**payloads, "$ref": "#/definitions/PROJECT_GLOSSARY"})
    glossary.validate({"terms": terms})
    assert not glossary.is_valid({})

    result = _result("claim_review")
    result["package_availability"]["PROJECT_GLOSSARY"] = {"state": "partial", "omitted": {"terms": 2}}
    cl5 = next(a for p in result["passes"] for a in p["assessments"] if a["guideline_id"] == "CL.5")
    cl5.update(code="cannot_judge", cannot_judge={
        "package": "PROJECT_GLOSSARY", "reason": "An unsearched term may define the disputed wording."
    })
    assert _errors(result) == []


@pytest.mark.parametrize("package, counts", [
    ("STANDARD_LINKS", {"linked_requirements": 1}),
    ("CHANGE_HISTORY", {"prior_findings": 2, "review_comments": 1, "proposal_history": 3}),
])
def test_unbounded_supporting_lists_allow_omissions(package, counts):
    result = _result("claim_review")
    result["package_availability"][package] = {"state": "partial", "omitted": counts}
    assert _errors(result) == []


@pytest.mark.parametrize("package, entry", [
    ("PROJECT_GLOSSARY", {"state": "partial"}),
    ("PROJECT_GLOSSARY", {"state": "partial", "omitted": {}}),
    ("PROJECT_GLOSSARY", {"state": "partial", "omitted": {"terms": 0}}),
    ("PROJECT_GLOSSARY", {"state": "partial", "omitted": {"other": 1}}),
    ("EVIDENCE_ITEM", {"state": "partial", "omitted": {"location": 1}}),
    ("CHANGE_HISTORY", {"state": "partial", "omitted": {"baseline": 1}}),
    ("SELECTED_CLAIM", {"state": "partial", "omitted": {"tags": 1}}),
    *[("PROJECT_GLOSSARY", {"state": state, "omitted": {"terms": 1}})
      for state in ("available", "empty", "withheld", "not_implemented")],
])
def test_omissions_require_partial_state_and_known_supporting_lists(package, entry):
    result = _result("evidence_review" if package == "EVIDENCE_ITEM" else "claim_review")
    assert _errors(result) == []
    result["package_availability"][package] = entry
    assert _errors(result)


def test_one_source_of_availability_for_multiple_assessments():
    result = _result("claim_review")
    result["package_availability"]["EVIDENCE_PATH"] = {"state": "partial", "omitted": {"path_elements": 3}}
    for assessment in _first_pass(result)[:2]:
        assessment.update(code="cannot_judge", cannot_judge={"package": "EVIDENCE_PATH", "reason": "Need all branches."})
    assert _errors(result) == []
    blocker = _first_pass(result)[0]["cannot_judge"]
    blocker["state"] = "withheld"
    assert _errors(result)
    del blocker["state"]
    result["partial_packages"] = {"EVIDENCE_PATH": {"path_elements": 3}}
    assert _errors(result)
    del result["partial_packages"]
    for reason in ("", "  "):
        blocker["reason"] = reason
        assert _errors(result)
    del blocker["reason"]
    assert _errors(result)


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
    result["package_availability"] = {"SELECTED_EVIDENCE": {"state": "withheld"}}
    assert _errors(result) == []
    missing = result["package_availability"].pop("SELECTED_EVIDENCE")
    assert _errors(result)
    result["package_availability"]["SELECTED_EVIDENCE"] = missing
    del result["reason"]
    assert _errors(result)


@pytest.mark.parametrize("status", ["incomplete", "not_performed"])
def test_profile_must_apply_even_when_review_did_not_complete(status: str) -> None:
    result = _result("claim_review")
    result["status"] = status
    if status == "incomplete":
        result["passes"][0].update(status="failed", reason="Timeout", assessments=[])
    else:
        result.update(passes=[], reason="SELECTED_CLAIM was withheld.")
        result["package_availability"] = {"SELECTED_CLAIM": {"state": "withheld"}}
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


def test_evidence_review_requires_supported_claims_and_rejects_downward_path():
    profile = PROFILES["evidence_review"]
    assert "SUPPORTED_CLAIMS" in profile["required_data"]
    result = _result("evidence_review")
    packages = result["package_availability"]
    packages["SUPPORTED_CLAIMS"] = {"state": "partial", "omitted": {"supported_claims": 2}}
    lf2 = next(a for p in result["passes"] for a in p["assessments"] if a["guideline_id"] == "LF.2")
    lf2.update(code="cannot_judge", cannot_judge={"package": "SUPPORTED_CLAIMS", "reason": "Two claims omitted."})
    assert _errors(result) == []
    lf2["cannot_judge"]["package"] = "EVIDENCE_PATH"
    assert _errors(result)
    lf2["cannot_judge"]["package"] = "SUPPORTED_CLAIMS"
    packages["EVIDENCE_PATH"] = {"state": "empty"}
    assert _errors(result)


def test_challenge_review_records_inherited_scope_even_when_unavailable():
    profile = PROFILES["challenge_review"]
    assert "INHERITED_CONTEXT" in profile["required_data"]
    assert "DIRECT_CONTEXT" in profile["optional_data"]
    result = _result("challenge_review")
    packages = result["package_availability"]
    packages["INHERITED_CONTEXT"] = {"state": "withheld"}
    su11 = next(a for a in _first_pass(result) if a["guideline_id"] == "SU.11")
    su11.update(code="cannot_judge", cannot_judge={
        "package": "INHERITED_CONTEXT", "reason": "The challenged operating restriction was withheld."
    })
    assert _errors(result) == []
    packages["INHERITED_CONTEXT"] = {"state": "partial", "omitted": {"ancestor_assumptions": 1}}
    assert _errors(result) == []
    del packages["INHERITED_CONTEXT"]
    assert _errors(result)


@pytest.mark.parametrize("unavailable", ["DIRECT_CONTEXT", "INHERITED_CONTEXT"])
@pytest.mark.parametrize("state", ["withheld", "not_implemented"])
def test_challenge_context_availability_is_independent(unavailable, state):
    result = _result("challenge_review")
    result["package_availability"][unavailable] = {"state": state}
    assert _errors(result) == []


@pytest.mark.parametrize("profile_id", sorted(PROFILES))
def test_retained_assessments_are_unique_by_guideline(profile_id):
    for index, (_, ids) in enumerate(review_passes_of(PROFILES[profile_id])):
        result = _result(profile_id)
        result["status"] = "incomplete"
        entry = result["passes"][index]
        entry.update(status="failed", reason="Timeout")
        first, *rest = entry["assessments"]
        finding = dict(first, code="finding", findings=[
            {"problem": "Missing scope", "why_it_matters": "The boundary is unclear."},
            {"problem": "Missing units", "why_it_matters": "The value is ambiguous."},
        ])
        entry["assessments"] = [finding]
        assert _errors(result) == []
        if len(ids) > 1:
            entry["assessments"] = rest[::-1]
            assert _errors(result) == []
            # Stay within maxItems and separate duplicates wherever possible.
            for duplicate in (first, finding):
                entry["assessments"] = [first, *rest[:-1], duplicate]
                assert _errors(result), (profile_id, entry["pass_id"], duplicate)


@pytest.mark.parametrize("profile,package,field", [
    ("claim_review", "SIBLING_CLAIMS", "siblings"),
    ("evidence_review", "SUPPORTED_CLAIMS", "other_evidence_ids"),
])
def test_review_records_packet_cuts(profile, package, field):
    result = _result(profile)
    states = result["package_availability"]
    states.pop(package)
    assert _errors(result)
    states[package] = {"state": "not_implemented"}
    assert not _errors(result)
    states[package] = {"state": "partial", "omitted": {field: 2}}
    assert not _errors(result)
    states[package]["omitted"][field] = 0
    assert _errors(result)


@pytest.mark.parametrize("guideline", ["LF.5", "LF.7"])
def test_retained_claim_assessment_must_follow_current_pass(guideline):
    result = _result("claim_review")
    result["status"] = "incomplete"
    result["passes"] = [{
        "profile_id": "claim_review", "pass_id": "sufficiency", "status": "failed",
        "reason": "Timeout", "assessments": [{"guideline_id": guideline, "code": "no_finding"}],
    }]
    assert not _errors(result)
    result["passes"][0]["pass_id"] = "reasoning"
    assert _errors(result)


@pytest.mark.parametrize(("profile", "element_type"), [
    ("claim_review", "GSN Goal"),
    ("claim_review", "CAE Claim"),
    ("strategy_review", "GSN Strategy"),
    ("strategy_review", "CAE Argument"),
])
def test_ar2_finding_belongs_to_one_pass(profile, element_type):
    result = _result(profile)
    result["element_type"] = element_type
    [(owner, assessment)] = [
        (p, a) for p in result["passes"] for a in p["assessments"]
        if a["guideline_id"] == "AR.2"
    ]
    assessment.update(code="finding", findings=[{
        "problem": "The hazard selection rule is missing.",
        "why_it_matters": "The reviewer cannot tell why these hazards cover the claim.",
    }])
    assert not _errors(result)
    if profile == "claim_review":
        assert owner["pass_id"] == "structure"
        owner["assessments"].remove(assessment)
        assert _errors(result)  # A complete 0.15.0 pass now lacks one assessment.
        for other in result["passes"]:
            if other is not owner:
                partial = dict(other, status="failed", reason="Timeout", assessments=[])
                incomplete = dict(result, status="incomplete", passes=[partial])
                assert not _errors(incomplete)
                partial["assessments"].append(assessment)
                assert _errors(incomplete)


def test_only_types_with_a_role_can_be_reviewed():
    assert "selectable_elements" not in CATALOGUE
    selectable = {t["element"] for t in CATALOGUE["element_types"] if "element_role" in t}
    assert selectable == {name for profile in PROFILES.values() for name in profile["applies_to"]}
    assert selectable == set(SCHEMA["properties"]["element_type"]["enum"])
    assert selectable == {name for rule in CATALOGUE["authoring_guidance"]["element_rules"] for name in rule["elements"]}
    result = _result("claim_review")
    for kind in ("Unknown", "Other", "GSN Choice", "GSN Module Reference", "GSN Contract Reference"):
        assert kind not in selectable
        assert _errors(dict(result, element_type=kind))


def test_compact_json_keeps_the_data_and_wraps_what_is_too_long() -> None:
    data = {"b": [], "a": {"é": [1, "x, y: {z}", None, True]}, "long": ["word" * 5] * 20}
    text = compact_json_text(data, width=60)
    assert json.loads(text) == data
    assert '"a": {"é": [1, "x, y: {z}", null, true]}' in text
    assert max(map(len, text.splitlines())) <= 60
    assert json.loads(compact_json_text(SCHEMA)) == SCHEMA


def test_only_an_evidence_review_uses_the_details_of_a_document():
    """Nothing says which document to describe for an element that rests on several (#143)."""
    using = [p["id"] for p in CATALOGUE["review_profiles"] if "EVIDENCE_ITEM" in p["required_data"] + p["optional_data"]]
    assert using == ["evidence_review"]
    for profile_id in ("claim_review", "justification_review"):
        result = _result(profile_id)
        result["package_availability"]["EVIDENCE_ITEM"] = {"state": "not_implemented"}
        assert _errors(result)
        result = _result(profile_id)
        _first_pass(result)[0].update(code="cannot_judge", cannot_judge={"package": "EVIDENCE_ITEM", "reason": "No date."})
        assert _errors(result)
