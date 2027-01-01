"""The conformance fixtures: well formed, consistent with the catalogue, and complete.

conformance/ states what a tool implementing SCCG's pre-checks and structural
packages must find in a set of small and large arguments. These tests make
sure each fixture is valid, that a literal reading of the catalogue (oracle.py)
agrees with every expectation it states, that every pre-check and profile is
covered, and that the same holds for cases far larger than those committed.
"""
from __future__ import annotations

import importlib.util
import json
import time
from typing import Any

import pytest
from jsonschema import Draft7Validator

from conftest import ROOT
from oracle import Case, Gap

CONFORMANCE = ROOT / "conformance"
CATALOGUE = json.loads((ROOT / "dist" / "sccg.full.json").read_text(encoding="utf-8"))
FILES = sorted((CONFORMANCE / "cases").glob("*.json")) + sorted((CONFORMANCE / "generated").glob("*.json"))
FIXTURES = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in FILES}
PRECHECK_IDS = [precheck["id"] for precheck in CATALOGUE["prechecks"]]
RELATED = {check["id"]: set(check["related_guideline_ids"]) for check in CATALOGUE["prechecks"]}
REVIEWABLE = {
    element: set(profile["guideline_ids"])
    for profile in CATALOGUE["review_profiles"]
    for element in profile["applies_to"]
}
PACKAGE_IDS = {package["id"] for package in CATALOGUE["data_packages"]}
# The packages a review of each element type is sent: its profile's required and optional data.
SENT_FOR = {
    element: set(profile["required_data"]) | set(profile.get("optional_data", []))
    for profile in CATALOGUE["review_profiles"]
    for element in profile["applies_to"]
}


def _generator():
    spec = importlib.util.spec_from_file_location("sccg_conformance_generate", CONFORMANCE / "generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _key(entry: dict[str, Any]) -> tuple:
    return (entry["check"], entry["element"], tuple(entry.get("missing", [])))


def check_fixture(fixture: dict[str, Any]) -> list[str]:
    """Every way the fixture disagrees with the literal reading of the catalogue."""
    problems: list[str] = []
    case = Case.load(fixture["case"], CATALOGUE)
    expect = fixture["expect"]
    covers = set(fixture["covers"])
    ambiguous = {(entry["check"], entry["element"]) for entry in expect.get("ambiguous", [])}

    found = {_key(entry) for entry in case.prechecks() if entry["check"] in covers}
    found = {entry for entry in found if (entry[0], entry[1]) not in ambiguous}
    expected = {_key(entry) for entry in expect.get("prechecks", [])}
    for entry in sorted(expected - found):
        problems.append(f"expected {entry[0]} on {entry[1]}, which the catalogue's reading does not give")
    for entry in sorted(found - expected):
        problems.append(f"{entry[0]} fires on {entry[1]}, which the fixture does not expect")
    recorded = {(gap["issue"], gap.get("check"), gap["element"]) for gap in expect.get("contract_gaps", [])}
    for gap in case.gaps:
        if gap["check"] in covers and (gap["issue"], gap["check"], gap["element"]) not in recorded:
            problems.append(f"{gap['check']} on {gap['element']} is the contract gap {gap['issue']}, which the fixture does not record")

    for entry in expect.get("packets", []):
        where = f"{entry['package']} of {entry['element']}"
        try:
            built, omitted = case.sent(entry["element"], entry["package"])
        except Gap as gap:
            problems.append(f"{where}: is the contract gap {gap.issue}, but the fixture states it")
            continue
        state = case.state(entry["element"], entry["package"])
        if "omitted" in entry and entry["omitted"] != omitted:
            problems.append(f"{where}: left out {omitted}, expected {entry['omitted']}")
        if state != entry["state"]:
            problems.append(f"{where}: state {state}, expected {entry['state']}")
        for name, ids in entry.get("ids", {}).items():
            actual = built.get(name)
            if actual is None:
                problems.append(f"{where}: has no field {name}")
            elif (actual if entry.get("order") == "exact" else sorted(actual)) != (
                ids if entry.get("order") == "exact" else sorted(ids)
            ):
                problems.append(f"{where}.{name}: {actual}, expected {ids}")
        if "payload" in entry:
            actual_payload = case.payload(entry["element"], entry["package"])
            if actual_payload != entry["payload"]:
                problems.append(f"{where}: payload {actual_payload} differs from {entry['payload']}")
        for key in ("via", "support_origins"):
            if key in entry:
                payload = case.payload(entry["element"], entry["package"])
                actual_links = {item["element_id"]: item.get(key) for field, items in payload.items()
                                if field != "unresolved_references" for item in items}
                if actual_links != entry[key]:
                    problems.append(f"{where}.{key}: {actual_links}, expected {entry[key]}")
        if "unavailable_citations" in entry:
            assert entry["package"] == "EVIDENCE_PATH"
            payload = case.payload(entry["element"], "EVIDENCE_PATH")
            unavailable = {
                item["element_id"]: item["cites"]
                for item in payload["path_elements"] + payload["evidence_items"]
                if item.get("citation_unavailable") is True
            }
            if unavailable != entry["unavailable_citations"]:
                problems.append(f"{where}: unavailable citations {unavailable}, expected {entry['unavailable_citations']}")
        if entry.get("details"):
            inherited = case.inherited(entry["element"])
            for name, items in entry["details"].items():
                actual_items = {
                    item["id"]: {"distance": item["distance"], "through": item["through"]}
                    for item in inherited.get(name, [])
                    if item["id"] in built.get(name, [])  # only what is sent
                }
                for element, stated in items.items():
                    if actual_items.get(element) != stated:
                        problems.append(f"{where}.{name}: {element} is {actual_items.get(element)}, expected {stated}")
        for name, count in entry.get("count", {}).items():
            if len(built.get(name, [])) != count:
                problems.append(f"{where}.{name}: {len(built.get(name, []))} elements, expected {count}")

    for gap in expect.get("contract_gaps", []):
        try:
            if "package" in gap:
                case.package(gap["element"], gap["package"])
            else:
                case.evidence_trace(gap["element"])
        except Gap as raised:
            if raised.issue != gap["issue"]:
                problems.append(f"gap on {gap['element']}: the reading gives {raised.issue}, the fixture {gap['issue']}")
        else:
            problems.append(f"gap {gap['issue']} on {gap['element']}: the catalogue's reading decides it")
    return problems


def test_there_are_fixtures() -> None:
    assert len([name for name in FIXTURES if not name.startswith("scale-")]) >= 25
    assert len([name for name in FIXTURES if name.startswith("scale-")]) == 5


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_fixture_is_well_formed(name: str) -> None:
    fixture = FIXTURES[name]
    schema = json.loads((CONFORMANCE / "fixture.schema.json").read_text(encoding="utf-8"))
    errors = [error.message for error in Draft7Validator(schema).iter_errors(fixture)]
    assert errors == []
    assert name == f"{fixture['id']}.json"

    nodes = {node["id"]: node for node in fixture["case"]["nodes"]}
    assert len(nodes) == len(fixture["case"]["nodes"]), "node ids repeat"
    elements = {entry["element"] for entry in CATALOGUE["element_types"]}
    for node in nodes.values():
        assert node["type"] in elements, f"{node['id']}: {node['type']} is not a declared element type"
        if "cites" in node and node["cites"] in nodes:
            assert nodes[node["cites"]].get("module") != node.get("module"), f"{node['id']} cites within its module"
    for module in fixture["case"].get("modules", []):
        for claim in module["interface"]:
            assert nodes[claim].get("module") == module["id"], f"{claim} is not in module {module['id']}"
    for link in fixture["case"]["links"]:
        assert link["from"] in nodes and link["to"] in nodes, f"link {link} names a node that is not there"
    links = [(link["from"], link["to"], link["type"]) for link in fixture["case"]["links"]]
    disputes = fixture["case"].get("relationship_challenges", [])
    for entry in disputes:
        assert entry["challenge"] in nodes
        if "to_id" in entry:
            assert (entry["from_id"], entry["to_id"], entry["relationship_type"]) in links, f"{entry} challenges no link of the case"
        else:
            assert any(other["challenge"] == entry["from_id"] for other in disputes), f"{entry['from_id']} challenges no relationship"

    expect = fixture["expect"]
    assert set(fixture["covers"]) <= set(PRECHECK_IDS)
    for entry in expect.get("prechecks", []) + expect.get("ambiguous", []):
        assert entry["check"] in fixture["covers"], f"{entry['check']} is expected but not covered"
        assert entry["element"] in nodes
        # A reviewer must be able to assess the candidate where it fires (#66).
        element_type = nodes[entry["element"]]["type"]
        assert RELATED[entry["check"]] <= REVIEWABLE[element_type], (entry["check"], element_type)
    for entry in expect.get("packets", []) + [gap for gap in expect.get("contract_gaps", []) if "package" in gap]:
        assert entry["package"] in PACKAGE_IDS
        assert entry["element"] in nodes
    for entry in expect.get("packets", []):
        # A case states a package only where a conforming tool sends it (#55).
        node = nodes[entry["element"]]
        assert entry["package"] in SENT_FOR.get(node["type"], set()), (
            f"{entry['package']} of {entry['element']}: no profile for {node['type']} sends it"
        )


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_fixture_agrees_with_the_catalogue(name: str) -> None:
    assert check_fixture(FIXTURES[name]) == []


def _fixtures_with(tag: str) -> list[dict[str, Any]]:
    return [fixture for fixture in FIXTURES.values() if tag in fixture["tags"]]


@pytest.mark.parametrize("check", PRECHECK_IDS)
def test_every_precheck_has_positive_negative_and_boundary_cases(check: str) -> None:
    def fires(fixture: dict[str, Any]) -> bool:
        return any(entry["check"] == check for entry in fixture["expect"].get("prechecks", []))

    covering = [fixture for fixture in FIXTURES.values() if check in fixture["covers"]]
    assert any("positive" in f["tags"] and fires(f) for f in covering), "no positive case"
    assert any("negative" in f["tags"] and not fires(f) for f in covering), "no negative case"
    assert any("boundary" in f["tags"] for f in covering), "no boundary case"


@pytest.mark.parametrize("profile", CATALOGUE["review_profiles"], ids=lambda profile: profile["id"])
def test_every_profile_has_packet_expectations(profile: dict[str, Any]) -> None:
    """Each profile's selected-element package is stated for a node of its role."""
    selected = [package for package in profile["required_data"] if package.startswith("SELECTED_")]
    stated = {entry["package"] for fixture in _fixtures_with("profiles") for entry in fixture["expect"].get("packets", [])}
    assert selected and set(selected) <= stated


def _edited(name: str, edit) -> dict[str, Any]:
    fixture = json.loads(json.dumps(FIXTURES[name]))
    edit(fixture["expect"])
    return fixture


@pytest.mark.parametrize(
    ("name", "edit", "problem"),
    [
        ("ar2-claim-to-sub-claim.json", lambda e: e["prechecks"].pop(), "fires on C1, which the fixture does not expect"),
        ("ar2-direct-evidence-only.json", lambda e: e["prechecks"].append({"check": "check-explicit-strategy", "element": "G1"}), "expected check-explicit-strategy on G1"),
        ("ev7-uncontrolled-reference.json", lambda e: e["prechecks"][0].__setitem__("missing", ["owner"]), "expected check-evidence-control-attributes on Sn1"),
        ("profiles-structural-packages.json", lambda e: e["packets"][3].__setitem__("state", "available"), "state empty, expected available"),
        ("profiles-structural-packages.json", lambda e: e["packets"][12]["ids"].__setitem__("child_elements", ["G3", "G2"]), "child_elements"),
        ("shared-evidence-two-scopes.json", lambda e: e.setdefault("contract_gaps", []).append({"issue": "#28", "element": "Sn1", "package": "PARENT", "reason": "x"}), "the catalogue's reading decides it"),
        ("ev1-evidence-in-another-module.json", lambda e: e["prechecks"].append({"check": "check-evidence-trace", "element": "G1"}), "does not give"),
        ("shared-evidence-two-scopes.json", lambda e: e["packets"][4]["details"]["ancestor_context"]["C2"].__setitem__("through", ["G2", "G3"]), "C2 is"),
        ("scale-wide-300.json", lambda e: e["packets"][1]["omitted"].__setitem__("evidence_items", 199), "left out"),
    ],
    ids=["missing-candidate", "extra-candidate", "missing-fields", "package-state", "child-order", "false-gap", "cross-module", "wrong-branch", "wrong-omitted"],
)
def test_the_checker_catches_a_wrong_expectation(name: str, edit, problem: str) -> None:
    problems = check_fixture(_edited(name, edit))
    assert any(problem in each for each in problems), problems


def test_the_generated_cases_are_current() -> None:
    generator = _generator()
    for path, text in generator.outputs().items():
        assert path.exists(), f"{path.name} is missing; run python conformance/generate.py"
        assert path.read_text(encoding="utf-8") == text, f"{path.name} is out of date; run python conformance/generate.py"


# Far larger than the committed cases: every pre-check result is still exactly
# where it was planted, every walk ends, and the packages grow as stated.
LARGE = [("deep_chain", 5000), ("wide", 10000), ("shared", 2000), ("cycles", 5000), ("modules", 500)]


@pytest.mark.parametrize(("shape", "size"), LARGE, ids=[f"{shape}-{size}" for shape, size in LARGE])
def test_large_cases_keep_their_planted_results(shape: str, size: int) -> None:
    fixture = getattr(_generator(), shape)(size)
    started = time.perf_counter()
    assert check_fixture(fixture) == []
    assert time.perf_counter() - started < 30, "a linear reading of the catalogue should not take this long"


def test_packages_grow_with_the_case() -> None:
    """What the case holds for one node grows with it; the limits are what keep what is sent bounded."""
    generator = _generator()
    for depth in (10, 100, 1000):
        case = Case.load(generator.deep_chain(depth)["case"], CATALOGUE)
        assert len(case.package(f"G{depth}", "INHERITED_CONTEXT")["ancestor_context"]) == depth
    for width in (10, 100, 1000):
        case = Case.load(generator.wide(width)["case"], CATALOGUE)
        assert len(case.package("S0", "CHILDREN")["child_elements"]) == width
        assert len(case.package("G0", "EVIDENCE_PATH")["evidence_items"]) == width
    case = Case.load(generator.wide(1000)["case"], CATALOGUE)
    sent, omitted = case.sent("G0", "EVIDENCE_PATH")
    # Every list is cut at its own limit: 1000 sub-claims, the strategy and the direct sub-claim are on the path.
    assert len(sent["evidence_items"]) == 100 and omitted == {"evidence_items": 900, "path_elements": 801}


STRUCTURAL = ["SIBLING_CLAIMS", "CHALLENGES", "PARENT", "CHILDREN", "DIRECT_CONTEXT", "INHERITED_CONTEXT", "STRATEGY", "EVIDENCE_PATH", "SUPPORTED_CLAIMS", "EVIDENCE_ITEM", "CONFIDENCE_OF"]


@pytest.mark.parametrize("name", sorted(name for name in FIXTURES if name.startswith("scale-")))
def test_what_is_sent_is_bounded_for_every_node(name: str) -> None:
    """Whatever the size or shape of the case, no node's package sends more than the published limits."""
    case = Case.load(FIXTURES[name]["case"], CATALOGUE)
    for node_id in case.nodes:
        for package in STRUCTURAL:
            try:
                sent, omitted = case.sent(node_id, package)
            except Gap:
                continue  # #29: the contract does not decide it
            limits = case.limits[package]
            for field_name, ids in sent.items():
                assert len(ids) <= limits.get(field_name, 1), f"{package} of {node_id} sends {len(ids)} {field_name}"
                if field_name in omitted:
                    assert len(ids) == limits[field_name]


def test_every_list_field_of_a_structural_package_has_a_limit() -> None:
    by_id = {package["id"]: package for package in CATALOGUE["data_packages"]}
    single = {"EVIDENCE_ITEM"}  # one element, not a list
    for package_id in set(STRUCTURAL) - single:
        package = by_id[package_id]
        assert set(package["required_fields"]) <= set(package.get("max_items", {})), package_id


PAYLOADS = json.loads((ROOT / "dist" / "data_package_payloads.schema.json").read_text(encoding="utf-8"))


def payload_validator(package: str) -> Draft7Validator:
    return Draft7Validator({**PAYLOADS, "$ref": f"#/definitions/{package}"})


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_every_package_sent_matches_the_published_types(name: str) -> None:
    """What a tool sends for any node of any case, cut at the limits, is valid against the payload schema."""
    case = Case.load(FIXTURES[name]["case"], CATALOGUE)
    validators = {package: payload_validator(package) for package in STRUCTURAL}
    selected = {
        package["element_role"]: package["id"]
        for package in CATALOGUE["data_packages"]
        if package["role"] == "selected_element"
    }
    for node_id in case.nodes:
        packages = list(STRUCTURAL)
        if case.base_role(node_id) in selected:
            packages.append(selected[case.base_role(node_id)])
        for package in packages:
            content = case.payload(node_id, package)
            if not content:
                continue  # EVIDENCE_ITEM of an element that is not evidence: not supplied
            validator = validators.get(package) or payload_validator(package)
            errors = [f"{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in validator.iter_errors(content)]
            assert not errors, f"{package} of {node_id}: {errors[:3]}"


EVIDENCE_CHECKS = [
    precheck for precheck in CATALOGUE["prechecks"] if precheck["expected_data"][0] == "SELECTED_EVIDENCE"
]


@pytest.mark.parametrize("precheck", EVIDENCE_CHECKS, ids=lambda precheck: precheck["id"])
def test_an_evidence_precheck_fires_on_its_guidelines_bad_example_and_not_its_good_one(precheck: dict[str, Any]) -> None:
    """A guideline's examples are written as evidence text citing nothing else; its pre-check must agree with them."""
    by_id = {guideline["id"]: guideline for guideline in CATALOGUE["guidelines"]}
    for guideline_id in precheck["related_guideline_ids"]:
        examples = by_id[guideline_id]["examples"]
        for kind, expected in (("bad", True), ("good", False)):
            case = Case.load(
                {"nodes": [{"id": "Sn1", "type": "GSN Solution", "text": examples[kind]}], "links": []}, CATALOGUE
            )
            fired = any(entry["check"] == precheck["id"] for entry in case.prechecks())
            assert fired == expected, f"{precheck['id']} on {guideline_id}'s {kind} example: {examples[kind]!r}"


def _support_case(types, links, *, context=(), cites=None, acps=()):
    nodes = [{"id": name, "text": name, "type": kind} for name, kind in types.items()]
    for node in nodes:
        if node["id"] in (cites or {}):
            node["cites"] = cites[node["id"]]
    edges = [{"from": a, "to": b, "type": "supported_by"} for a, b in links]
    edges.extend({"from": a, "to": b, "type": "in_context_of"} for a, b in context)
    return Case.load({"nodes": nodes, "links": edges, "acps": acps}, CATALOGUE)


@pytest.mark.parametrize("goal,strategy,evidence", [
    ("GSN Goal", "GSN Strategy", "GSN Solution"),
    ("CAE Claim", "CAE Argument", "CAE Evidence"),
])
def test_first_claim_on_each_route_preserves_different_depths_and_shared_steps(goal, strategy, evidence):
    case = _support_case(
        {"Top": goal, "A": goal, "B": goal, "S": strategy, "T": strategy, "U": strategy, "E": evidence},
        [("Top", "A"), ("A", "E"), ("B", "T"), ("B", "U"), ("T", "S"), ("U", "S"), ("S", "E")],
    )
    packet = case.payload("E", "SUPPORTED_CLAIMS")
    assert [(c["element_id"], c["via"]) for c in packet["supported_claims"]] == [("A", ["E"]), ("B", ["T", "U"])]
    assert [(n["element_id"], n["via"]) for n in packet["intermediates"]] == [
        ("S", ["E"]), ("T", ["S"]), ("U", ["S"])
    ]


@pytest.mark.parametrize("through_strategy", [False, True])
@pytest.mark.parametrize("element_type", sorted(
    e["element"] for e in CATALOGUE["element_types"] if e.get("element_role") in ("claim", "challenge", "justification")
))
def test_evidence_is_never_empty_when_it_supports_any_claim_like_element(element_type, through_strategy):
    """An empty package says the evidence is unattached, so a counter claim or confidence argument has to count."""
    cae = element_type.startswith("CAE")
    types = {"Top": "CAE Claim" if cae else "GSN Goal", "X": element_type, "E": "CAE Evidence" if cae else "GSN Solution"}
    links = [("Top", "X"), ("X", "E")]
    if through_strategy:
        types["S"] = "CAE Argument" if cae else "GSN Strategy"
        links = [("Top", "X"), ("X", "S"), ("S", "E")]
    case = _support_case(types, links)
    assert case.state("E", "SUPPORTED_CLAIMS") == "available"
    assert case.package("E", "SUPPORTED_CLAIMS") == {
        "supported_claims": ["X"], "intermediates": ["S"] if through_strategy else [], "unresolved_references": []
    }


def test_cycle_and_context_do_not_invent_support():
    types = {"G": "GSN Goal", "S": "GSN Strategy", "T": "GSN Strategy", "E": "GSN Solution"}
    links = [("S", "E"), ("S", "T"), ("T", "S")]
    case = _support_case(types, links, context=[("G", "E")])
    assert case.state("E", "SUPPORTED_CLAIMS") == "empty"
    case = _support_case(types, links + [("G", "T")])
    assert case.package("E", "SUPPORTED_CLAIMS") == {
        "supported_claims": ["G"], "intermediates": ["S", "T"], "unresolved_references": []
    }


def test_away_evidence_keeps_unavailable_reference_and_local_use():
    case = _support_case({"G": "GSN Goal", "E": "GSN Solution"}, [("G", "E")], cites={"E": "missing"})
    packet = case.payload("E", "SUPPORTED_CLAIMS")
    assert packet["supported_claims"][0]["via"] == ["E"]
    assert packet["unresolved_references"] == [dict(case.element("E"), cites="missing", citation_unavailable=True)]
    assert case.package("G", "EVIDENCE_PATH")["evidence_items"] == ["E"]
    assert case.state("E", "SUPPORTED_CLAIMS") == "available"


def test_shared_evidence_limits_count_nodes_and_preserve_order():
    types = {f"G{i}": "GSN Goal" for i in range(101)}
    links = [(g, "E") for g in reversed(types)]
    case = _support_case({**types, "E": "GSN Solution"}, links)
    sent, omitted = case.sent("E", "SUPPORTED_CLAIMS")
    assert sent["supported_claims"] == list(types)[:100]
    assert omitted == {"supported_claims": 1}
    assert case.state("E", "SUPPORTED_CLAIMS") == "partial"


def test_justification_keeps_qualified_evidence_and_unavailable_branch():
    case = _support_case(
        {"J": "GSN Justification", "E": "GSN Solution", "G": "GSN Goal", "A": "GSN Goal"},
        [("G", "A")], context=[("G", "J"), ("E", "J")], cites={"A": "missing"},
    )
    path = case.payload("J", "EVIDENCE_PATH")
    assert path["path_elements"] == [dict(case.element("A"), cites="missing", citation_unavailable=True, support_origins=["G"])]
    assert path["evidence_items"] == [dict(case.element("E"), support_origins=["E"])]
    assert "support_origins" not in case.payload("G", "EVIDENCE_PATH")["path_elements"][0]


def test_confidence_argument_on_relationship_uses_source():
    case = _support_case(
        {"J": "GSN Confidence Argument", "G": "GSN Goal", "S": "GSN Strategy", "E": "GSN Solution"},
        [("G", "S"), ("S", "E")],
        acps=[{"argument": "J", "from": "G", "to": "S", "relationship_type": "supported_by"}],
    )
    assert case.payload("J", "EVIDENCE_PATH")["evidence_items"] == [dict(case.element("E"), support_origins=["G"])]


def test_many_shared_routes_keep_each_step_once_before_cutting():
    # Two strategies per level, each connected to both below. There are 2**101 routes.
    types = {"G": "GSN Goal", "E": "GSN Solution"}
    links = []
    below = ["E"]
    for i in range(101):
        level = [f"A{i}", f"B{i}"]
        types.update(dict.fromkeys(level, "GSN Strategy"))
        links.extend((parent, child) for parent in level for child in below)
        below = level
    links.extend(("G", child) for child in below)
    case = _support_case(types, links)
    packet = case.payload("E", "SUPPORTED_CLAIMS")
    assert packet["supported_claims"][0]["via"] == ["A100", "B100"]
    assert len(packet["intermediates"]) == 200
    assert packet["intermediates"][-1]["via"] == ["A98", "B98"]
    assert case.sent("E", "SUPPORTED_CLAIMS")[1] == {"intermediates": 2}


@pytest.mark.parametrize(("fixture", "other_outdoor"), [
    ("supported-claims-shared-report.json", []),
    ("supported-claims-shared-report-gsn.json", ["E2"]),
])
def test_shared_report_reachable_evidence_can_differ_from_direct_evidence(fixture, other_outdoor):
    case = Case.load(FIXTURES[fixture]["case"], CATALOGUE)
    assert case.package("GO", "EVIDENCE_PATH")["evidence_items"] == ["E", "E2"]
    rows = case.payload("E", "SUPPORTED_CLAIMS")["supported_claims"]
    assert {row["element_id"]: row["other_evidence_ids"] for row in rows} == {
        "GI": [], "GO": other_outdoor,
    }


def test_indoor_and_outdoor_claims_remain_distinguishable_with_identical_report():
    fixture = FIXTURES["supported-claims-shared-report.json"]["case"]
    packets = []
    for goal in ("GI", "GO"):
        case = Case.load({
            "nodes": fixture["nodes"],
            "links": [{"from": goal, "to": "SI", "type": "supported_by"},
                      {"from": "SI", "to": "E", "type": "supported_by"}],
        }, CATALOGUE)
        packets.append((case.payload("E", "PARENT"), case.payload("E", "SUPPORTED_CLAIMS")))
    assert packets[0][0] == packets[1][0]
    assert [p["supported_claims"][0]["text"].split()[0] for _, p in packets] == ["Indoor", "Outdoor"]


def _challenge_case(target, scope, *, direct=False, cycle=False):
    cae = target.startswith("CAE")
    nodes = [
        {"id": "H", "type": "CAE Defeater" if cae else "GSN Counter Claim", "text": "Rain delays detection."},
        {"id": "T", "type": target, "text": "Detection within 80 ms under permitted conditions."},
        {"id": "G", "type": "CAE Claim" if cae else "GSN Goal", "text": "Safe operation."},
    ]
    links = [{"from": "H", "to": "T", "type": "challenges"},
             {"from": "G", "to": "T", "type": "supported_by"}]
    if cycle:
        links.append({"from": "T", "to": "G", "type": "supported_by"})
    for i, text in enumerate(scope):
        nodes.append({"id": f"C{i}", "type": "CAE Context" if cae else "GSN Context", "text": text})
        links.append({"from": "H" if direct else "G", "to": f"C{i}", "type": "in_context_of"})
    return Case.load({"nodes": nodes, "links": links}, CATALOGUE)


@pytest.mark.parametrize("target", ["GSN Goal", "GSN Strategy", "GSN Solution", "CAE Claim", "CAE Argument", "CAE Evidence"])
def test_challenge_scope_distinguishes_weather_conditions_on_target_branch(target):
    conditions = ["Dry weather only.", "Dry weather and rain."]
    cases = [_challenge_case(target, [text]) for text in conditions]
    assert cases[0].payload("H", "PARENT") == cases[1].payload("H", "PARENT")
    for case, text in zip(cases, conditions):
        assert case.state("H", "DIRECT_CONTEXT") == "empty"
        item, = case.payload("H", "INHERITED_CONTEXT")["ancestor_context"]
        assert (item["text"], item["distance"], item["through"]) == (text, 2, ["T"])


def test_challenge_only_scope_stays_direct():
    case = _challenge_case("GSN Goal", ["Before reaching shelter."], direct=True)
    assert case.package("H", "DIRECT_CONTEXT")["context_elements"] == ["C0"]
    assert case.state("H", "INHERITED_CONTEXT") == "empty"


def test_challenge_cycle_and_list_limit_preserve_target_origin():
    case = _challenge_case("GSN Goal", [f"Area {i}" for i in range(51)], cycle=True)
    assert case.state("H", "INHERITED_CONTEXT") == "partial"
    sent, omitted = case.sent("H", "INHERITED_CONTEXT")
    assert omitted == {"ancestor_context": 1}
    assert sent["ancestor_context"] == [f"C{i}" for i in range(50)]
    assert all(item["through"] == ["T"] for item in case.payload("H", "INHERITED_CONTEXT")["ancestor_context"])


@pytest.mark.parametrize("kind", ["CAE Warrant", "CAE Side-warrant", "CAE Side-claim"])
def test_warrant_support_without_qualified_elements(kind):
    case = _support_case({"W": kind, "E": "CAE Evidence"}, [("W", "E")])
    assert case.payload("W", "EVIDENCE_PATH") == {
        "path_elements": [], "undeveloped_elements": [], "evidence_items": [dict(case.element("E"), support_origins=["W"])]
    }


def test_justification_shared_support_merges_origins_across_routes_and_cycles():
    case = _support_case(
        {"G2": "GSN Goal", "J": "GSN Justification", "G1": "GSN Goal", "S": "GSN Strategy",
         "T": "GSN Strategy", "E": "GSN Solution", "A": "GSN Goal"},
        [("J", "S"), ("S", "T"), ("T", "S"), ("T", "E"), ("G1", "E"), ("G2", "S"),
         ("G2", "E"), ("J", "A"), ("G1", "A")],
        context=[("G1", "J"), ("G2", "J")], cites={"A": "missing"},
    )
    packet = case.payload("J", "EVIDENCE_PATH")
    assert packet["path_elements"] == [
        dict(case.element("S"), support_origins=["G2", "J"]),
        dict(case.element("A"), support_origins=["J", "G1"], cites="missing", citation_unavailable=True),
        dict(case.element("T"), support_origins=["G2", "J"]),
    ]
    assert packet["evidence_items"] == [dict(case.element("E"), support_origins=["G2", "J", "G1"])]


def test_confidence_argument_on_element_orders_by_minimum_distance_before_cutting():
    types = {"J": "GSN Confidence Argument", "G": "GSN Goal", "S": "GSN Strategy"}
    types.update({f"E{i}": "GSN Solution" for i in range(101)})
    # All items are shared, including the omitted E99. Only G reaches E100 in one step.
    links = [("J", "S"), ("G", "S"), ("G", "E100")] + [("S", f"E{i}") for i in range(101)]
    case = _support_case(types, links, acps=[{"argument": "J", "to": "G"}])
    items = case.payload("J", "EVIDENCE_PATH")["evidence_items"]
    assert items[0] == dict(case.element("E100"), support_origins=["J", "G"])
    assert [item["element_id"] for item in items[1:]] == [f"E{i}" for i in range(99)]
    assert case.sent("J", "EVIDENCE_PATH")[1] == {"evidence_items": 1}
    assert case.state("J", "EVIDENCE_PATH") == "partial"


@pytest.mark.parametrize("goal, notation", [("GSN Goal", "GSN"), ("CAE Claim", "CAE")])
@pytest.mark.parametrize("kind, direct, inherited", [
    ("Context", "context_elements", "ancestor_context"),
    ("Assumption", "assumptions", "ancestor_assumptions"),
])
def test_shared_attachment_keeps_identity_and_real_ancestors_only(goal, notation, kind, direct, inherited):
    types = {"G": goal, "P": goal, "D": f"{notation} {kind}", "I": f"{notation} {kind}", "Both": f"{notation} {kind}"}
    # A self-loop and a longer cycle must never make G its own origin.
    case = _support_case(types, [("P", "G"), ("G", "P"), ("G", "G")],
                         context=[("G", "Both"), ("P", "Both"), ("G", "D"), ("P", "I")])
    for name in ("D", "I", "Both"):
        case.nodes[name]["text"] = "Dry conditions only."
    assert case.payload("G", "DIRECT_CONTEXT")[direct] == [case.element("D"), case.element("Both")]
    assert case.payload("G", "INHERITED_CONTEXT")[inherited] == [
        dict(case.element(name), distance=1, through=["P"]) for name in ("I", "Both")
    ]


@pytest.mark.parametrize("crowded, other, field, other_field, owner, limit", [
    ("DIRECT_CONTEXT", "INHERITED_CONTEXT", "assumptions", "ancestor_assumptions", "G", 25),
    ("INHERITED_CONTEXT", "DIRECT_CONTEXT", "ancestor_assumptions", "assumptions", "P", 50),
])
def test_shared_assumption_survives_other_package_limit(crowded, other, field, other_field, owner, limit):
    types = {"P": "GSN Goal", "G": "GSN Goal"}
    types.update({f"A{i}": "GSN Assumption" for i in range(limit)})
    types["Shared"] = "GSN Assumption"
    attachments = [(owner, f"A{i}") for i in range(limit)] + [("G", "Shared"), ("P", "Shared")]
    case = _support_case(types, [("P", "G")], context=attachments)
    items, omitted = case.sent("G", crowded)
    assert items[field] == [f"A{i}" for i in range(limit)]
    assert omitted == {field: 1}
    assert case.state("G", crowded) == "partial"
    assert case.state("G", other) == "available"
    assert case.sent("G", other)[0][other_field] == ["Shared"]


def test_ev1_published_examples_and_vague_citation():
    examples = next(g["examples"] for g in CATALOGUE["guidelines"] if g["id"] == "EV.1")
    types = {"Claim": "GSN Goal", "Sub-claim": "GSN Goal",
             "Solution": "GSN Solution", "Linked solution": "GSN Solution"}
    for text, missing, vague in [
        (examples["bad"], True, False),
        (examples["good"], False, False),
        ("Claim: Detection timing is acceptable.\nLinked solution: System validation report.", False, True),
    ]:
        # Each successive line in this example is support for the preceding line.
        lines = dict(line.split(": ", 1) for line in text.splitlines())
        nodes = [{"id": role, "type": types[role], "text": value} for role, value in lines.items()]
        links = [{"from": a, "to": b, "type": "supported_by"} for a, b in zip(lines, list(lines)[1:])]
        case = Case.load({"nodes": nodes, "links": links}, CATALOGUE)
        assert case.evidence_trace("Claim") is missing
        assert any(case.citation_precision(name) for name in lines) is vague


def test_claim_parent_does_not_inventory_sibling_claims():
    types = {"S": "GSN Strategy", "G2": "GSN Goal", "G4": "GSN Goal"}
    alone = _support_case(types, [("S", "G2")])
    shared = _support_case(types, [("S", "G2"), ("S", "G4")])
    assert shared.package("G2", "PARENT")["parent_elements"] == ["S"]
    assert shared.package("G2", "STRATEGY")["strategy_elements"] == []
    assert shared.package("S", "CHILDREN")["child_elements"] == ["G2", "G4"]
    for package in ("PARENT", "STRATEGY", "CHILDREN"):
        assert alone.payload("G2", package) == shared.payload("G2", package)
    assert alone.state("G2", "SIBLING_CLAIMS") == "empty"
    assert shared.payload("G2", "SIBLING_CLAIMS")["siblings"] == [
        {"element_id": "G4", "strategy_id": "S", "text": "G4"}
    ]


def test_supported_claims_identifies_other_direct_evidence():
    types = {"G3": "GSN Goal", "Sn1": "GSN Solution", "Sn2": "GSN Solution"}
    alone = _support_case(types, [("G3", "Sn2")])
    shared = _support_case(types, [("G3", "Sn1"), ("G3", "Sn2")])
    assert shared.package("G3", "EVIDENCE_PATH")["evidence_items"] == ["Sn1", "Sn2"]
    assert shared.state("Sn2", "SUPPORTED_CLAIMS") == "available"
    for case, ids in [(alone, []), (shared, ["Sn1"])]:
        row, = case.payload("Sn2", "SUPPORTED_CLAIMS")["supported_claims"]
        assert row["other_evidence_ids"] == ids
        assert row["via"] == ["Sn2"]


def test_clear_control_check_leaves_owner_for_review():
    case = _support_case({"E": "GSN Solution"}, [])
    case.nodes["E"]["evidence_item"] = {
        "version": "2", "status": "approved", "date": "2026-03-01", "location": "repo/TR-1"
    }
    assert case.control_attributes("E") is None
    check = next(c for c in CATALOGUE["prechecks"] if c["id"] == "check-evidence-control-attributes")
    profile = next(p for p in CATALOGUE["review_profiles"] if p["id"] == "evidence_review")
    rationale = next(r["rationale"] for r in profile["data_rationale"]["required"] if r["id"] == "EVIDENCE_ITEM")
    for guidance in (check["interpretation"], rationale):
        assert "clear" in guidance and "owner" in guidance


def test_claim_coverage_guidelines_are_assigned_once_to_sufficiency():
    guidelines = {g["id"]: g for g in CATALOGUE["guidelines"]}
    profile = next(p for p in CATALOGUE["review_profiles"] if p["id"] == "claim_review")
    passes = {p["id"]: p["guideline_ids"] for p in profile["review_passes"]}
    assigned = [g for ids in passes.values() for g in ids]
    assert len(assigned) == len(set(assigned))
    assert sorted(assigned) == sorted(profile["guideline_ids"])
    group = {"LF.5", "LF.7", "RD.3", "SU.1"}
    assert group <= set(passes["sufficiency"])
    notes = {g: {n["id"]: n["note"] for n in guidelines[g]["distinguish_from"]} for g in group}
    for source, target in [("RD.3", "LF.5"), ("RD.3", "LF.7"), ("RD.3", "SU.1"), ("SU.1", "LF.5")]:
        note = notes[source][target]
        assert source in note and target in note
        assert note == notes[target][source]
    assert "range, sample or date" in notes["RD.3"]["LF.5"]
    assert "excluded, not covered or unresolved" in notes["RD.3"]["LF.5"]
    assert "unfavourable result" in notes["RD.3"]["LF.7"]
    assert "distinct" in notes["SU.1"]["LF.5"]


def test_sibling_guidance_addresses_equivalent_and_uncertain_coverage():
    profile = next(p for p in CATALOGUE["review_profiles"] if p["id"] == "claim_review")
    rationale = next(r["rationale"] for r in profile["data_rationale"]["optional"] if r["id"] == "SIBLING_CLAIMS")
    assert "even in other words" in rationale and "not a gap" in rationale
    assert "uncertain" in rationale and "do not report" in rationale and "strategy review" in rationale


def test_common_instruction_leaves_profile_specific_advice_to_profiles():
    instruction = CATALOGUE["review_result"]["instruction"]
    assert len(instruction) <= 852
    for term in ("sibling", "SUPPORTED_CLAIMS", "EV.7"):
        assert term not in instruction
    profiles = [p["id"] for p in CATALOGUE["review_profiles"] if "SIBLING_CLAIMS" in p["optional_data"]]
    assert profiles == ["claim_review"]


def test_cae_siblings_respect_link_type_and_deduplicate():
    case = _support_case({"A": "CAE Argument", "B": "CAE Argument", "G": "CAE Claim",
                          "H": "CAE Claim", "E": "CAE Evidence"},
                         [("A", "H"), ("A", "G"), ("A", "H"), ("A", "E"), ("B", "H")],
                         context=[("B", "G")])
    assert case.payload("G", "SIBLING_CLAIMS")["siblings"] == [
        {"strategy_id": "A", "element_id": "H", "text": "H"}
    ]


def test_direct_inventory_excludes_indirect_support_and_away_routes_to_selected_item():
    case = _support_case({"G": "GSN Goal", "S": "GSN Strategy",
                          **{e: "GSN Solution" for e in ["E", "Alias", "Else", "Below", "Context"]}},
                         [("G", "Alias"), ("G", "Else"), ("G", "Else"), ("G", "S"),
                          ("S", "E"), ("S", "Below")], cites={"Alias": "E", "Else": "missing"},
                         context=[("G", "Context")])
    packet = case.payload("E", "SUPPORTED_CLAIMS")
    target, = packet["supported_claims"]
    assert target["other_evidence_ids"] == ["Else"]
    assert all("other_evidence_ids" not in item for item in packet["intermediates"])


def test_claim_review_delivers_evaluated_wording():
    expected = json.loads((ROOT / "tests/fixtures/claim-review-wording.json").read_text(encoding="utf-8"))
    claim = next(p for p in CATALOGUE["review_profiles"] if p["id"] == "claim_review")
    passes = {p["id"]: p for p in claim["review_passes"]}
    assert passes["sufficiency"]["question"] == expected["sufficiency_question"]
    assert "LF.2" in passes["reasoning"]["guideline_ids"]
    guidelines = {g["id"]: g for g in CATALOGUE["guidelines"]}
    assert guidelines["LF.7"]["review_prompts"][0] == expected["lf7_first_prompt"]
    for neighbour, text in expected["lf2_neighbours"].items():
        for source, target in [("LF.2", neighbour), (neighbour, "LF.2")]:
            notes = guidelines[source]["distinguish_from"]
            assert [n["note"] for n in notes if n["id"] == target] == [text]


def test_cl1_checks_share_a_rule_but_each_selects_one_role():
    checks = {c["id"]: c for c in CATALOGUE["prechecks"] if "CL.1" in c["related_guideline_ids"]}
    claim = checks["check-claim-requirement-phrasing"]
    challenge = checks["check-challenge-requirement-phrasing"]
    assert claim["expected_data"] == ["SELECTED_CLAIM"]
    assert challenge["expected_data"] == ["SELECTED_CHALLENGE"]
    assert claim["fires_when"] == challenge["fires_when"]
    assert claim["interpretation"] == challenge["interpretation"]
    assert "check-claim-is-proposition" not in checks


@pytest.mark.parametrize("kind, role", [
    ("GSN Goal", "claim"), ("CAE Claim", "claim"),
    ("GSN Counter Claim", "challenge"), ("CAE Defeater", "challenge"),
])
def test_requirement_phrasing_uses_the_same_catalogue_markers_for_each_type(kind, role):
    case = Case.load({"nodes": [{"id": "X", "type": kind, "text": ""}], "links": []}, CATALOGUE)
    key = ("CL.1", "requirement_phrasing")
    for term in case.markers[key]:
        case.nodes["X"]["text"] = f"The device {term.upper()} stop."
        assert {"check": f"check-{role}-requirement-phrasing", "element": "X"} in case.prechecks()
    # The fixture comparison uses sets, so check multiplicity here.
    case.nodes["X"]["text"] = "The device must stop and shall remain stopped."
    hits = [p for p in case.prechecks() if p["check"].endswith("-requirement-phrasing")]
    assert hits == [{"check": f"check-{role}-requirement-phrasing", "element": "X"}]

    case.markers[key] = ["ought to"]
    case.nodes["X"]["text"] = "The device ought to stop."
    assert {"check": f"check-{role}-requirement-phrasing", "element": "X"} in case.prechecks()


@pytest.mark.parametrize(("text", "fires"), [
    ('The operator\'s brake is\n REqUIRED\tto stop.', True),
    ('「X must stop」 and "Y shall stop" are both met.', False),
    ('「X must stop」 “Y shall stop”', True),
    ('“X must stop” and the device needs to reset.', True),
    ('規則: The pump must stop.', True),
    ('shall_1 must2 αmust', False),
    ('shall運転', True),
    ('ブレーキは作動しなければ\nならない。', False),  # whitespace becomes a space, and does not join Japanese
    ('「ブレーキは作動しなければならない」は満たされている。', False),
    ('「ブレーキは作動しなければならない」', True),
    ('R1 is required together with R2.', False),
    ('The term “must” is followed by an unmatched 「.', True),
    ('"The brake SHALL stop."', True),
])
def test_requirement_phrasing_boundaries(text, fires):
    case = Case.load({"nodes": [{"id": "G", "type": "GSN Goal", "text": text}], "links": []}, CATALOGUE)
    assert any(p["check"] == "check-claim-requirement-phrasing" for p in case.prechecks()) is fires


def test_challenges_are_cut_at_the_limit_in_argument_order():
    names = [f"H{i:02}" for i in range(23)]
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}]
        + [{"id": name, "type": "GSN Counter Claim", "text": name} for name in names],
        "links": [{"from": name, "to": "G", "type": "challenges"} for name in reversed(names)],
    }, CATALOGUE)
    sent, omitted = case.sent("G", "CHALLENGES")
    assert sent["challenges"] == names[:20] and omitted == {"challenges": 3}
    assert case.state("G", "CHALLENGES") == "partial"
    assert case.package("G", "CHILDREN")["child_elements"] == []  # still not children


def test_every_profile_can_carry_challenges_and_says_how_to_use_them():
    for profile in CATALOGUE["review_profiles"]:
        assert "CHALLENGES" in profile["optional_data"], profile["id"]
        rationale = next(r["rationale"] for r in profile["data_rationale"]["optional"] if r["id"] == "CHALLENGES")
        if "SU.1" in profile["guideline_ids"]:
            assert "do not report the same doubt again under SU.1" in rationale
        assert ("SU.11" in rationale) == ("SU.11" in profile["guideline_ids"]), profile["id"]


def test_a_justification_says_which_start_reaches_an_undeveloped_claim():
    case = _support_case({"G": "GSN Goal", "J": "GSN Justification", "U": "GSN Goal"}, [("G", "U")], context=[("G", "J")])
    case.nodes["U"]["undeveloped"] = True
    item, = case.payload("J", "EVIDENCE_PATH")["undeveloped_elements"]
    assert item["support_origins"] == ["G"]


def test_a_repeated_challenge_is_one_row_but_two_targets_are_two():
    ends = {"relationship_type": "supported_by", "from_id": "G", "to_id": "E"}
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "E", "type": "GSN Solution", "text": "E"},
                  {"id": "H", "type": "GSN Counter Claim", "text": "H"}],
        "links": [{"from": "G", "to": "E", "type": "supported_by"}] + [{"from": "H", "to": "G", "type": "challenges"}] * 25,
        "relationship_challenges": [{"challenge": "H", **ends}] * 2,
    }, CATALOGUE)
    rows = case.payload("G", "CHALLENGES")["challenges"]
    assert [row.get("relationship") for row in rows] == [None, ends]
    assert case.state("G", "CHALLENGES") == "available"
    parents = case.payload("H", "PARENT")["parent_elements"]
    assert [(p["element_id"], p["relationship_type"], p["challenged_relationships"]) for p in parents] == [
        ("G", "challenges", [ends]), ("E", "challenged_relationship_end", [ends])]


@pytest.mark.parametrize("recorded, expected", [
    ([None, "sustained"], "sustained"), (["sustained", None], "sustained"), (["open", "open"], "open"),
    (["open", "sustained"], None), (["sustained", "open", "sustained"], None), ([None, None], None),
])
def test_repeated_records_give_one_resolution_in_any_order_at_both_ends(recorded, expected):
    ends = {"relationship_type": "supported_by", "from_id": "G", "to_id": "E"}
    stated = [{"resolution": each} if each else {} for each in recorded]
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "E", "type": "GSN Solution", "text": "E"},
                  {"id": "X", "type": "GSN Solution", "text": "X"}],
        "links": [{"from": "G", "to": "E", "type": "supported_by"}]
        + [{"from": "X", "to": "G", "type": "challenges", **each} for each in stated],
        "relationship_challenges": [{"challenge": "X", **ends, **each} for each in stated],
    }, CATALOGUE)
    assert [row.get("resolution") for row in case.payload("G", "CHALLENGES")["challenges"]] == [expected, expected]
    goal, evidence = case.payload("X", "PARENT")["parent_elements"]
    assert goal.get("resolution") == expected and "resolution" not in evidence
    assert all(p["challenged_relationships"][0].get("resolution") == expected for p in (goal, evidence))


def test_a_challenge_to_many_relationships_of_one_element_names_them_all():
    names = [f"E{i:02}" for i in range(25)]
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "H", "type": "GSN Counter Claim", "text": "H"}]
        + [{"id": name, "type": "GSN Solution", "text": name} for name in names],
        "links": [{"from": "G", "to": name, "type": "supported_by"} for name in names],
        "relationship_challenges": [
            {"challenge": "H", "relationship_type": "supported_by", "from_id": "G", "to_id": name} for name in names],
    }, CATALOGUE)
    assert [r["to_id"] for r in case.payload("H", "PARENT")["parent_elements"][0]["challenged_relationships"]] == names
    assert case.sent("H", "PARENT")[1] == {"parent_elements": 6}


def test_every_published_han_and_kana_range_is_japanese_text():
    case = Case.load({"nodes": [], "links": []}, CATALOGUE)
    for char in "々〇㐀一鿿𠮷":
        assert case.marked("EV.8", "mutable_source_marker", f"{char}wiki"), char
        assert not case.marked("EV.4", "citation_precision_marker", f"{char}表3"), char
    for char in "のノー\u31f0\uff71\U0001b000":
        assert case.marked("EV.8", "mutable_source_marker", f"{char}wiki"), char
        assert case.marked("EV.4", "citation_precision_marker", f"{char}表3"), char
    assert not case.marked("EV.8", "mutable_source_marker", "éwiki")
    assert case.marked("EV.4", "citation_precision_marker", "の表3")


@pytest.mark.parametrize("key", [("CL.1", "requirement_phrasing"), ("EV.4", "citation_precision_marker"),
                                 ("EV.7", "control_attribute_marker"), ("EV.8", "mutable_source_marker"), ("EV.8", "fixing_marker")])
def test_every_marker_a_precheck_uses_has_japanese_terms_that_match(key):
    case = Case.load({"nodes": [], "links": []}, CATALOGUE)
    frame = {"substring": "これは{}。", "after_number": "第4{}を参照", "before_number": "の{}3を参照"}
    groups = case.localized[key]
    assert {group["language"] for group in groups} == {"ja"}
    for group in groups:
        for term in group["terms"]:
            assert case.marked(*key, frame[group["match"]].format(term)), term
            if group["match"] != "substring":
                assert not case.marked(*key, f"これは{term}です"), term


def test_an_unmarked_challenge_is_open_only_where_defeat_marks_are_read():
    def rows(*recorded, **extra):
        case = Case.load({
            "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "H", "type": "GSN Counter Claim", "text": "H"}],
            "links": [{"from": "H", "to": "G", "type": "challenges", **each} for each in recorded], **extra,
        }, CATALOGUE)
        return [row.get("resolution") for row in case.payload("G", "CHALLENGES")["challenges"]]
    conflict = ({"resolution": "answered"}, {"resolution": "sustained"})
    assert rows({}) == [None] and rows({}, reads_defeat_marks=True) == ["open"]
    assert rows({}, {"resolution": "answered"}, reads_defeat_marks=True) == ["answered"]
    assert rows(*conflict, reads_defeat_marks=True) == [None]  # records that disagree are not "unmarked"


def test_challenge_rows_keep_the_published_order_across_relationships_and_copies():
    nodes = [{"id": "H", "type": "GSN Counter Claim", "text": "H"}, {"id": "G", "type": "GSN Goal", "text": "G", "module": "a"},
             {"id": "B2", "type": "GSN Goal", "text": "G", "module": "c", "cites": "G"},
             {"id": "B1", "type": "GSN Goal", "text": "G", "module": "b", "cites": "G"},
             {"id": "E", "type": "GSN Solution", "text": "E", "module": "a"}, {"id": "K", "type": "GSN Counter Claim", "text": "K"}]
    ends = {"relationship_type": "supported_by", "from_id": "G", "to_id": "E"}
    case = Case.load({
        "nodes": nodes,
        "links": [{"from": "G", "to": "E", "type": "supported_by"}] + [
            {"from": by, "to": to, "type": "challenges"} for by, to in (("K", "G"), ("H", "B1"), ("H", "B2"), ("H", "G"))],
        "relationship_challenges": [{"challenge": "H", **ends}],
    }, CATALOGUE)
    rows = case.payload("G", "CHALLENGES")["challenges"]
    assert [(r["element_id"], r.get("relationship"), r.get("recorded_on")) for r in rows] == [
        ("H", None, None), ("H", ends, None), ("H", None, "B2"), ("H", None, "B1"), ("K", None, None)]


@pytest.mark.parametrize("challenge_first", [True, False])
def test_a_parent_attached_in_two_ways_is_a_challenge_in_any_link_order(challenge_first):
    links = [{"from": "E", "to": "G", "type": "challenges"}, {"from": "G", "to": "E", "type": "supported_by"}]
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "E", "type": "GSN Solution", "text": "E"}],
        "links": links if challenge_first else links[::-1],
    }, CATALOGUE)
    assert [p["relationship_type"] for p in case.payload("E", "PARENT")["parent_elements"]] == ["challenges"]


@pytest.mark.parametrize("own, copy, expected", [
    ("open", "open", "open"), ("answered", "sustained", None), (None, "sustained", None), (None, None, None)])
def test_an_original_and_its_copy_give_one_standing_only_when_they_agree(own, copy, expected):
    ends = {"relationship_type": "supported_by", "from_id": "G", "to_id": "E"}
    made = [(by, {"resolution": each} if each else {}) for by, each in (("H", own), ("AH", copy))]
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "E", "type": "GSN Solution", "text": "E"},
                  {"id": "H", "type": "GSN Counter Claim", "text": "H"},
                  {"id": "AH", "type": "GSN Counter Claim", "text": "H", "cites": "H"}],
        "links": [{"from": "G", "to": "E", "type": "supported_by"}]
        + [{"from": by, "to": "G", "type": "challenges", **each} for by, each in made],
        "relationship_challenges": [{"challenge": by, **ends, **each} for by, each in made],
    }, CATALOGUE)
    goal, evidence = case.payload("H", "PARENT")["parent_elements"]
    assert goal.get("resolution") == expected
    for parent in (goal, evidence):
        assert [entry.get("resolution") for entry in parent["challenged_relationships"]] == [expected]


@pytest.mark.parametrize("by", ["J", "AJ"])
def test_a_strategy_that_is_only_challenged_is_not_a_connecting_strategy(by):
    case = Case.load({
        "nodes": [{"id": "S", "type": "GSN Strategy", "text": "S"}, {"id": "J", "type": "GSN Justification", "text": "J"},
                  {"id": "AJ", "type": "GSN Justification", "text": "J", "cites": "J"}],
        "links": [{"from": by, "to": "S", "type": "challenges"}],
    }, CATALOGUE)
    assert case.parent_ids("J") == ["S"]
    assert case.payload("J", "STRATEGY") == {"strategy_elements": []}


def test_evidence_supporting_a_claim_directly_and_through_a_copy_has_one_parent():
    case = Case.load({
        "nodes": [{"id": "G", "type": "GSN Goal", "text": "G"}, {"id": "C", "type": "GSN Context", "text": "C"},
                  {"id": "AE", "type": "GSN Solution", "text": "E", "cites": "E"}, {"id": "E", "type": "GSN Solution", "text": "E"}],
        "links": [{"from": "G", "to": "C", "type": "in_context_of"}]
        + [{"from": "G", "to": each, "type": "supported_by"} for each in ("AE", "E")],
    }, CATALOGUE)
    assert case.parent_ids("E") == ["G"]
    assert case.inherited("E")["ancestor_context"] == [{"id": "C", "distance": 1, "through": ["G"]}]
    assert case.supported_claims("E")[1]["G"] == ["AE", "E"]


def test_a_strategy_that_evidence_supports_through_a_copy_is_a_connecting_strategy():
    case = Case.load(FIXTURES["evidence-scope-through-copies.json"]["case"], CATALOGUE)
    assert [item["element_id"] for item in case.payload("Sn1", "STRATEGY")["strategy_elements"]] == ["S1"]
