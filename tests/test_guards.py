"""Edits a contributor could make, and whether validation lets them through.

Each test edits authored content in a disposable copy, regenerates every
output, and runs the validator. The negative cases are edits that passed
validation at 0.11.0; the positive controls show that the guards still let an
intended, versioned change through.
"""
from __future__ import annotations

import json
import shutil

from conftest import Repo

STRATEGY_TRIGGER = "The selected claim has at least one supporting child claim (sub-claim)"


def assert_rejected(repo: Repo, *expected: str, args: tuple[str, ...] = ()) -> str:
    result = repo.validate(*args)
    assert result.returncode != 0, f"validation passed but should have failed:\n{result.stdout}"
    for text in expected:
        assert text in result.stderr, f"{text!r} not in:\n{result.stderr}"
    return result.stderr


def assert_accepted(repo: Repo, *args: str) -> None:
    result = repo.validate(*args)
    assert result.returncode == 0, result.stderr


def test_released_catalogue_validates(repo: Repo) -> None:
    assert_accepted(repo)


# Positive control: this was already caught before these guards existed.
def test_unknown_guideline_in_a_profile_is_rejected(repo: Repo) -> None:
    repo.replace("content/tool_support/review_profiles.yaml", "\n  - SU.10\n", "\n  - SU.99\n")
    repo.build()
    assert_rejected(repo, "'SU.99' is not defined")


def test_guideline_in_no_profile_is_rejected(repo: Repo) -> None:
    repo.replace("content/tool_support/review_profiles.yaml", "\n  - SU.10\n", "\n")
    repo.bump_sccg_version("0.99.0")
    repo.build()
    assert_rejected(repo, "SU.10 is applied by no review profile")


def test_unversioned_behaviour_change_is_rejected(repo: Repo) -> None:
    _two_sub_claims(repo)
    repo.build()
    stderr = assert_rejected(repo, "the catalogue changed but sccg_version is still")
    assert "prechecks: check-explicit-strategy" in stderr


def _two_sub_claims(repo: Repo) -> None:
    repo.replace(
        "content/tool_support/prechecks.yaml",
        STRATEGY_TRIGGER,
        "The selected claim has at least two supporting child claims (sub-claims)",
    )


def test_versioned_and_explained_behaviour_change_is_accepted(repo: Repo) -> None:
    _two_sub_claims(repo)
    repo.add_changelog_entry("content", "0.99.0", "`check-explicit-strategy` now needs two sub-claims.")
    repo.bump_sccg_version("0.99.0")
    repo.build()
    assert_accepted(repo)


def test_versioned_change_without_a_changelog_entry_is_rejected(repo: Repo) -> None:
    _two_sub_claims(repo)
    repo.bump_sccg_version("0.99.0")
    repo.build()
    assert_rejected(repo, "has no changelog entry starting", "Changes in content `0.99.0`", "check-explicit-strategy")


def test_change_the_changelog_entry_does_not_name_is_rejected(repo: Repo) -> None:
    _two_sub_claims(repo)
    repo.replace("content/guidelines/EV.yaml", "title: Cite fixed evidence, not live mutable content", "title: Cite fixed evidence, never live content")
    repo.add_changelog_entry("content", "0.99.0", "`check-explicit-strategy` now needs two sub-claims.")
    repo.bump_sccg_version("0.99.0")
    repo.build()
    # Only the change the entry leaves out is reported.
    assert_rejected(repo, "does not name EV.8. Say what changed")


def test_contract_change_needs_a_contract_changelog_entry(repo: Repo) -> None:
    old = repo.schema_version()
    major, minor, _ = old.split(".")
    new = f"{major}.{int(minor) + 1}.0"
    for path in sorted((repo.path / "schemas").glob("*.json")) + sorted((repo.path / "content").rglob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(f"schema_version: {old}", f"schema_version: {new}").replace(f'"const": "{old}"', f'"const": "{new}"'), encoding="utf-8")
    repo.build()
    assert_rejected(repo, f"no changelog entry starting \"Changes in contract `{new}`")


def test_version_may_not_go_backwards(repo: Repo) -> None:
    repo.bump_sccg_version("0.0.1")
    repo.build()
    assert_rejected(repo, "is older than the released")


def test_changed_retired_id_is_rejected(repo: Repo) -> None:
    repo.replace("content/sccg.yaml", "- id: AR.3\n", "- id: AR.99\n")
    repo.bump_sccg_version("0.99.0")
    repo.build()
    assert_rejected(repo, "retired guideline AR.3 is no longer listed as retired")


def test_duplicate_yaml_key_is_rejected(repo: Repo) -> None:
    version = repo.sccg_version()
    repo.replace(
        "content/sccg.yaml",
        f"\nsccg_version: {version}\n",
        f"\nsccg_version: 0.10.0\nsccg_version: {version}\n",
    )
    repo.build()
    stderr = assert_rejected(repo, "found duplicate key 'sccg_version'", "content/sccg.yaml")
    assert "line 2" in stderr or "first defined on line 2" in stderr


def test_published_schema_change_needs_a_schema_version(repo: Repo) -> None:
    path = "schemas/prechecks.schema.json"
    schema = json.loads(repo.read(path))
    schema["title"] = schema.get("title", "") + " (edited)"
    repo.write(path, json.dumps(schema, indent=2) + "\n")
    repo.build()
    assert_rejected(repo, "published schemas changed but schema_version is still", "prechecks.schema.json")


def test_missing_release_tag_is_reported(untagged_repo: Repo) -> None:
    assert_rejected(untagged_repo, "no release tag is reachable from HEAD")
    assert_accepted(untagged_repo, "--no-release-check")


def test_clean_build_reproduces_tracked_outputs(repo: Repo) -> None:
    """Deleting every generated output and rebuilding gives back the same bytes, twice."""
    generated = ["dist", "generated", "_data"]
    originals = {
        path.relative_to(repo.path): path.read_bytes()
        for entry in generated
        for path in (repo.path / entry).rglob("*")
        if path.is_file()
    }
    originals[repo.path.joinpath("index.md").relative_to(repo.path)] = (repo.path / "index.md").read_bytes()
    for entry in generated:
        shutil.rmtree(repo.path / entry)
    for _ in range(2):
        repo.build()
        rebuilt = {relative: (repo.path / relative).read_bytes() for relative in originals if (repo.path / relative).exists()}
        missing = sorted(str(relative) for relative in originals if relative not in rebuilt)
        changed = sorted(str(relative) for relative in rebuilt if rebuilt[relative] != originals[relative])
        assert not missing and not changed, f"missing: {missing}, changed: {changed}"
    assert_accepted(repo)


def test_a_file_left_in_dist_is_rejected(repo: Repo) -> None:
    """dist/ holds only what the contract publishes; a stale per-concern file would look published."""
    repo.write("dist/review_profiles.json", "{}\n")
    assert_rejected(repo, "review_profiles.json is not published by this contract")
    repo.run("build_dist.py")
    assert not (repo.path / "dist" / "review_profiles.json").exists()
    assert_accepted(repo)
