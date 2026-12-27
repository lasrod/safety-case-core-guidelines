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
