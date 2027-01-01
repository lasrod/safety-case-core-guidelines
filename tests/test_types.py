"""Typed data packages: the catalogue's field_types and item_types, and the payload schema built from them.

A tool checks what it sends against dist/data_package_payloads.schema.json.
These tests show that the schema rejects what the types forbid, and that the
validator rejects a catalogue whose types do not resolve.
"""
from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft7Validator

from conftest import ROOT
from sccg_common import load_content_model, payload_schema
from validate import _validate_tool_contract

PAYLOADS = json.loads((ROOT / "dist" / "data_package_payloads.schema.json").read_text(encoding="utf-8"))
MODEL = load_content_model()


def errors_for(package: str, content: Any) -> list[str]:
    validator = Draft7Validator({**PAYLOADS, "$ref": f"#/definitions/{package}"})
    return [error.message for error in validator.iter_errors(content)]


def element(element_id: str) -> dict[str, Any]:
    return {"element_id": element_id, "element_type": "GSN Goal", "text": f"{element_id} holds."}


def test_published_schema_is_built_from_the_catalogue() -> None:
    assert PAYLOADS["definitions"] == payload_schema(MODEL)["definitions"]
    Draft7Validator.check_schema(PAYLOADS)


def test_every_package_and_item_type_has_a_definition() -> None:
    names = {package["id"] for package in MODEL["data_packages"]} | {item["id"] for item in MODEL["item_types"]}
    assert names == set(PAYLOADS["definitions"])


GOOD_PARENT = {"parent_elements": [{**element("G1"), "relationship_type": "supported_by", "module": "system"}]}


@pytest.mark.parametrize(
    "package, content, problem",
    [
        ("PARENT", {}, "'parent_elements' is a required property"),
        ("PARENT", {"parent_elements": [element("G1")]}, "'relationship_type' is a required property"),
        ("PARENT", {"parent_elements": [{**element("G1"), "relationship_type": 3}]}, "3 is not of type 'string'"),
        (
            "PARENT",
            {"parent_elements": [{**element(f"G{i}"), "relationship_type": "supported_by"} for i in range(21)]},
            "is too long",
        ),
        (
            "INHERITED_CONTEXT",
            {"ancestor_context": [{**element("C1"), "distance": 0, "through": ["G1"]}], "ancestor_assumptions": []},
            "0 is less than the minimum of 1",
        ),
        (
            "INHERITED_CONTEXT",
            {"ancestor_context": [{**element("C1"), "distance": 1, "through": "G1"}], "ancestor_assumptions": []},
            "'G1' is not of type 'array'",
        ),
        ("STRATEGY", {"strategy_elements": [element("S1")]}, "'strategy_context' is a required property"),
        ("SELECTED_CLAIM", {**element("G1"), "undeveloped": "yes"}, "'yes' is not of type 'boolean'"),
        ("CHANGE_HISTORY", {"baseline": "v3"}, "'v3' is not of type 'object'"),
        ("PROJECT_GLOSSARY", {"terms": [{"term": "ODD"}]}, "'definition' is a required property"),
    ],
)
def test_the_schema_rejects_what_the_types_forbid(package: str, content: Any, problem: str) -> None:
    errors = errors_for(package, content)
    assert any(problem in error for error in errors), errors


def test_a_tool_may_add_fields_of_its_own() -> None:
    content = copy.deepcopy(GOOD_PARENT)
    content["parent_elements"][0]["defeated"] = True
    content["tool_note"] = "kept for the tool"
    assert errors_for("PARENT", content) == []


def _edited(edit) -> list[str]:
    model = copy.deepcopy(MODEL)
    edit(model)
    return _validate_tool_contract(model)


def _package(model: dict[str, Any], package_id: str) -> dict[str, Any]:
    return next(package for package in model["data_packages"] if package["id"] == package_id)


def _item(model: dict[str, Any], item_id: str) -> dict[str, Any]:
    return next(item for item in model["item_types"] if item["id"] == item_id)


def test_the_released_types_validate() -> None:
    assert _validate_tool_contract(copy.deepcopy(MODEL)) == []


@pytest.mark.parametrize(
    "edit, problem",
    [
        (lambda m: _package(m, "PARENT")["field_types"].pop("parent_elements"), "has no field_types entry"),
        (lambda m: _package(m, "PARENT")["field_types"].update(parents="list of element"), "field_types names 'parents'"),
        (
            lambda m: _package(m, "PARENT")["field_types"].update(parent_elements="list of parent"),
            "item type 'parent' is not defined",
        ),
        (
            lambda m: _package(m, "USER_REVIEW_INTENT").setdefault("max_items", {}).update(review_intent=5),
            "which is not a list",
        ),
        (lambda m: _item(m, "element").update(extends="parent_element"), "extends itself"),
        (
            lambda m: _item(m, "parent_element")["fields"].update(
                text={"type": "string", "required": True, "meaning": "Again."}
            ),
            "is already a field of 'element'",
        ),
        (
            lambda m: m["item_types"].append(
                {"id": "orphan", "description": "Unused.", "fields": {"x": {"type": "string", "required": True, "meaning": "X."}}}
            ),
            "no package field or item type uses it",
        ),
    ],
)
def test_the_validator_rejects_types_that_do_not_resolve(edit, problem: str) -> None:
    errors = _edited(edit)
    assert any(problem in error for error in errors), errors


@pytest.mark.parametrize("invalid", [
    {"other_evidence_ids": ["E1", "E2", "E3", "E4", "E5"]},
    {"other_evidence_ids": ["E1", "E1"]},
    {"other_evidence_ids": [""]},
    {"other_evidence_ids": [], "other_evidence_omitted": 0},
    {"other_evidence_omitted": 2},
])
def test_direct_evidence_limits_and_counts(invalid):
    target = dict(element("G"), via=["E"])
    assert not errors_for("support_node", dict(target, other_evidence_ids=[], other_evidence_omitted=1))
    assert errors_for("support_node", dict(target, **invalid))


def test_sibling_limit_and_required_fields():
    row = {"strategy_id": "S", "element_id": "G", "text": "A claim."}
    assert errors_for("SIBLING_CLAIMS", {"siblings": [dict(row, element_id=str(i)) for i in range(7)]})
    for key in row:
        assert errors_for("sibling_claim", {k: v for k, v in row.items() if k != key})


def test_item_limits_require_a_list():
    errors = _edited(lambda m: _item(m, "element")["fields"]["text"].update(max_items=4))
    assert any("which is not a list" in error for error in errors)


def test_intermediates_do_not_carry_target_inventories():
    step = dict(element("S"), element_type="GSN Strategy", via=["E"])
    packet = {"supported_claims": [], "intermediates": [step], "unresolved_references": []}
    assert not errors_for("SUPPORTED_CLAIMS", packet)
    step["other_evidence_ids"] = []
    assert errors_for("SUPPORTED_CLAIMS", packet)


@pytest.mark.parametrize("kind", ["", "ModuleRef", "GSN ChoiCe", None])
def test_unpublished_element_types_are_rejected(kind):
    assert errors_for("CHILDREN", {"child_elements": [dict(element("X"), element_type=kind)]})


def test_only_other_requires_the_original_type():
    other = dict(element("X"), element_type="Other")
    assert not errors_for("element", dict(other, source_type="Vendor.Group"))
    assert errors_for("element", other)
    assert errors_for("element", dict(other, source_type="  "))
    for kind in ("Unknown", "GSN Choice", "GSN Goal"):
        assert errors_for("element", dict(other, element_type=kind, source_type="Vendor.Group"))


def test_selected_packages_accept_exactly_the_types_of_their_role():
    for package in MODEL["data_packages"]:
        if package["role"] != "selected_element":
            continue
        definition = PAYLOADS["definitions"][package["id"]]
        allowed = definition["properties"]["element_type"]["enum"]
        assert set(allowed) == {
            entry["element"] for entry in MODEL["element_types"]
            if entry.get("element_role") == package["element_role"]
        }
    assert errors_for("SELECTED_CLAIM", dict(element("S"), element_type="GSN Strategy"))


@pytest.mark.parametrize("kind", ["GSN Choice", "GSN Module Reference", "GSN Contract Reference", "Unknown", "Other"])
def test_supporting_types_cannot_become_claims_strategies_or_evidence(kind):
    item = dict(element("X"), element_type=kind)
    if kind == "Other":
        item["source_type"] = "Vendor.Group"
    assert not errors_for("CHILDREN", {"child_elements": [item]})
    assert not errors_for("EVIDENCE_PATH", {"path_elements": [item], "evidence_items": []})
    assert errors_for("EVIDENCE_PATH", {"path_elements": [], "evidence_items": [item]})
    assert errors_for("STRATEGY", {"strategy_elements": [dict(item, strategy_context=[])]})
    assert errors_for("SELECTED_CLAIM", item)
    assert errors_for("EVIDENCE_ITEM", item)
    assert errors_for("SUPPORTED_CLAIMS", {
        "supported_claims": [dict(item, via=["E"])], "intermediates": [], "unresolved_references": [],
    })


def _finding(**extra):
    return {"prior_findings": [{"guideline_ids": ["EV.4"], "status": "open", "problem": "No section.", **extra}]}


def test_a_prior_finding_can_say_the_type_it_was_filed_on() -> None:
    assert not errors_for("CHANGE_HISTORY", _finding())
    assert not errors_for("CHANGE_HISTORY", _finding(element_type="GSN Solution"))
    assert not errors_for("CHANGE_HISTORY", _finding(element_type="Other", source_type="Note"))
    assert errors_for("CHANGE_HISTORY", _finding(element_type="Other"))
    assert errors_for("CHANGE_HISTORY", _finding(element_type="Solution"))
    assert errors_for("CHANGE_HISTORY", _finding(source_type="Note"))


def test_challenge_rows_are_typed() -> None:
    row = {"element_id": "H", "element_type": "GSN Solution", "text": "Failed runs."}
    ends = {"relationship_type": "supported_by", "from_id": "G", "to_id": "Sn"}
    assert not errors_for("CHALLENGES", {"challenges": []})
    assert not errors_for("CHALLENGES", {"challenges": [{**row, "resolution": "open", "relationship": ends}]})
    assert not errors_for("CHALLENGES", {"challenges": [{**row, "recorded_on": "AG", "relationship": ends}]})
    assert errors_for("CHALLENGES", {"challenges": [{**row, "resolution": "defeated"}]})
    assert errors_for("CHALLENGES", {"challenges": [{**row, "relationship": {"from_id": "G"}}]})
    assert errors_for("CHALLENGES", {"challenges": [row] * 21})
