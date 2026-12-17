"""dist/sccg.full.json is held to its published schema, sccg.full.schema.json."""
from __future__ import annotations

import json

import pytest

from conftest import ROOT
from validate import _validate_full_catalogue

FULL = ROOT / "dist" / "sccg.full.json"


def _catalogue() -> dict:
    return json.loads(FULL.read_text(encoding="utf-8"))


def test_published_catalogue_matches_its_schema() -> None:
    assert _validate_full_catalogue("dist/sccg.full.json", FULL.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(
    ("edit", "expected"),
    [
        (lambda c: c.__setitem__("unexpected_section", []), "unexpected_section"),
        (lambda c: c.pop("prechecks"), "'prechecks' is a required property"),
        (lambda c: c["guidelines"][0].__setitem__("bogus", 1), "guidelines/0"),
        (lambda c: c["document"].pop("sccg_version"), "document"),
        (lambda c: c["authoring_guidance"]["core_rules"][0].__setitem__("id", "x"), "core_rules/0/id"),
        (lambda c: c["data_packages"][0].__setitem__("required_fields", "element_id"), "data_packages/0"),
    ],
    ids=["extra-section", "missing-section", "extra-guideline-field", "document-version", "core-rule-id", "field-shape"],
)
def test_reshaped_catalogue_is_rejected(edit, expected: str) -> None:
    catalogue = _catalogue()
    edit(catalogue)
    errors = _validate_full_catalogue("edited", json.dumps(catalogue))
    assert errors and any(expected in error for error in errors), errors


def test_duplicate_key_in_catalogue_is_rejected() -> None:
    text = FULL.read_text(encoding="utf-8").replace('{\n  "authoring_guidance"', '{\n  "sccg_version": "0.0.0",\n  "authoring_guidance"', 1)
    errors = _validate_full_catalogue("edited", text)
    assert any("duplicate key 'sccg_version'" in error for error in errors), errors
