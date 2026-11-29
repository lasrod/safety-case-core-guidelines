"""Loading evaluation suites, with the split guard and the input allowlist.

The test split is reserved for the frozen comparison: loading it needs
final=True, and every run records the split it used.

A review case's labels never reach a reviewing model. review_input() is the
only way a runner obtains what it may send, and it copies an explicit
allowlist of keys from the case's input.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..hashing import sha256_json

# The keys of a review case's input that may reach a reviewing model.
REVIEW_INPUT_ALLOWLIST = ("profile_id", "scope", "element", "packages", "review_intent")


class SplitGuardError(Exception):
    """The reserved test split was requested without final=True."""


@dataclass(frozen=True)
class Suite:
    suite_id: str
    kind: str
    split: str
    cases: list[dict[str, Any]]
    path: Path

    @property
    def cases_sha256(self) -> str:
        return sha256_json(self.cases)

    def record(self) -> dict[str, Any]:
        return {
            "id": self.suite_id,
            "split": self.split,
            "case_ids": [case["id"] for case in self.cases],
            "cases_sha256": self.cases_sha256,
            "adjudicated_case_count": sum(1 for case in self.cases
                                          if case["provenance"]["adjudication_status"] == "adjudicated"),
        }


def load_suite(path: Path | str, *, final: bool = False) -> Suite:
    path = Path(path)
    definition = json.loads(path.read_text(encoding="utf-8"))
    if definition["split"] == "test" and not final:
        raise SplitGuardError(
            f"{definition['suite_id']} is the reserved test split; pass final=True (--final) only for the frozen "
            "comparison, as PROTOCOL.md requires"
        )
    root = path.parent.parent
    cases: list[dict[str, Any]] = []
    for pattern in definition["files"]:
        for file in sorted(root.glob(pattern)):
            text = file.read_text(encoding="utf-8")
            if file.suffix == ".jsonl":
                cases.extend(json.loads(line) for line in text.splitlines() if line.strip())
            else:
                cases.append(json.loads(text))
    for case in cases:
        if case["kind"] != definition["kind"] or case["split"] != definition["split"]:
            raise ValueError(f"{case['id']} does not belong in {definition['suite_id']}")
    return Suite(definition["suite_id"], definition["kind"], definition["split"], cases, path)


def review_input(case: dict[str, Any]) -> dict[str, Any]:
    """What a reviewing model may see of a review case: allowlisted input keys only."""
    source = case["input"]
    return {key: copy.deepcopy(source[key]) for key in REVIEW_INPUT_ALLOWLIST if key in source}


def resolve_field(record: dict[str, Any], path: str) -> list[str]:
    """Strings at a dotted path of a record, stepping through lists."""
    values: list[Any] = [record]
    for part in path.split("."):
        stepped: list[Any] = []
        for value in values:
            items = value if isinstance(value, list) else [value]
            for item in items:
                if isinstance(item, dict) and part in item:
                    stepped.append(item[part])
        values = stepped
    texts: list[str] = []
    for value in values:
        if isinstance(value, list):
            texts.extend(str(item) for item in value)
        else:
            texts.append(str(value))
    return texts
