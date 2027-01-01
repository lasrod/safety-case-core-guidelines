"""The start page is the first thing an integrator copies, so its example has to validate."""
import json
import re

from jsonschema import Draft7Validator

from sccg_common import DIST, ROOT, load_json

PAGE = (ROOT / "docs/start-here.md").read_text(encoding="utf-8")
CATALOGUE = load_json(DIST / "sccg.full.json")
SENT, STORED = (json.loads(block) for block in re.findall(r"```json\n(.*?)```", PAGE, re.DOTALL))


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
    """The code an integrator copies accepts the page's own example and rejects a broken one."""
    monkeypatch.chdir(DIST)
    names = {}
    exec(re.search(r"```python\n(.*?)```", PAGE, re.DOTALL)[1], names)
    for package, content in SENT.items():
        assert names["package_errors"](package, content) == []
    assert len(names["package_errors"]("SELECTED_ASSUMPTION", {"element_id": "A1"})) == 2
    result = {**STORED, "sccg_version": CATALOGUE["sccg_version"]}
    assert names["result_errors"](result) == []
    assert names["result_errors"]({**result, "passes": []})
