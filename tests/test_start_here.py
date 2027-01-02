"""The start page is the first thing an integrator copies, so its example has to validate."""
import json
import re

from jsonschema import Draft7Validator

from oracle import Case
from sccg_common import DIST, ROOT, load_json

PAGE = (ROOT / "docs/start-here.md").read_text(encoding="utf-8")
CATALOGUE = load_json(DIST / "sccg.full.json")
SENT, STORED, NEIGHBOURS = (json.loads(block) for block in re.findall(r"```json\n(.*?)```", PAGE, re.DOTALL))
BUILD_CODE, CHECK_CODE = re.findall(r"```python\n(.*?)```", PAGE, re.DOTALL)


def _run(code, monkeypatch):
    monkeypatch.chdir(DIST)
    names = {}
    exec(code, names)
    return names


def test_the_example_packet_and_result_are_valid():
    payloads = load_json(DIST / "data_package_payloads.schema.json")
    for package, content in SENT.items():
        schema = {"$ref": f"#/definitions/{package}", "definitions": payloads["definitions"]}
        assert not list(Draft7Validator(schema).iter_errors(content))
    result = {**STORED, "sccg_version": CATALOGUE["sccg_version"]}
    assert not list(Draft7Validator(load_json(DIST / "review_result.schema.json")).iter_errors(result))
    supplied = [name for name, entry in STORED["package_availability"].items() if entry["state"] == "available"]
    assert supplied == list(SENT)


def test_the_levels_name_every_package_a_profile_uses_once():
    levels = PAGE.split("| Level | Add |")[1].split("\n\n")[0]
    named = re.findall(r"`([A-Z_]+)`", levels)
    used = {name for p in CATALOGUE["review_profiles"] for name in p["required_data"] + p["optional_data"]}
    assert sorted(named) == sorted(name for name in used if not name.startswith("SELECTED_"))


def test_the_page_describes_the_passes_as_they_are():
    split = {p["id"]: p for p in CATALOGUE["review_profiles"] if p.get("review_passes")}
    assert list(split) == ["claim_review"]
    assert len(split["claim_review"]["guideline_ids"]) == 36 and len(split["claim_review"]["review_passes"]) == 4


def test_the_validation_code_works(monkeypatch):
    """The code an integrator copies accepts the page's own examples and rejects a broken one."""
    names = _run(CHECK_CODE, monkeypatch)
    for package, content in [*SENT.items(), *NEIGHBOURS.items()]:
        assert names["package_errors"](package, content) == []
    assert len(names["package_errors"]("SELECTED_ASSUMPTION", {"element_id": "A1"})) == 2
    result = {**STORED, "sccg_version": CATALOGUE["sccg_version"]}
    assert names["result_errors"](result) == []
    assert names["result_errors"]({**result, "passes": []})


def test_the_schemas_accept_what_the_page_says_they_accept(monkeypatch):
    names = _run(CHECK_CODE, monkeypatch)
    result = {**STORED, "sccg_version": CATALOGUE["sccg_version"]}
    unsent = {**result["package_availability"], "PARENT": {"state": "available"}}
    assert names["result_errors"]({**result, "element_id": "A2"}) == []
    assert names["result_errors"]({**result, "package_availability": unsent}) == []
    wrong = {"parent_elements": [{**NEIGHBOURS["PARENT"]["parent_elements"][0], "element_id": "G1"}]}
    assert names["package_errors"]("PARENT", wrong) == []


def test_the_request_code_builds_what_the_page_says(monkeypatch):
    build = _run(BUILD_CODE, monkeypatch)["build_requests"]
    (request,) = build("GSN Assumption", SENT)
    assert request["package_availability"] == STORED["package_availability"]
    assert "pass_instruction" not in request
    assert (request["profile_id"], request["pass_id"]) == ("assumption_review", None)
    assert [g["id"] for g in request["guidelines"]] == [
        each["guideline_id"] for each in STORED["passes"][0]["assessments"]
    ]

    claim = next(p for p in CATALOGUE["review_profiles"] if p["id"] == "claim_review")
    requests = build("GSN Goal", NEIGHBOURS)
    for request, part in zip(requests, claim["review_passes"], strict=True):
        assert [g["id"] for g in request["guidelines"]] == part["guideline_ids"]
        assert part["question"] in request["pass_instruction"] and "{" not in request["pass_instruction"]
        assert request["packages"] == NEIGHBOURS
        assert (request["profile_id"], request["pass_id"]) == ("claim_review", part["id"])
        assert {row["id"] for row in request["data_rationale"]} == set(NEIGHBOURS)
        json.dumps(request)
    empty = build("GSN Goal", {**NEIGHBOURS, "CHILDREN": {"child_elements": [], "relationship_types": []}})
    assert empty[0]["package_availability"]["CHILDREN"] == {"state": "empty"}
    for profile in CATALOGUE["review_profiles"]:
        for element_type in profile["applies_to"]:
            assert build(element_type, {})


def test_the_page_names_the_current_schema_major():
    assert f"which is {CATALOGUE['schema_version'].split('.')[0]} for the code on this page" in PAGE


def test_a_claim_review_is_one_result_with_four_passes(monkeypatch):
    """The replies, put together as the page says, are a valid result."""
    requests = _run(BUILD_CODE, monkeypatch)["build_requests"]("GSN Goal", NEIGHBOURS)
    passes = [
        {
            "profile_id": request["profile_id"],
            "pass_id": request["pass_id"],
            "status": "completed",
            "assessments": [{"guideline_id": g["id"], "code": "no_finding"} for g in request["guidelines"]],
        }
        for request in requests
    ]
    result = {
        "sccg_version": CATALOGUE["sccg_version"],
        "profile_id": "claim_review",
        "element_id": "G2",
        "element_type": "GSN Goal",
        "status": "complete",
        "package_availability": requests[0]["package_availability"],
        "passes": passes,
    }
    assert _run(CHECK_CODE, monkeypatch)["result_errors"](result) == []


def test_the_neighbours_are_what_the_packages_mean():
    """The drawn argument, built by the oracle, gives the packages the page shows."""
    kinds = {"G": "Goal", "S": "Strategy", "Sn": "Solution", "C": "Context", "A": "Assumption"}
    drawing = re.search(r"```text\n(.*?)```", PAGE, re.DOTALL)[1]
    rows = re.findall(r"(([A-Z][a-z]?)\d) +(?:(?:Context|Assumption): )?(.+)", drawing)
    nodes = [
        {"id": name, "type": f"GSN {kinds[kind]}", "text": text[0].upper() + text[1:]} for name, kind, text in rows
    ]
    links = [("G1", "S1"), ("S1", "G2"), ("G2", "Sn1"), ("G2", "C1"), ("G2", "A1")]
    case = Case.load(
        {
            "nodes": nodes,
            "links": [
                {"from": a, "to": b, "type": "in_context_of" if b in ("C1", "A1") else "supported_by"}
                for a, b in links
            ],
        },
        CATALOGUE,
    )
    assert NEIGHBOURS == {name: case.payload("G2", name) for name in NEIGHBOURS}
