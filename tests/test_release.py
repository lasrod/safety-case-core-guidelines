"""The release step: the version a tag may release, its notes, and its files."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest
from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

from conftest import ROOT, Repo, git
from release import ReleaseError, assemble, check, schema_closure


def test_a_tag_must_be_the_catalogues_version(repo: Repo) -> None:
    version = repo.sccg_version()
    assert check(repo.path, version)["sccg_version"] == version
    with pytest.raises(ReleaseError, match="sccg_version"):
        check(repo.path, "9.9.9")


def test_a_release_needs_a_changelog_entry_for_its_content_version(repo: Repo) -> None:
    released = repo.sccg_version()
    repo.bump_sccg_version("99.0.0")
    repo.build()
    with pytest.raises(ReleaseError, match="no changelog entry for content 99.0.0"):
        check(repo.path, "99.0.0")
    repo.add_changelog_entry("content", "99.0.0", "Nothing, for the test.")
    result = check(repo.path, "99.0.0")
    # The repository's own tag is the previous release, with the same contract:
    # the notes are the content entry alone.
    assert result["previous_release"] == released
    assert "Changes in content `99.0.0`" in result["notes"]
    assert "Changes in contract" not in result["notes"]


def test_the_tag_being_released_is_not_its_own_previous_release(repo: Repo) -> None:
    # The fixture tags HEAD with its own version and has no older tag.
    assert check(repo.path, repo.sccg_version())["previous_release"] is None


def test_notes_carry_the_contract_entry_only_when_the_contract_changed_since_the_last_release() -> None:
    result = check(ROOT)
    if result["previous_release"] is None:
        pytest.skip("no release tag is in this clone (git fetch --tags)")
    released = json.loads(git(ROOT, "show", f"{result['previous_release']}:dist/sccg.full.json"))
    contract_entry = f"Changes in contract `{result['schema_version']}`" in result["notes"]
    assert contract_entry == (released["schema_version"] != result["schema_version"])
    assert f"Changes in content `{result['sccg_version']}`" in result["notes"]
    assert "gh attestation verify" in result["notes"]


def test_the_released_schemas_are_every_schema_the_catalogue_schema_refers_to() -> None:
    closure = {path.name for path in schema_closure(ROOT)}
    assert "sccg.full.schema.json" in closure
    for path in schema_closure(ROOT):
        text = (ROOT / path).read_text(encoding="utf-8")
        for target in re.findall(r'"\$ref"\s*:\s*"([^"#]+)', text):
            assert target in closure, f"{path.name} refers to {target}, which the release leaves out"


def _assemble(tmp_path: Path, name: str) -> Path:
    out = tmp_path / name
    assemble(ROOT, out, "0" * 40, None)
    return out


def test_assembled_files_match_their_checksums_and_the_manifest(tmp_path: Path) -> None:
    out = _assemble(tmp_path, "release")
    sums = {}
    for line in (out / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        sums[name] = digest
    assert set(sums) == {path.name for path in out.iterdir()} - {"SHA256SUMS"}
    for name, digest in sums.items():
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest, name
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["catalogue"] == "sccg.full.json"
    for item in manifest["files"]:
        assert (out / item["name"]).read_bytes() == (ROOT / item["source"]).read_bytes()
        assert sums[item["name"]] == item["sha256"]
    catalogue = json.loads((out / "sccg.full.json").read_text(encoding="utf-8"))
    assert manifest["sccg_version"] == catalogue["document"]["sccg_version"]
    assert manifest["schema_version"] == catalogue["document"]["schema_version"]


def test_assembling_twice_gives_the_same_bytes(tmp_path: Path) -> None:
    first, second = _assemble(tmp_path, "one"), _assemble(tmp_path, "two")
    assert sorted(p.name for p in first.iterdir()) == sorted(p.name for p in second.iterdir())
    for path in first.iterdir():
        assert path.read_bytes() == (second / path.name).read_bytes(), path.name
        assert b"\r\n" not in path.read_bytes(), path.name


def test_the_released_catalogue_validates_against_the_released_schemas_alone(tmp_path: Path) -> None:
    out = _assemble(tmp_path, "release")
    schemas = {
        path.name: json.loads(path.read_text(encoding="utf-8"))
        for path in out.glob("*.schema.json")
        if path.name != "data_package_payloads.schema.json"
    }
    registry = Registry().with_resources(
        (name, Resource(schema, specification=DRAFT7)) for name, schema in schemas.items()
    )
    validator = Draft7Validator(schemas["sccg.full.schema.json"], registry=registry)
    catalogue = json.loads((out / "sccg.full.json").read_text(encoding="utf-8"))
    assert [error.message for error in validator.iter_errors(catalogue)] == []


def test_assembly_refuses_a_tag_that_is_not_the_version_and_a_used_directory(tmp_path: Path) -> None:
    with pytest.raises(ReleaseError, match="sccg_version"):
        assemble(ROOT, tmp_path / "wrong", "0" * 40, "9.9.9")
    used = tmp_path / "used"
    used.mkdir()
    (used / "left-over.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ReleaseError, match="not empty"):
        assemble(ROOT, used, "0" * 40, None)
