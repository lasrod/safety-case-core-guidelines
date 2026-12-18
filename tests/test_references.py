"""Every reference source says which edition was consulted, or that it is not recorded."""
from __future__ import annotations

import copy
import json
from typing import Any

import pytest
from jsonschema import Draft7Validator

from conftest import ROOT
from sccg_common import load_yaml

SCHEMA = json.loads((ROOT / "schemas" / "references.schema.json").read_text(encoding="utf-8"))
REGISTRY = load_yaml(ROOT / "content" / "references.yaml")


def errors_with(source: dict[str, Any]) -> list[str]:
    registry = copy.deepcopy(REGISTRY)
    registry["reference_sources"].append(source)
    return [error.message for error in Draft7Validator(SCHEMA).iter_errors(registry)]


def test_the_registry_is_valid() -> None:
    assert errors_with({"id": "X", "display_name": "X", "type": "standard", "title": "X", "edition": "1"}) == []


@pytest.mark.parametrize(
    "source",
    [
        {"id": "X", "display_name": "X", "type": "standard", "title": "X"},
        {"id": "X", "display_name": "X", "type": "standard", "title": "X", "edition": "1", "edition_not_recorded": "Unknown."},
        {"id": "X", "display_name": "X", "type": "research", "title": "X", "edition": "2001"},
        {"id": "X", "display_name": "X", "type": "research", "title": "X", "edition": "2001", "doi": "not-a-doi"},
    ],
    ids=["no-edition-and-no-note", "both", "paper-without-doi-or-url", "malformed-doi"],
)
def test_a_source_must_say_what_edition_was_consulted(source: dict[str, Any]) -> None:
    assert errors_with(source)
