"""Shared fixtures: a disposable copy of the repository, released and tagged.

Most tests here edit authored content the way a contributor would, rebuild
every generated output, and run the validator. Rebuilding matters: an edit that
is caught only because a generated file is stale is caught by CI's diff check
already, and says nothing about whether the validator understands the change.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

# Everything the build and validation scripts read or write.
REPO_ENTRIES = [
    "_config.yml",
    "_data",
    "_includes",
    "_layouts",
    "assets",
    "content",
    "dist",
    "docs",
    "generated",
    "index.md",
    "schemas",
    "scripts",
    "templates",
    "requirements.txt",
    "tool-integration.md",
]
BUILD_SCRIPTS = ["build_dist.py", "build_site.py", "check_coverage.py"]
GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "sccg-tests",
    "GIT_AUTHOR_EMAIL": "sccg-tests@example.invalid",
    "GIT_COMMITTER_NAME": "sccg-tests",
    "GIT_COMMITTER_EMAIL": "sccg-tests@example.invalid",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def git(path: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
        cwd=path,
        env=GIT_ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout


@dataclass
class Repo:
    path: Path

    def read(self, relative: str) -> str:
        return (self.path / relative).read_text(encoding="utf-8")

    def write(self, relative: str, text: str) -> None:
        (self.path / relative).write_text(text, encoding="utf-8")

    def replace(self, relative: str, old: str, new: str) -> None:
        """Replace text that must occur exactly once, so a test cannot edit the wrong place."""
        text = self.read(relative)
        count = text.count(old)
        assert count == 1, f"{old!r} occurs {count} times in {relative}"
        self.write(relative, text.replace(old, new))

    def run(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.path / "scripts" / script), *args],
            cwd=self.path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def build(self) -> None:
        """Regenerate every output. A build may fail on broken content; validation then reports it."""
        for script in BUILD_SCRIPTS:
            self.run(script)

    def validate(self, *args: str) -> subprocess.CompletedProcess[str]:
        return self.run("validate.py", *args)

    def bump_sccg_version(self, new: str) -> None:
        old = self.sccg_version()
        self.replace("content/sccg.yaml", f"\nsccg_version: {old}\n", f"\nsccg_version: {new}\n")

    def add_changelog_entry(self, kind: str, version: str, text: str) -> None:
        """Add a tool-integration.md changelog entry above the newest one."""
        relative = "tool-integration.md"
        document = self.read(relative)
        at = document.index("\nChanges in ") + 1
        previous = self.sccg_version() if kind == "content" else self.schema_version()
        entry = f"Changes in {kind} `{version}`, from `{previous}`: {text}\n\n"
        self.write(relative, document[:at] + entry + document[at:])

    def schema_version(self) -> str:
        for line in self.read("content/sccg.yaml").splitlines():
            if line.startswith("schema_version:"):
                return line.split(":", 1)[1].strip()
        raise AssertionError("content/sccg.yaml has no schema_version")

    def sccg_version(self) -> str:
        for line in self.read("content/sccg.yaml").splitlines():
            if line.startswith("sccg_version:"):
                return line.split(":", 1)[1].strip()
        raise AssertionError("content/sccg.yaml has no sccg_version")


def _copy_entries(source: Path, target: Path) -> None:
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for entry in REPO_ENTRIES:
        origin = source / entry
        if origin.is_dir():
            shutil.copytree(origin, target / entry, ignore=ignore)
        elif origin.exists():
            shutil.copy2(origin, target / entry)


@pytest.fixture(scope="session")
def released_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The working tree, committed and tagged as the release of its own sccg_version.

    The tag stands in for the last trusted release, so every test starts from
    a catalogue that matches its release exactly.
    """
    path = tmp_path_factory.mktemp("released")
    _copy_entries(ROOT, path)
    git(path, "init", "-q", "-b", "main")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "release")
    git(path, "tag", Repo(path).sccg_version())
    return path


@pytest.fixture
def repo(released_repo: Path, tmp_path: Path) -> Repo:
    """A fresh, writable copy of the released repository for one test."""
    target = tmp_path / "repo"
    shutil.copytree(released_repo, target)
    return Repo(target)


@pytest.fixture
def untagged_repo(tmp_path: Path) -> Repo:
    """A copy with git history but no release tag."""
    target = tmp_path / "untagged"
    target.mkdir()
    _copy_entries(ROOT, target)
    git(target, "init", "-q", "-b", "main")
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "no release")
    return Repo(target)
