"""Build deterministic tool-facing SCCG distribution artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from sccg_common import (
    DIST,
    json_text,
    jsonl_text,
    load_content_model,
    public_model,
    write_if_changed,
    yaml_text,
)


# Experimental sectioned retrieval (docs/adr/0001-guideline-retrieval.md). The
# section vocabulary is part of the published contract, so a retrieval builder
# reads it from dist/retrieval_manifest.json instead of keeping its own copy.
RETRIEVAL_FORMAT_VERSION = "1.0.0"
SITE_URL = "https://lasrod.github.io/safety-case-core-guidelines/"

# The only files a retrieval index may ingest. Evaluation cases, labels, model
# findings, and reports are never in this list.
RETRIEVAL_SOURCES = [
    ("dist/sccg.rules.jsonl", "guidelines", "application/jsonl"),
    ("dist/review_profiles.json", "review_profiles", "application/json"),
    ("dist/data_packages.json", "data_packages", "application/json"),
    ("dist/prechecks.json", "prechecks", "application/json"),
]

# Each section is embedded with the guideline id and title in front and its
# label after them, so an example of a defect can never be read as guidance.
RETRIEVAL_RECORD_SECTIONS = [
    {
        "id": "criterion",
        "kind": "criterion",
        "label": "Criterion",
        "fields": [
            {"path": "statement", "label": "Statement"},
            {"path": "short_rule", "label": "Rule"},
        ],
    },
    {
        "id": "rationale",
        "kind": "interpretation",
        "label": "Rationale",
        "fields": [{"path": "rationale", "label": "Why"}],
    },
    {
        "id": "review_prompts",
        "kind": "review_questions",
        "label": "Review questions",
        "fields": [{"path": "review_prompts", "label": "Ask"}],
    },
    {
        "id": "example_defect",
        "kind": "example_of_defect",
        "label": "Example of a defect, which does not satisfy this guideline",
        "fields": [
            {"path": "examples.bad", "label": "Defective text"},
            {"path": "examples.problem", "label": "Problem"},
        ],
    },
    {
        "id": "example_acceptable",
        "kind": "example_of_acceptable_argument",
        "label": "Example of an acceptable argument, which satisfies this guideline",
        "fields": [{"path": "examples.good", "label": "Acceptable text"}],
    },
    {
        "id": "distinction",
        "kind": "distinction",
        "label": "Distinction from a neighbouring guideline",
        "per_item": "distinguish_from",
        "item_key": "id",
        "fields": [{"path": "distinguish_from[].note", "label": "Which to cite"}],
    },
    {
        "id": "tool_guidance",
        "kind": "tool_guidance",
        "label": "Tool guidance",
        "fields": [
            {"path": "tool.detection_hints", "label": "Detection hint"},
            {"path": "tool.suggested_checks[].description", "label": "Suggested check"},
            {"path": "tool.markers[].terms", "label": "Lexical markers"},
            {"path": "tool.thresholds[].note", "label": "Threshold"},
            {"path": "tool.repair[].statement", "label": "Repair"},
        ],
    },
]

# Fields that are returned in every record but deliberately not embedded. A
# prefix covers everything beneath it. Validation requires every field of every
# rule row to be either embedded by a section or listed here.
RETRIEVAL_EXCLUDED_FIELDS = [
    {"path": "id", "reason": "Carried in every section's heading and payload."},
    {"path": "title", "reason": "Carried in every section's heading."},
    {"path": "category", "reason": "Carried in the payload; a filter, not text."},
    {"path": "schema_version", "reason": "Provenance, carried in the payload."},
    {"path": "sccg_version", "reason": "Provenance, carried in the payload."},
    {"path": "references", "reason": "Source citations; returned in the record."},
    {"path": "reference_source_ids", "reason": "Source citations; returned in the record."},
    {
        "path": "review_profile_ids",
        "reason": "Scope is decided from the profile registry, not from text similarity.",
    },
    {
        "path": "data_package_ids",
        "reason": "The union of packages over every profile applying the guideline: discovery metadata, not a per-guideline minimum context. A review uses its profile's packages.",
    },
    {"path": "distinguish_from[].id", "reason": "Carried as the distinction section's identity."},
    {"path": "tool.applicable_elements", "reason": "Element names; profile resolution uses selectable_elements."},
    {"path": "tool.suggested_checks[].id", "reason": "Stable identifiers; returned in the record."},
    {"path": "tool.markers[].kind", "reason": "Identifiers; returned in the record."},
    {"path": "tool.markers[].effect", "reason": "Structured value; returned in the record."},
    {"path": "tool.thresholds[].id", "reason": "Identifiers; returned in the record."},
    {"path": "tool.thresholds[].value", "reason": "Structured value; returned in the record."},
    {"path": "tool.thresholds[].unit", "reason": "Structured value; returned in the record."},
    {"path": "tool.repair[].action", "reason": "Structured value; returned in the record."},
    {"path": "tool.repair[].element_role", "reason": "Structured value; returned in the record."},
    {"path": "tool.repair[].attach_to", "reason": "Structured value; returned in the record."},
]

# The exact projection a coverage-completion step may deliver in place of a
# full record. Fields are copied, never summarised.
RETRIEVAL_ASSESSMENT_CORE_FIELDS = [
    "id",
    "category",
    "title",
    "statement",
    "short_rule",
    "review_prompts",
    "distinguish_from",
]


def text_sha256(text: str) -> str:
    """SHA-256 of a generated file's text as UTF-8 with LF line endings.

    Generated text always uses LF. A checkout may store the file with CRLF, so
    a consumer hashes the text after universal-newline decoding, never the raw
    bytes on disk.
    """
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _canonical_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def build_retrieval(model: dict[str, Any], source_texts: dict[str, str]) -> dict[str, Any]:
    """The `retrieval` object of dist/retrieval_manifest.json and sccg.full.json.

    It hashes already constructed exports, none of which carries this object,
    so no file's hash depends on itself and the full export and this manifest
    never hash each other.
    """
    sources = []
    for path, role, content_type in RETRIEVAL_SOURCES:
        text = source_texts[path]
        entry = {
            "path": path,
            "role": role,
            "content_type": content_type,
            "sha256": text_sha256(text),
        }
        if content_type == "application/jsonl":
            entry["record_count"] = sum(1 for line in text.splitlines() if line.strip())
        sources.append(entry)
    catalog_id = hashlib.sha256(
        _canonical_json([{"path": entry["path"], "sha256": entry["sha256"]} for entry in sources]).encode("utf-8")
    ).hexdigest()
    profiles_source = next(entry for entry in sources if entry["role"] == "review_profiles")
    return {
        "format_version": RETRIEVAL_FORMAT_VERSION,
        "status": "experimental",
        "description": (
            "Inputs for optional, experimental sectioned retrieval. A retrieval index selects candidate "
            "guidelines; the text a reviewer receives is the canonical record from dist/sccg.rules.jsonl, "
            "returned whole. Review profiles, passes, data packages, and availability rules keep their "
            "published meaning. See docs/retrieval.md."
        ),
        "catalog_id": catalog_id,
        "canonical_sources": sources,
        "ingestion_allowlist": [entry["path"] for entry in sources],
        "hash_rule": "sha256 of the file's text as UTF-8 with LF line endings; catalog_id is the sha256 of the canonical JSON list of {path, sha256} for canonical_sources, in order.",
        "record_hash_rule": "sha256 of the rule row as canonical JSON: sorted keys, no insignificant whitespace, UTF-8 without escaping.",
        "active_guideline_count": len(model["guidelines"]),
        "active_guideline_ids": [guideline["id"] for guideline in model["guidelines"]],
        "retired_guideline_ids": [entry["id"] for entry in model["retired_guidelines"]],
        "profile_registry": {
            "path": profiles_source["path"],
            "sha256": profiles_source["sha256"],
            "profile_ids": [profile["id"] for profile in model["review_profiles"]],
            "passes": {
                profile["id"]: [entry["id"] for entry in profile["review_passes"]]
                for profile in model["review_profiles"]
                if profile.get("review_passes")
            },
        },
        "record_sections": RETRIEVAL_RECORD_SECTIONS,
        "excluded_fields": RETRIEVAL_EXCLUDED_FIELDS,
        "assessment_core_fields": RETRIEVAL_ASSESSMENT_CORE_FIELDS,
        "citation": {
            "url_template": SITE_URL + "#{anchor}",
            "anchor_rule": "The guideline id in lower case with the dot removed, such as cl1 for CL.1. Retired ids keep an anchor.",
        },
    }


def _document_block(model: dict[str, Any]) -> dict[str, Any]:
    """Document identity carried by every tool-facing file.

    A tool that loads only the registries it needs should still be able to say
    which document, version, and licence it is quoting.
    """
    return {
        "title": model["document"]["title"],
        "purpose": model["document"]["purpose"],
        "license": model["document"].get("license"),
        "sccg_version": model["sccg_version"],
        "schema_version": model["schema_version"],
    }


def _compact_guideline(guideline: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": guideline["id"],
        "category": guideline["category"],
        "title": guideline["title"],
        "statement": guideline["statement"],
        "short_rule": guideline["short_rule"],
        "rationale": guideline["rationale"],
        "review_prompts": guideline["review_prompts"],
        "reference_source_ids": [ref["source_id"] for ref in guideline.get("references", [])],
        "distinguish_from": guideline.get("distinguish_from", []),
        "tool": guideline.get("tool", {}),
    }


def _guideline_metadata(model: dict[str, Any], guideline: dict[str, Any]) -> dict[str, Any]:
    review_profile_ids = [
        profile["id"]
        for profile in model["review_profiles"]
        if guideline["id"] in profile.get("guideline_ids", [])
    ]
    data_package_ids = sorted(
        {
            package_id
            for profile in model["review_profiles"]
            if guideline["id"] in profile.get("guideline_ids", [])
            for package_id in profile.get("required_data", []) + profile.get("optional_data", [])
        }
    )
    return {
        "reference_source_ids": [ref["source_id"] for ref in guideline.get("references", [])],
        "review_profile_ids": review_profile_ids,
        "data_package_ids": data_package_ids,
    }


def _rule_row(model: dict[str, Any], guideline: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "id": guideline["id"],
        "category": guideline["category"],
        "title": guideline["title"],
        "statement": guideline["statement"],
        "short_rule": guideline["short_rule"],
        "rationale": guideline["rationale"],
        "review_prompts": guideline["review_prompts"],
        "examples": guideline["examples"],
        "references": guideline["references"],
        "distinguish_from": guideline.get("distinguish_from", []),
        "tool": guideline.get("tool", {}),
        **_guideline_metadata(model, guideline),
    }


def _ai_rule_row(model: dict[str, Any], guideline: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "id": guideline["id"],
        "category": guideline["category"],
        "rule_id": guideline["id"],
        "category_id": guideline["category"],
        "title": guideline["title"],
        "statement": guideline["statement"],
        "short_rule": guideline["short_rule"],
        "rationale": guideline["rationale"],
        "review_prompts": guideline["review_prompts"],
        "examples": guideline["examples"],
        "references": guideline["references"],
        "distinguish_from": guideline.get("distinguish_from", []),
        "tool": guideline.get("tool", {}),
        **_guideline_metadata(model, guideline),
    }


def build_authoring_guidance(model: dict[str, Any]) -> dict[str, Any]:
    """Authoring-time delivery set, resolved so a tool needs no second lookup.

    `core_rules` carries the condensation itself; `element_rules` says which
    profile's guidelines an element written now will be reviewed against, so a
    tool's writing guidance and its review criteria cannot drift apart.
    """
    guideline_by_id = {guideline["id"]: guideline for guideline in model["guidelines"]}
    guidance = model["authoring_guidance"]
    core_rules = [
        {
            "id": entry["id"],
            "category": guideline_by_id[entry["id"]]["category"],
            "short_rule": guideline_by_id[entry["id"]]["short_rule"],
            "statement": guideline_by_id[entry["id"]]["statement"],
            "reason": entry["reason"],
        }
        for entry in guidance["core_rules"]
    ]
    role_elements: dict[str, list[str]] = {}
    for element in model["selectable_elements"]:
        role_elements.setdefault(element["element_role"], []).append(element["element"])
    element_rules = [
        {
            "element_role": role,
            "elements": role_elements.get(role, []),
            "review_profile_id": profile["id"],
            "guideline_ids": profile["guideline_ids"],
        }
        for profile in model["review_profiles"]
        for role in [_profile_element_role(model, profile)]
    ]
    return {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "description": guidance["description"],
        "usage": guidance["usage"],
        "core_rules": core_rules,
        "element_rules": element_rules,
    }


def _profile_element_role(model: dict[str, Any], profile: dict[str, Any]) -> str:
    role_by_element = {
        element["element"]: element["element_role"] for element in model["selectable_elements"]
    }
    return role_by_element[profile["applies_to"][0]]


def build_outputs(model: dict[str, Any] | None = None) -> dict[Path, str]:
    if model is None:
        model = load_content_model()
    rule_rows = [_rule_row(model, guideline) for guideline in model["guidelines"]]
    ai_rule_rows = [_ai_rule_row(model, guideline) for guideline in model["guidelines"]]
    review_profiles = {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "selectable_elements": model["selectable_elements"],
        "review_pass_instruction": model["review_pass_instruction"],
        "review_pass_merge": model["review_pass_merge"],
        "review_profiles": model["review_profiles"],
        # Retirement changes which ids a review may cite, so a tool
        # loading only the review files must see it too.
        "retired_guidelines": model["retired_guidelines"],
    }
    data_packages = {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "availability_states": model["availability_states"],
        "when_unavailable": model["when_unavailable"],
        "data_packages": model["data_packages"],
    }
    prechecks = {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "prechecks": model["prechecks"],
    }
    # The retrieval sources are built first, so the retrieval object can hash
    # them before it is placed in the files that carry it.
    source_texts = {
        "dist/sccg.rules.jsonl": jsonl_text(rule_rows),
        "dist/review_profiles.json": json_text(review_profiles),
        "dist/data_packages.json": json_text(data_packages),
        "dist/prechecks.json": json_text(prechecks),
    }
    retrieval = build_retrieval(model, source_texts)
    # The whole-catalogue file carries every per-concern file's content, so a
    # tool can load it alone; authoring guidance goes in resolved, as it is in
    # authoring_guidance.json. Validation holds the two to the same content.
    full = public_model(model)
    # Every per-file document block is then a subset of this one.
    full["document"] = {**model["document"], **_document_block(model)}
    full["authoring_guidance"] = {
        key: value
        for key, value in build_authoring_guidance(model).items()
        if key not in ("schema_version", "sccg_version", "document")
    }
    full["retrieval"] = retrieval
    compact = {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "categories": model["categories"],
        "guidelines": [_compact_guideline(guideline) for guideline in model["guidelines"]],
        "retired_guidelines": model["retired_guidelines"],
    }
    generated_exports = [
        "dist/sccg.full.json",
        "dist/sccg.full.yaml",
        "dist/sccg.compact.json",
        "dist/sccg.rules.jsonl",
        "dist/ai_rule_export.jsonl",
        "dist/review_profiles.json",
        "dist/data_packages.json",
        "dist/data_package_diagram_layout.json",
        "dist/prechecks.json",
        "dist/authoring_guidance.json",
        "dist/vectorstore_manifest.json",
        "dist/retrieval_manifest.json",
        "dist/research_metadata.json",
    ]
    vectorstore_manifest = {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "recommended_files": [
            {
                "path": "dist/sccg.rules.jsonl",
                "content_type": "application/jsonl",
                "purpose": "One SCCG guideline per line for retrieval or rule loading.",
            },
            {
                "path": "dist/ai_rule_export.jsonl",
                "content_type": "application/jsonl",
                "purpose": "AI-oriented rule export with one guideline per line.",
            },
            {
                "path": "dist/sccg.full.json",
                "content_type": "application/json",
                "purpose": "Complete normalized SCCG model.",
            },
        ],
        "metadata_fields": [
            "schema_version",
            "sccg_version",
            "id",
            "category",
            "title",
            "short_rule",
            "reference_source_ids",
            "review_profile_ids",
            "data_package_ids",
        ],
        "chunking_hint": "Use one guideline per JSONL line.",
        "retrieval_manifest": {
            "path": "dist/retrieval_manifest.json",
            "format_version": retrieval["format_version"],
            "status": retrieval["status"],
            "purpose": (
                "For sectioned retrieval: the labelled record sections to embed, the fields deliberately not "
                "embedded, source hashes, and the assessment-core projection. A section match selects a "
                "guideline; the record returned is the whole canonical row."
            ),
        },
    }
    research_metadata = {
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "document": _document_block(model),
        "guideline_count": len(model["guidelines"]),
        "retired_guideline_count": len(model["retired_guidelines"]),
        "category_count": len(model["categories"]),
        "review_profile_count": len(model["review_profiles"]),
        "data_package_count": len(model["data_packages"]),
        "precheck_count": len(model["prechecks"]),
        "authoring_core_rule_count": len(model["authoring_guidance"]["core_rules"]),
        "selectable_element_count": len(model["selectable_elements"]),
        "category_ids": [category["id"] for category in model["categories"]],
        "generated_exports": generated_exports,
        "retrieval_format_version": retrieval["format_version"],
        "retrieval_catalog_id": retrieval["catalog_id"],
        "retrieval_section_kind_count": len(retrieval["record_sections"]),
    }
    return {
        DIST / "sccg.full.json": json_text(full),
        DIST / "sccg.full.yaml": yaml_text(full),
        DIST / "sccg.compact.json": json_text(compact),
        DIST / "sccg.rules.jsonl": source_texts["dist/sccg.rules.jsonl"],
        DIST / "ai_rule_export.jsonl": jsonl_text(ai_rule_rows),
        DIST / "review_profiles.json": source_texts["dist/review_profiles.json"],
        DIST / "data_packages.json": source_texts["dist/data_packages.json"],
        DIST / "data_package_diagram_layout.json": json_text(
            {
                "schema_version": model["schema_version"],
                "sccg_version": model["sccg_version"],
                "document": _document_block(model),
                "review_profile_diagram_layout": model["review_profile_diagram_layout"],
            }
        ),
        DIST / "authoring_guidance.json": json_text(build_authoring_guidance(model)),
        DIST / "prechecks.json": source_texts["dist/prechecks.json"],
        DIST / "vectorstore_manifest.json": json_text(vectorstore_manifest),
        DIST / "retrieval_manifest.json": json_text(
            {
                "schema_version": model["schema_version"],
                "sccg_version": model["sccg_version"],
                "document": _document_block(model),
                "retrieval": retrieval,
            }
        ),
        DIST / "research_metadata.json": json_text(research_metadata),
    }


def main() -> int:
    changed = []
    for path, text in build_outputs().items():
        if write_if_changed(path, text):
            changed.append(path)
    if changed:
        for path in changed:
            print(f"Updated {path.relative_to(Path(__file__).resolve().parents[1])}")
    else:
        print("No change to dist outputs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())