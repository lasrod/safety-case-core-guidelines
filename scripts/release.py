#!/usr/bin/env python3
"""Prepare a release: check the version, write the notes, assemble the files.

Used by .github/workflows/release.yml, and runnable locally to see what a
release of the current commit would contain.

    python scripts/release.py check [--tag X.Y.Z] [--notes FILE]
    python scripts/release.py assemble --out DIR --commit SHA [--tag X.Y.Z]

`check` holds the release to what validation already enforces for every
change, plus what only a release needs:

- the tag (when given) is the catalogue's `sccg_version`, as x.y.z;
- tool-integration.md has a changelog entry for that content version, and
  for the contract version when it differs from the previous release's;
- the notes are those entries, so a release says what it changed.

`assemble` writes the release's files to DIR: the catalogue, the generated
payload and review result schemas, the schemas that validate the catalogue (flat, as their
relative $refs expect), `manifest.json` and `SHA256SUMS`. The manifest has no
time in it: assembling the same commit twice gives the same bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from release_diff import changelog_entry  # noqa: E402
from release_guard import RELEASE_TAG_RE  # noqa: E402
from sccg_common import parse_json  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = Path("dist/sccg.full.json")
PAYLOAD_SCHEMA = Path("dist/data_package_payloads.schema.json")
RESULT_SCHEMA = Path("dist/review_result.schema.json")
CATALOGUE_SCHEMA = Path("schemas/sccg.full.schema.json")
CHANGELOG = Path("tool-integration.md")
REPOSITORY = "lasrod/safety-case-core-guidelines"


class ReleaseError(Exception):
    pass


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout.strip()


def read_versions(root: Path) -> dict[str, str]:
    document = parse_json((root / CATALOGUE).read_text(encoding="utf-8"), CATALOGUE.as_posix())["document"]
    return {"sccg_version": document["sccg_version"], "schema_version": document["schema_version"]}


def previous_release(root: Path, version: str) -> str | None:
    """The nearest x.y.z tag reachable from HEAD other than `version` itself."""
    try:
        tag = _git(
            root, "describe", "--tags", "--abbrev=0",
            "--match", "[0-9]*.[0-9]*.[0-9]*", "--exclude", version, "HEAD",
        )
    except subprocess.CalledProcessError:
        return None
    return tag if RELEASE_TAG_RE.match(tag) else None


def _released_schema_version(root: Path, ref: str) -> str:
    text = _git(root, "show", f"{ref}:{CATALOGUE.as_posix()}")
    return parse_json(text, f"{ref}:{CATALOGUE.as_posix()}")["document"]["schema_version"]


def check(root: Path, tag: str | None = None) -> dict[str, Any]:
    """The release's versions and notes, or ReleaseError saying why not."""
    versions = read_versions(root)
    version = versions["sccg_version"]
    if not RELEASE_TAG_RE.match(version):
        raise ReleaseError(f"sccg_version {version!r} is not x.y.z")
    if tag is not None and tag != version:
        raise ReleaseError(f"the tag is {tag}, but the catalogue's sccg_version is {version}")
    previous = previous_release(root, version)
    changelog = (root / CHANGELOG).read_text(encoding="utf-8")
    entries = []
    if previous is not None and _released_schema_version(root, previous) != versions["schema_version"]:
        contract = changelog_entry(changelog, "contract", versions["schema_version"])
        if contract is None:
            raise ReleaseError(
                f"{CHANGELOG} has no changelog entry for contract {versions['schema_version']}"
            )
        entries.append(contract.strip())
    content = changelog_entry(changelog, "content", version)
    if content is None:
        raise ReleaseError(f"{CHANGELOG} has no changelog entry for content {version}")
    entries.append(content.strip())
    return {**versions, "previous_release": previous, "notes": render_notes(versions, previous, entries)}


def render_notes(versions: dict[str, str], previous: str | None, entries: list[str]) -> str:
    version = versions["sccg_version"]
    lines = [
        f"Content `{version}`, contract `{versions['schema_version']}`"
        + (f", from `{previous}`." if previous else "."),
        "",
        *[part for entry in entries for part in (entry, "")],
        "### Verifying the files",
        "",
        "Each file carries a build provenance attestation signed with this repository's release workflow "
        "identity. To check one before loading it:",
        "",
        "```",
        f"gh attestation verify sccg.full.json --repo {REPOSITORY} \\",
        f"  --signer-workflow {REPOSITORY}/.github/workflows/release.yml --source-ref refs/tags/{version}",
        "sha256sum --strict -c SHA256SUMS",
        "```",
        "",
        "`manifest.json` gives each file's SHA-256 and the commit it was built from.",
        "",
    ]
    return "\n".join(lines)


def schema_closure(root: Path, start: Path = CATALOGUE_SCHEMA) -> list[Path]:
    """`start` and every schema it reaches by a relative file $ref, sorted."""
    seen: set[Path] = set()
    pending = [start]
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        text = (root / path).read_text(encoding="utf-8")
        for ref in re.findall(r'"\$ref"\s*:\s*"([^"#]+)', text):
            target = path.parent / ref
            if not (root / target).is_file():
                raise ReleaseError(f"{path} refers to {ref}, which is not there")
            pending.append(target)
    return sorted(seen)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assemble(root: Path, out: Path, commit: str, tag: str | None = None) -> dict[str, Any]:
    """Write the release's files to `out` and return the manifest."""
    versions = read_versions(root)
    if tag is not None and tag != versions["sccg_version"]:
        raise ReleaseError(f"the tag is {tag}, but the catalogue's sccg_version is {versions['sccg_version']}")
    sources = [CATALOGUE, PAYLOAD_SCHEMA, RESULT_SCHEMA, *schema_closure(root)]
    names = [source.name for source in sources]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ReleaseError(f"two release files would share a name: {', '.join(duplicates)}")
    if out.exists() and any(out.iterdir()):
        raise ReleaseError(f"{out} is not empty")
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for source in sources:
        target = out / source.name
        shutil.copyfile(root / source, target)
        files.append({
            "name": source.name,
            "source": source.as_posix(),
            "sha256": _sha256(target),
            "bytes": target.stat().st_size,
        })
    manifest = {
        "name": "Safety Case Core Guidelines",
        "repository": f"https://github.com/{REPOSITORY}",
        **versions,
        "tag": tag,
        "commit": commit,
        "previous_release": previous_release(root, versions["sccg_version"]),
        "catalogue": CATALOGUE.name,
        "requirements_sha256": _sha256(root / "requirements.txt"),
        "files": files,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    listed = sorted([*files, {"name": "manifest.json", "sha256": _sha256(out / "manifest.json")}], key=lambda f: f["name"])
    (out / "SHA256SUMS").write_text("".join(f"{f['sha256']}  {f['name']}\n" for f in listed), encoding="utf-8", newline="\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    check_parser = commands.add_parser("check", help="check the version and write the notes")
    check_parser.add_argument("--tag", help="the pushed tag; omit for a dry run")
    check_parser.add_argument("--notes", type=Path, help="write the release notes here")
    check_parser.add_argument("--github-output", type=Path, help="append version=... lines here")
    assemble_parser = commands.add_parser("assemble", help="write the release's files")
    assemble_parser.add_argument("--out", type=Path, required=True)
    assemble_parser.add_argument("--commit", required=True)
    assemble_parser.add_argument("--tag")
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            result = check(ROOT, args.tag)
            if args.notes:
                args.notes.write_text(result["notes"], encoding="utf-8", newline="\n")
            if args.github_output:
                with args.github_output.open("a", encoding="utf-8", newline="\n") as output:
                    output.write(f"version={result['sccg_version']}\n")
                    output.write(f"schema-version={result['schema_version']}\n")
                    output.write(f"previous-release={result['previous_release'] or ''}\n")
            print(
                f"Release {result['sccg_version']} (contract {result['schema_version']}), "
                f"previous release {result['previous_release'] or 'none'}"
            )
        else:
            manifest = assemble(ROOT, args.out, args.commit, args.tag)
            for item in manifest["files"]:
                print(f"{item['sha256']}  {item['name']}")
    except ReleaseError as error:
        sys.stderr.write(f"Release check FAILED: {error}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
