"""Check the editable teaching cases and their exported figures together."""

import json
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "docs/examples"
XMI = "{http://www.omg.org/spec/XMI/20131001}"


@pytest.mark.parametrize("case", sorted(p.name for p in EXAMPLES.iterdir() if p.is_dir()))
def test_case_illustration(case):
    model = EXAMPLES / case / f"{case}.sacm.xmi"
    figure = ROOT / f"assets/illustrations/{case}.svg"
    guide = (ROOT / "docs/architecture.md").read_text(encoding="utf-8")
    assert f"({model.relative_to(ROOT / 'docs').as_posix()})" in guide
    assert f"(../{figure.relative_to(ROOT).as_posix()})" in guide

    svg = ElementTree.parse(figure)
    assert svg.find("{*}title").text
    assert svg.find("{*}desc").text
    labels = ["".join(node.itertext()) for node in svg.findall(".//{*}text")]
    visible = " ".join(" ".join(labels).split())

    elements = ElementTree.parse(model).findall(".//argumentElement")
    ids = {e.attrib[XMI + "id"] for e in elements}
    assert ids and len(ids) == len(elements)
    for element in elements:
        for field in ("source", "target", "reasoning", "metaClaim"):
            assert set(element.get(field, "").split()) <= ids
        if "target" in element.attrib:
            continue
        assert element.attrib[XMI + "id"] in labels
        statement = element.find("description/content/value").attrib["content"]
        assert statement in visible


def test_shared_evidence_keeps_fixture_statements():
    """The drawing moves strategies, but retains all seven original statements."""
    fixture = ROOT / "conformance/cases/supported-claims-shared-report.json"
    nodes = json.loads(fixture.read_text(encoding="utf-8"))["case"]["nodes"]
    model = ElementTree.parse(EXAMPLES / "shared-evidence/shared-evidence.sacm.xmi")
    statements = {
        e.attrib[XMI + "id"]: e.find("description/content/value").attrib["content"]
        for e in model.findall(".//argumentElement")
        if "target" not in e.attrib
    }
    for node in nodes:
        assert statements[node["id"]] == node["text"]


@pytest.mark.parametrize(("example", "fixture"), [
    ("shared-evidence", "supported-claims-shared-report-gsn"),
    ("siblings", "siblings-by-strategy-gsn"),
    ("confidence", "supported-claims-confidence-gsn"),
])
def test_gsn_companion_matches_editable_case(example, fixture):
    """Check only the SACM constructs used by these drawings, in argument order."""
    path = ROOT / "conformance/cases" / f"{fixture}.json"
    case = json.loads(path.read_text(encoding="utf-8"))["case"]
    model = ElementTree.parse(EXAMPLES / example / f"{example}.sacm.xmi")
    elements = model.findall(".//argumentElement")
    confidence = {e.attrib["metaClaim"] for e in elements if "metaClaim" in e.attrib}
    nodes, links, acps = [], [], []

    # SACM points from the premise to the conclusion. SCCG follows support down.
    def link(parent, child, kind="supported_by"):
        links.append({"from": parent, "to": child, "type": kind})

    for e in elements:
        kind = e.attrib[XMI + "type"]
        key = e.attrib[XMI + "id"]
        if kind == "sacm:AssertedInference":
            strategy = e.attrib["reasoning"]
            link(e.attrib["target"], strategy)
            for premise in e.attrib["source"].split():
                link(strategy, premise)
        elif kind == "sacm:AssertedEvidence":
            target, source = e.attrib["target"], e.attrib["source"]
            link(target, source)
            if "metaClaim" in e.attrib:
                acps.append({"argument": e.attrib["metaClaim"], "from": target,
                             "to": source, "relationship_type": "supported_by"})
        elif kind == "sacm:AssertedContext":
            link(e.attrib["target"], e.attrib["source"], "in_context_of")
        else:
            if kind == "sacm:Claim" and key in confidence:
                role = "GSN Confidence Argument"
            elif kind == "sacm:Claim" and e.get("assertionDeclaration") == "axiomatic":
                role = "GSN Justification"
            else:
                role = {
                    "sacm:Claim": "GSN Goal",
                    "sacm:ArtifactReference": "GSN Solution",
                    "sacm:ArgumentReasoning": "GSN Strategy",
                }[kind]
            text = e.find("description/content/value").attrib["content"]
            nodes.append({"id": key, "type": role, "text": text})

    assert case["nodes"] == nodes
    assert case["links"] == links
    assert case.get("acps", []) == acps
    roles = {node["id"]: node["type"] for node in nodes}
    for edge in links:
        if edge["type"] == "supported_by" and roles[edge["from"]] == "GSN Strategy":
            assert roles[edge["to"]] == "GSN Goal"
