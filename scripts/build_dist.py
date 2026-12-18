"""Build deterministic tool-facing SCCG distribution artifacts."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from sccg_common import (
    DIST,
    json_text,
    load_content_model,
    payload_schema,
    public_model,
    review_result_schema,
    write_if_changed,
)

# Read by this repository's own site build only.
SITE_ONLY_KEYS = ("review_profile_diagram_layout",)
# What earlier contracts published besides sccg.full.json, removed in 4.0.0.
RETIRED_OUTPUTS = (
    "sccg.full.yaml",
    "sccg.compact.json",
    "sccg.rules.jsonl",
    "ai_rule_export.jsonl",
    "review_profiles.json",
    "data_packages.json",
    "data_package_diagram_layout.json",
    "prechecks.json",
    "authoring_guidance.json",
    "vectorstore_manifest.json",
    "research_metadata.json",
)


def _document_block(model: dict[str, Any]) -> dict[str, Any]:
    """Document identity carried by every published file.

    A tool quoting either file should be able to say which document, version,
    and licence it is quoting.
    """
    return {
        "title": model["document"]["title"],
        "purpose": model["document"]["purpose"],
        "license": model["document"].get("license"),
        "sccg_version": model["sccg_version"],
        "schema_version": model["schema_version"],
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


def build_full(model: dict[str, Any]) -> dict[str, Any]:
    """dist/sccg.full.json: the one published catalogue.

    Authoring guidance goes in resolved, so a tool needs no second lookup.
    The diagram layout is an input to this repository's site, not to tools,
    so it is not published.
    """
    full = {key: value for key, value in public_model(model).items() if key not in SITE_ONLY_KEYS}
    full["document"] = {**model["document"], **_document_block(model)}
    full["authoring_guidance"] = {
        key: value
        for key, value in build_authoring_guidance(model).items()
        if key not in ("schema_version", "sccg_version", "document")
    }
    return full


def build_outputs(model: dict[str, Any] | None = None) -> dict[Path, str]:
    if model is None:
        model = load_content_model()
    return {
        DIST / "sccg.full.json": json_text(build_full(model)),
        DIST / "data_package_payloads.schema.json": json_text(
            {**payload_schema(model), "document": _document_block(model)}
        ),
        DIST / "review_result.schema.json": json_text(
            {**review_result_schema(model), "document": _document_block(model)}
        ),
    }


def main() -> int:
    changed = []
    for path, text in build_outputs().items():
        if write_if_changed(path, text):
            changed.append(path)
    for name in RETIRED_OUTPUTS:
        if (DIST / name).exists():
            (DIST / name).unlink()
            changed.append(DIST / name)
    if changed:
        for path in changed:
            print(f"{'Updated' if path.exists() else 'Removed'} {path.relative_to(Path(__file__).resolve().parents[1])}")
    else:
        print("No change to dist outputs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())