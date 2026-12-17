"""The loaders refuse input whose meaning depends on which duplicate wins."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from conftest import ROOT
from sccg_common import DuplicateKeyError, load_yaml, parse_json


def test_yaml_duplicate_key_names_both_lines(tmp_path: Path) -> None:
    path = tmp_path / "doc.yaml"
    path.write_text("a: 1\nnested:\n  b: 2\n  b: 3\n", encoding="utf-8")
    with pytest.raises(yaml.YAMLError) as caught:
        load_yaml(path)
    message = str(caught.value)
    assert "duplicate key 'b'" in message
    assert "first defined on line 3" in message
    assert "line 4" in message
    assert "doc.yaml" in message


def test_yaml_without_duplicates_loads(tmp_path: Path) -> None:
    path = tmp_path / "doc.yaml"
    path.write_text("a: 1\nb: [x, y]\nc: {d: 2}\n", encoding="utf-8")
    assert load_yaml(path) == {"a": 1, "b": ["x", "y"], "c": {"d": 2}}


def test_yaml_merge_keys_are_not_duplicates(tmp_path: Path) -> None:
    path = tmp_path / "doc.yaml"
    path.write_text("base: &b {x: 1}\nderived:\n  <<: *b\n  x: 2\n", encoding="utf-8")
    assert load_yaml(path)["derived"] == {"x": 2}


def test_json_duplicate_key_is_rejected() -> None:
    with pytest.raises(DuplicateKeyError, match="incoming.json: duplicate key 'sccg_version'"):
        parse_json('{"sccg_version": "0.10.0", "sccg_version": "0.11.0"}', "incoming.json")


def test_published_catalogue_has_no_duplicate_keys() -> None:
    parse_json((ROOT / "dist" / "sccg.full.json").read_text(encoding="utf-8"), "dist/sccg.full.json")


def test_every_authored_file_loads() -> None:
    for path in sorted((ROOT / "content").rglob("*.yaml")):
        assert isinstance(load_yaml(path), dict), path
    for path in sorted((ROOT / "schemas").glob("*.json")):
        json.loads(path.read_text(encoding="utf-8"))
