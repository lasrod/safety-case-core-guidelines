"""The pinned canonical catalogue.

A catalogue directory holds dist/retrieval_manifest.json and exactly the files
its ingestion allowlist names, under their base names: the SCCG repository's
dist/ directory, or the catalog/ directory of a prepared index. Loading reads
nothing else, verifies every file against the manifest's hashes, and refuses a
catalogue that does not match. Records are returned as published; nothing here
rewrites or summarises them.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import IntegrityError, RetrievalError
from .hashing import read_text_lf, sha256_json, sha256_text
from .versions import SUPPORTED_RETRIEVAL_FORMAT_VERSIONS, SUPPORTED_SCHEMA_MAJORS

MANIFEST_NAME = "retrieval_manifest.json"


def anchor_for(guideline_id: str) -> str:
    """The site anchor for a guideline id, as the SCCG site generates it."""
    text = guideline_id.lower().replace("_", " ")
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text).strip("-")


@dataclass(frozen=True)
class Retirement:
    id: str
    title: str
    retired_in: str
    note: str
    replaced_by: tuple[str, ...]


@dataclass(frozen=True)
class Lookup:
    """The outcome of looking up one requested id. Unknown and retired are distinct."""

    requested_id: str
    outcome: str  # found | retired | unknown
    record: dict[str, Any] | None = None
    retirement: Retirement | None = None


@dataclass(frozen=True)
class Scope:
    """What a request may search and cite.

    review: a profile, optionally narrowed to one of its passes; only its
    guidelines are searchable, and only they may carry findings.
    discovery: every active guideline is searchable and none may carry a
    finding, because no profile review is taking place.
    """

    mode: str
    profile_id: str | None
    pass_id: str | None
    eligible_ids: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "profile_id": self.profile_id,
            "pass_id": self.pass_id,
            "eligible_guideline_ids": list(self.eligible_ids),
        }


class Catalog:
    """A verified, read-only view of one published SCCG catalogue."""

    def __init__(self, directory: Path, manifest: dict[str, Any], texts: dict[str, str]) -> None:
        self.directory = directory
        self.manifest = manifest
        self.retrieval: dict[str, Any] = manifest["retrieval"]
        self.texts = texts
        self.sccg_version: str = manifest["sccg_version"]
        self.schema_version: str = manifest["schema_version"]
        self.catalog_id: str = self.retrieval["catalog_id"]
        by_role = {source["role"]: source for source in self.retrieval["canonical_sources"]}
        rules_name = Path(by_role["guidelines"]["path"]).name
        self.records: list[dict[str, Any]] = [
            json.loads(line) for line in texts[rules_name].splitlines() if line.strip()
        ]
        self._by_id = {record["id"]: record for record in self.records}
        self._record_sha256 = {record["id"]: sha256_json(record) for record in self.records}
        review = json.loads(texts[Path(by_role["review_profiles"]["path"]).name])
        packages = json.loads(texts[Path(by_role["data_packages"]["path"]).name])
        prechecks = json.loads(texts[Path(by_role["prechecks"]["path"]).name])
        self.review_registry = review
        self.profiles: dict[str, dict[str, Any]] = {profile["id"]: profile for profile in review["review_profiles"]}
        self.selectable_elements: list[dict[str, Any]] = review["selectable_elements"]
        self.review_pass_instruction: str = review["review_pass_instruction"]
        self.review_pass_merge: str = review["review_pass_merge"]
        self.retired: dict[str, Retirement] = {
            entry["id"]: Retirement(
                id=entry["id"],
                title=entry["title"],
                retired_in=entry["retired_in"],
                note=entry["note"],
                replaced_by=tuple(entry["replaced_by"]),
            )
            for entry in review["retired_guidelines"]
        }
        self.data_packages: dict[str, dict[str, Any]] = {package["id"]: package for package in packages["data_packages"]}
        self.availability_states: list[dict[str, Any]] = packages["availability_states"]
        self.when_unavailable: str = packages["when_unavailable"]
        self.prechecks: list[dict[str, Any]] = prechecks["prechecks"]

    # Loading and verification

    @classmethod
    def load(cls, directory: Path | str) -> Catalog:
        directory = Path(directory)
        manifest_path = directory / MANIFEST_NAME
        if not manifest_path.is_file():
            raise IntegrityError(f"{manifest_path} is missing; a catalogue directory needs its retrieval manifest")
        manifest_text = read_text_lf(manifest_path)
        manifest = json.loads(manifest_text)
        texts = {MANIFEST_NAME: manifest_text}
        retrieval = manifest.get("retrieval")
        if not isinstance(retrieval, dict):
            raise IntegrityError(f"{manifest_path} has no retrieval object")
        major = str(manifest.get("schema_version", "")).split(".", 1)[0]
        if major not in SUPPORTED_SCHEMA_MAJORS:
            raise IntegrityError(
                f"catalogue schema_version {manifest.get('schema_version')!r} is not a supported major "
                f"{SUPPORTED_SCHEMA_MAJORS!r}"
            )
        if retrieval.get("format_version") not in SUPPORTED_RETRIEVAL_FORMAT_VERSIONS:
            raise IntegrityError(
                f"retrieval format {retrieval.get('format_version')!r} is not supported; this package reads "
                f"{SUPPORTED_RETRIEVAL_FORMAT_VERSIONS!r}"
            )
        allowlist = retrieval["ingestion_allowlist"]
        sources = retrieval["canonical_sources"]
        if allowlist != [source["path"] for source in sources]:
            raise IntegrityError("the ingestion allowlist does not name exactly the canonical sources")
        for source in sources:
            name = Path(source["path"]).name
            path = directory / name
            if not path.is_file():
                raise IntegrityError(f"canonical source {source['path']} is missing from {directory}")
            text = read_text_lf(path)
            actual = sha256_text(text)
            if actual != source["sha256"]:
                raise IntegrityError(
                    f"{source['path']} does not match the manifest: sha256 {actual} != {source['sha256']}"
                )
            if "record_count" in source:
                count = sum(1 for line in text.splitlines() if line.strip())
                if count != source["record_count"]:
                    raise IntegrityError(f"{source['path']} has {count} records, the manifest says {source['record_count']}")
            texts[name] = text
        expected_id = sha256_json([{"path": source["path"], "sha256": source["sha256"]} for source in sources])
        if expected_id != retrieval["catalog_id"]:
            raise IntegrityError(f"catalog_id {retrieval['catalog_id']} does not match its sources ({expected_id})")
        catalog = cls(directory, manifest, texts)
        catalog._verify_consistency()
        return catalog

    def _verify_consistency(self) -> None:
        ids = [record["id"] for record in self.records]
        if ids != self.retrieval["active_guideline_ids"]:
            raise IntegrityError("the rule export does not hold exactly the manifest's active guideline ids")
        if len(ids) != self.retrieval["active_guideline_count"]:
            raise IntegrityError("active_guideline_count does not match the rule export")
        if sorted(self.retired) != sorted(self.retrieval["retired_guideline_ids"]):
            raise IntegrityError("retired ids in the profile registry do not match the manifest")
        for record in self.records:
            if record["sccg_version"] != self.sccg_version or record["schema_version"] != self.schema_version:
                raise IntegrityError(f"{record['id']} carries versions that differ from the manifest")
        if self.review_registry["sccg_version"] != self.sccg_version:
            raise IntegrityError("the profile registry is from a different content version")

    def source_names(self) -> list[str]:
        """Base names of every file this catalogue was loaded from, manifest first."""
        return [MANIFEST_NAME] + [Path(source["path"]).name for source in self.retrieval["canonical_sources"]]

    # Records

    @property
    def active_ids(self) -> list[str]:
        return [record["id"] for record in self.records]

    def record(self, guideline_id: str) -> dict[str, Any]:
        return self._by_id[guideline_id]

    def record_sha256(self, guideline_id: str) -> str:
        return self._record_sha256[guideline_id]

    def is_active(self, guideline_id: str) -> bool:
        return guideline_id in self._by_id

    def lookup(self, requested_id: str) -> Lookup:
        """Exact lookup. Never fuzzy: an id that is neither active nor retired is unknown."""
        if requested_id in self._by_id:
            return Lookup(requested_id, "found", record=self._by_id[requested_id])
        if requested_id in self.retired:
            return Lookup(requested_id, "retired", retirement=self.retired[requested_id])
        return Lookup(requested_id, "unknown")

    def core(self, guideline_id: str) -> dict[str, Any]:
        """The published assessment-core projection: fields copied, never summarised."""
        record = self._by_id[guideline_id]
        return {field: record[field] for field in self.retrieval["assessment_core_fields"] if field in record}

    def citation_url(self, guideline_id: str) -> str:
        return self.retrieval["citation"]["url_template"].replace("{anchor}", anchor_for(guideline_id))

    # Profiles and scope

    def element_role_of(self, element: str) -> str:
        for entry in self.selectable_elements:
            if entry["element"] == element:
                return entry["element_role"]
        raise RetrievalError(
            "unknown_element",
            f"{element!r} is not a selectable element",
            {"selectable_elements": [entry["element"] for entry in self.selectable_elements]},
        )

    def profile_element_role(self, profile: dict[str, Any]) -> str:
        return self.element_role_of(profile["applies_to"][0])

    def resolve_profile(
        self,
        profile_id: str | None = None,
        element: str | None = None,
        element_role: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, str]]:
        """Resolve a profile from its id, a selected element, or an element role.

        Several selectors may be given only if they resolve to the same profile.
        """
        resolved: dict[str, str] = {}
        candidates: list[str] = []
        if profile_id is not None:
            if profile_id not in self.profiles:
                raise RetrievalError("unknown_profile", f"{profile_id!r} is not a review profile",
                                     {"profile_ids": list(self.profiles)})
            candidates.append(profile_id)
            resolved["profile_id"] = profile_id
        if element is not None:
            self.element_role_of(element)
            matches = [pid for pid, profile in self.profiles.items() if element in profile["applies_to"]]
            if len(matches) != 1:
                raise RetrievalError("ambiguous_profile_request", f"{element!r} maps to {len(matches)} profiles")
            candidates.append(matches[0])
            resolved["element"] = element
        if element_role is not None:
            matches = [pid for pid, profile in self.profiles.items() if self.profile_element_role(profile) == element_role]
            if not matches:
                raise RetrievalError("unknown_element", f"no profile reviews elements of role {element_role!r}")
            if len(matches) > 1:
                raise RetrievalError("ambiguous_profile_request", f"role {element_role!r} maps to {matches!r}")
            candidates.append(matches[0])
            resolved["element_role"] = element_role
        if not candidates:
            raise RetrievalError("invalid_request", "name a profile_id, an element, or an element_role")
        if len(set(candidates)) != 1:
            raise RetrievalError("ambiguous_profile_request", f"the selectors resolve to different profiles {sorted(set(candidates))!r}")
        return self.profiles[candidates[0]], resolved

    def passes(self, profile_id: str) -> list[dict[str, Any]]:
        return list(self.profiles[profile_id].get("review_passes", []))

    def render_pass_instruction(self, question: str) -> str:
        """review_pass_instruction with {question} replaced, to be sent verbatim."""
        return self.review_pass_instruction.replace("{question}", question, 1)

    def owning_pass(self, profile_id: str, guideline_id: str) -> str | None:
        for entry in self.passes(profile_id):
            if guideline_id in entry["guideline_ids"]:
                return entry["id"]
        return None

    def scope(self, profile_id: str | None, pass_id: str | None = None) -> Scope:
        if profile_id is None:
            if pass_id is not None:
                raise RetrievalError("invalid_request", "a pass_id needs the profile_id it belongs to")
            return Scope("discovery", None, None, tuple(self.active_ids))
        if profile_id not in self.profiles:
            raise RetrievalError("unknown_profile", f"{profile_id!r} is not a review profile",
                                 {"profile_ids": list(self.profiles)})
        profile = self.profiles[profile_id]
        if pass_id is None:
            return Scope("review", profile_id, None, tuple(profile["guideline_ids"]))
        for entry in self.passes(profile_id):
            if entry["id"] == pass_id:
                return Scope("review", profile_id, pass_id, tuple(entry["guideline_ids"]))
        raise RetrievalError(
            "unknown_pass",
            f"{pass_id!r} is not a pass of {profile_id}",
            {"pass_ids": [entry["id"] for entry in self.passes(profile_id)]},
        )

    def guideline_scope(self, scope: Scope, guideline_id: str) -> dict[str, Any]:
        """Whether a finding may be reported under this guideline in this scope.

        A guideline outside the requested pass or profile may still be read, for
        its distinction notes, but it is interpretation-only: fetching it does not
        authorise a finding under its id.
        """
        if scope.mode == "discovery":
            return {"in_scope": True, "eligible_for_findings": False, "role": "discovery",
                    "pass_id": None, "owning_pass_id": None}
        assert scope.profile_id is not None
        in_scope = guideline_id in scope.eligible_ids
        owning = self.owning_pass(scope.profile_id, guideline_id)
        return {
            "in_scope": in_scope,
            "eligible_for_findings": in_scope,
            "role": "assessable" if in_scope else "interpretation_only",
            "pass_id": scope.pass_id,
            "owning_pass_id": owning,
        }

    def neighbours(self, scope: Scope, guideline_id: str) -> list[dict[str, Any]]:
        """Each distinction note's neighbour, and whether it is in scope.

        The notes themselves stay in the record unchanged.
        """
        result = []
        for entry in self._by_id[guideline_id].get("distinguish_from", []):
            neighbour_scope = self.guideline_scope(scope, entry["id"])
            result.append({
                "id": entry["id"],
                "in_scope": neighbour_scope["in_scope"],
                "role": neighbour_scope["role"],
                "owning_pass_id": neighbour_scope["owning_pass_id"],
            })
        return result
