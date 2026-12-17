"""Compare the catalogue with the last release, so that no change ships unversioned.

A tool, and every review that cites SCCG, identifies the guidance it used by
`sccg_version`, and the contract it reads by `schema_version`. Two different
catalogues published under the same version pair would make that citation
ambiguous. These checks hold the built catalogue to the last release tag:

- If anything in the catalogue changed, `sccg_version` must have moved on.
- If any published schema changed, `schema_version` must have moved on.
- Neither version may go backwards.
- Ids that findings and tools cite never disappear: an active guideline is
  either still active or retired, and a retired id stays retired. Within one
  `schema_version` major, profile, data package, pre-check and check ids stay
  too, as tool-integration.md promises.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from sccg_common import DuplicateKeyError, parse_json

RELEASE_TAG_RE = re.compile(r"^\d+\.\d+\.\d+$")
VERSION_KEYS = ("schema_version", "sccg_version")
FULL_JSON = "dist/sccg.full.json"


class ReleaseRefError(RuntimeError):
    """The last release could not be read from git."""


def _git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except FileNotFoundError as error:
        raise ReleaseRefError("git is not installed") from error
    if result.returncode != 0:
        raise ReleaseRefError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def find_release_ref(root: Path) -> str:
    """The most recent release tag (x.y.z) reachable from HEAD."""
    try:
        tag = _git(root, "describe", "--tags", "--abbrev=0", "--match", "[0-9]*.[0-9]*.[0-9]*", "HEAD").strip()
    except ReleaseRefError as error:
        raise ReleaseRefError(
            f"no release tag is reachable from HEAD ({error}). Fetch the tags (git fetch --tags, or "
            "fetch-depth: 0 in CI), name a release with --release-ref, or skip this check with "
            "--no-release-check in a checkout that has no history"
        ) from None
    if not RELEASE_TAG_RE.match(tag):
        raise ReleaseRefError(f"the nearest tag {tag!r} is not a release version")
    return tag


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def _without_versions(full: dict[str, Any]) -> dict[str, Any]:
    stripped = {key: value for key, value in full.items() if key not in VERSION_KEYS}
    stripped["document"] = {
        key: value for key, value in full.get("document", {}).items() if key not in VERSION_KEYS
    }
    return stripped


def _describe_differences(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Name what changed: top-level sections, and for id-keyed lists the ids."""
    lines = []
    for key in sorted(set(old) | set(new)):
        if old.get(key) == new.get(key):
            continue
        before, after = old.get(key), new.get(key)
        if isinstance(before, list) and isinstance(after, list) and all(
            isinstance(item, dict) and "id" in item for item in before + after
        ):
            old_by_id = {item["id"]: item for item in before}
            new_by_id = {item["id"]: item for item in after}
            changed = sorted(
                item_id
                for item_id in set(old_by_id) | set(new_by_id)
                if old_by_id.get(item_id) != new_by_id.get(item_id)
            )
            order_only = not changed
            lines.append(f"{key}: " + ("order changed" if order_only else ", ".join(changed)))
        else:
            lines.append(key)
    return lines


def _ids(full: dict[str, Any], key: str) -> set[str]:
    return {entry["id"] for entry in full.get(key, [])}


def _check_ids(full: dict[str, Any]) -> set[str]:
    return {
        check["id"]
        for guideline in full.get("guidelines", [])
        for check in guideline.get("tool", {}).get("suggested_checks", [])
    }


def compare_with_release(
    root: Path,
    current_full_text: str,
    current_schemas: dict[str, str],
    ref: str,
) -> list[str]:
    """Errors for every way the current catalogue breaks faith with release `ref`."""
    errors: list[str] = []
    label = f"[release {ref}]"
    try:
        baseline = parse_json(_git(root, "show", f"{ref}:{FULL_JSON}"), f"{ref}:{FULL_JSON}")
    except (ReleaseRefError, DuplicateKeyError, json.JSONDecodeError) as error:
        return [f"{label} cannot read {FULL_JSON} at {ref}: {error}"]
    current = json.loads(current_full_text)

    old_sccg, new_sccg = baseline["sccg_version"], current["sccg_version"]
    old_schema, new_schema = baseline["schema_version"], current["schema_version"]
    if _version(new_sccg) < _version(old_sccg):
        errors.append(f"{label} sccg_version {new_sccg} is older than the released {old_sccg}")
    if _version(new_schema) < _version(old_schema):
        errors.append(f"{label} schema_version {new_schema} is older than the released {old_schema}")

    # Content: anything a tool reads, other than the versions themselves.
    old_content, new_content = _without_versions(baseline), _without_versions(current)
    if old_content != new_content and new_sccg == old_sccg:
        changes = "; ".join(_describe_differences(old_content, new_content))
        errors.append(
            f"{label} the catalogue changed but sccg_version is still {new_sccg}, so two different "
            f"catalogues would carry one version. Changed: {changes}. Raise sccg_version in "
            "content/sccg.yaml and record the change in the tool-integration.md changelog"
        )

    # Contract: the published schemas.
    if new_schema == old_schema:
        released = [
            name
            for name in _git(root, "ls-tree", "--name-only", f"{ref}:schemas").split()
            if name.endswith(".json")
        ]
        changed = []
        for name in released:
            old_text = _git(root, "show", f"{ref}:schemas/{name}")
            new_text = current_schemas.get(name)
            if new_text is None:
                changed.append(f"{name} (removed)")
            elif json.loads(old_text) != json.loads(new_text):
                changed.append(name)
        if changed:
            errors.append(
                f"{label} published schemas changed but schema_version is still {new_schema}: "
                f"{', '.join(changed)}. Raise schema_version (major if a consumer may need to change "
                "code, minor if the contract only gains keys or fields)"
            )

    # Ids that findings cite never vanish, in any version.
    active_now, retired_now = _ids(current, "guidelines"), _ids(current, "retired_guidelines")
    for guideline_id in sorted(_ids(baseline, "guidelines") - active_now - retired_now):
        errors.append(
            f"{label} guideline {guideline_id} disappeared: retire it in content/sccg.yaml instead, so "
            "that findings citing it still resolve"
        )
    for guideline_id in sorted(_ids(baseline, "retired_guidelines") - retired_now):
        errors.append(
            f"{label} retired guideline {guideline_id} is no longer listed as retired; a retired id stays "
            "retired, with its anchor, for good"
        )

    # Ids a tool may rely on within one contract major.
    if _version(new_schema)[0] == _version(old_schema)[0]:
        kinds = [
            ("review profile", _ids(baseline, "review_profiles"), _ids(current, "review_profiles")),
            ("data package", _ids(baseline, "data_packages"), _ids(current, "data_packages")),
            ("pre-check", _ids(baseline, "prechecks"), _ids(current, "prechecks")),
            ("check", _check_ids(baseline), _check_ids(current)),
        ]
        for kind, before, after in kinds:
            for missing in sorted(before - after):
                errors.append(
                    f"{label} {kind} id {missing!r} was removed within schema major "
                    f"{_version(new_schema)[0]}; ids are stable within a major"
                )
    return errors
