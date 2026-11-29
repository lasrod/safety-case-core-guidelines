"""Validate SCCG authored content and generated outputs."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft7Validator

from build_dist import build_outputs as build_dist_outputs, text_sha256
from build_site import MarkerError, render_index, render_toc
from build_tool_docs import MarkerError as ToolDocMarkerError, build_outputs as build_tool_doc_outputs
from check_coverage import build_outputs as build_coverage_outputs
from sccg_common import (
    CONTENT,
    DIST,
    GUIDELINES_DIR,
    INDEX,
    LEGACY_GUIDELINE_KEYS,
    SCHEMAS,
    TOC,
    TOOL_SUPPORT_DIR,
    ID_RE,
    load_content_model,
    load_json,
    load_yaml,
    slugify_anchor,
)


def _schema_errors(instance: Any, schema_path: Path, label: str) -> list[str]:
    schema = load_json(schema_path)
    validator = Draft7Validator(schema)
    errors = []
    for error in sorted(validator.iter_errors(instance), key=lambda item: list(item.absolute_path)):
        location = "/".join(str(part) for part in error.absolute_path) or "<root>"
        errors.append(f"[schema] {label} {location}: {error.message}")
    return errors


def _load_yaml_for_validation(path: Path, label: str) -> tuple[Any | None, list[str]]:
    try:
        data = load_yaml(path)
    except FileNotFoundError:
        return None, [f"[schema] {label}: file is missing"]
    except yaml.YAMLError as error:
        return None, [f"[schema] {label}: YAML parse error: {error}"]
    if not isinstance(data, dict):
        return None, [f"[schema] {label} <root>: YAML does not parse to a mapping"]
    return data, []


def _load_json_for_validation(path: Path, label: str) -> tuple[Any | None, list[str]]:
    try:
        data = load_json(path)
    except FileNotFoundError:
        return None, [f"[schema] {label}: file is missing"]
    except json.JSONDecodeError as error:
        return None, [f"[schema] {label}: JSON parse error: {error.msg}"]
    return data, []


def _safe_schema_errors(instance: Any, schema_path: Path, label: str) -> list[str]:
    schema, errors = _load_json_for_validation(schema_path, str(schema_path))
    if errors:
        return errors
    validator = Draft7Validator(schema)
    result = []
    for error in sorted(validator.iter_errors(instance), key=lambda item: list(item.absolute_path)):
        location = "/".join(str(part) for part in error.absolute_path) or "<root>"
        result.append(f"[schema] {label} {location}: {error.message}")
    return result


def _duplicates(values: list[str]) -> list[str]:
    return sorted(value for value, count in Counter(values).items() if count > 1)


def _check_file_current(path: Path, expected: str, label: str) -> list[str]:
    if not path.exists():
        return [f"[generated] {label}: {path} is missing"]
    actual = path.read_text(encoding="utf-8")
    if actual != expected:
        return [f"[generated] {label}: {path} is out of date"]
    return []


ANCHOR_RE = re.compile(r"^[a-z][a-z0-9-]*$")


def _check_nav_anchors(index_text: str, model: dict[str, Any]) -> list[str]:
    """Every sidebar link must resolve to an anchor that exists on the page."""
    errors: list[str] = []
    toc = yaml.safe_load(render_toc(index_text, model))
    for section in toc["sections"]:
        if not ANCHOR_RE.match(section["anchor"]):
            errors.append(
                f"[generated] _data/toc.yml: section '{section['title']}' produces anchor "
                f"#{section['anchor']}, which may not match the heading id kramdown generates"
            )
    for category in toc["categories"]:
        for guideline in category["guidelines"]:
            if f'<a id="{guideline["anchor"]}"></a>' not in index_text:
                errors.append(
                    f"[generated] _data/toc.yml: {guideline['id']} anchor "
                    f"#{guideline['anchor']} is missing from index.md"
                )
    # Links and tool output citing a retired id must still land somewhere.
    for entry in model.get("retired_guidelines", []):
        anchor = slugify_anchor(entry["id"])
        if f'<a id="{anchor}"></a>' not in index_text:
            errors.append(f"[generated] index.md: retired {entry['id']} has no #{anchor} anchor")
    return errors


def _validate_schemas() -> list[str]:
    errors: list[str] = []
    schema_targets = [
        (CONTENT / "sccg.yaml", SCHEMAS / "sccg.schema.json", "content/sccg.yaml"),
        (CONTENT / "references.yaml", SCHEMAS / "references.schema.json", "content/references.yaml"),
        (TOOL_SUPPORT_DIR / "review_profiles.yaml", SCHEMAS / "review_profiles.schema.json", "content/tool_support/review_profiles.yaml"),
        (TOOL_SUPPORT_DIR / "data_packages.yaml", SCHEMAS / "data_packages.schema.json", "content/tool_support/data_packages.yaml"),
        (TOOL_SUPPORT_DIR / "data_package_diagram_layout.yaml", SCHEMAS / "data_package_diagram_layout.schema.json", "content/tool_support/data_package_diagram_layout.yaml"),
        (TOOL_SUPPORT_DIR / "prechecks.yaml", SCHEMAS / "prechecks.schema.json", "content/tool_support/prechecks.yaml"),
        (TOOL_SUPPORT_DIR / "authoring_guidance.yaml", SCHEMAS / "authoring_guidance.schema.json", "content/tool_support/authoring_guidance.yaml"),
    ]
    for data_path, schema_path, label in schema_targets:
        instance, load_errors = _load_yaml_for_validation(data_path, label)
        errors.extend(load_errors)
        if instance is not None:
            errors.extend(_safe_schema_errors(instance, schema_path, label))
    for path in sorted(GUIDELINES_DIR.glob("*.yaml")):
        label = str(path.relative_to(CONTENT.parent))
        instance, load_errors = _load_yaml_for_validation(path, label)
        errors.extend(load_errors)
        if instance is not None:
            errors.extend(_safe_schema_errors(instance, SCHEMAS / "guideline_category.schema.json", label))
    return errors


def _validate_cross_references(model: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    reference_ids = {source["id"] for source in model["reference_sources"]}
    category_ids = {category["id"] for category in model["categories"]}
    guideline_ids = [guideline["id"] for guideline in model["guidelines"]]
    data_package_ids = {package["id"] for package in model["data_packages"]}

    for duplicate_id in _duplicates([source["id"] for source in model["reference_sources"]]):
        errors.append(f"[references] duplicate source id {duplicate_id!r}")
    for duplicate_id in _duplicates([category["id"] for category in model["categories"]]):
        errors.append(f"[categories] duplicate category id {duplicate_id!r}")
    for duplicate_id in _duplicates(guideline_ids):
        errors.append(f"[guidelines] duplicate guideline id {duplicate_id!r}")
    for duplicate_id in _duplicates([profile["id"] for profile in model["review_profiles"]]):
        errors.append(f"[review_profiles] duplicate profile id {duplicate_id!r}")
    for duplicate_id in _duplicates([package["id"] for package in model["data_packages"]]):
        errors.append(f"[data_packages] duplicate data package id {duplicate_id!r}")
    for duplicate_id in _duplicates([precheck["id"] for precheck in model["prechecks"]]):
        errors.append(f"[prechecks] duplicate pre-check id {duplicate_id!r}")

    for category_id, file_name in model["_category_files"].items():
        if file_name != f"{category_id}.yaml":
            errors.append(f"[categories] category {category_id!r} is in file {file_name!r}, expected {category_id}.yaml")
    for path in sorted(GUIDELINES_DIR.glob("*.yaml")):
        category_document = load_yaml(path)
        category_id = category_document.get("category", {}).get("id")
        if path.stem != category_id:
            errors.append(f"[categories] {path.name}: category id {category_id!r} does not match file name")
        for guideline in category_document.get("guidelines", []):
            guideline_id = guideline.get("id", "<missing>")
            if guideline.get("category") != category_id:
                errors.append(
                    f"[guidelines] {path.name} {guideline_id}: category {guideline.get('category')!r} "
                    f"does not match file category {category_id!r}"
                )
            if isinstance(guideline_id, str) and category_id and not guideline_id.startswith(f"{category_id}."):
                errors.append(
                    f"[guidelines] {path.name} {guideline_id}: id prefix does not match file category {category_id!r}"
                )

    valid_guideline_ids = set(guideline_ids)
    retired_ids = {entry["id"] for entry in model["retired_guidelines"]}
    for duplicate_id in _duplicates([entry["id"] for entry in model["retired_guidelines"]]):
        errors.append(f"[retired_guidelines] duplicate retired id {duplicate_id!r}")
    for entry in model["retired_guidelines"]:
        retired_id = entry["id"]
        if retired_id in valid_guideline_ids:
            errors.append(f"[retired_guidelines] {retired_id}: a retired id may not be reused by an active guideline")
        if retired_id.split(".", 1)[0] not in category_ids:
            errors.append(f"[retired_guidelines] {retired_id}: category prefix is not defined")
        for replacement in entry["replaced_by"]:
            if replacement not in valid_guideline_ids:
                errors.append(
                    f"[retired_guidelines] {retired_id}: replaced_by {replacement!r} is not an active guideline"
                )

    def _unknown_guideline(guideline_id: str) -> str:
        if guideline_id in retired_ids:
            return f"{guideline_id!r} is retired"
        return f"{guideline_id!r} is not defined"

    for guideline in model["guidelines"]:
        guideline_id = guideline.get("id", "<missing>")
        match = ID_RE.match(guideline_id or "")
        if not match:
            errors.append(f"[guidelines] {guideline_id}: must match ^[A-Z]{{2}}\\.\\d+$")
            continue
        neighbour_ids = [entry["id"] for entry in guideline.get("distinguish_from", [])]
        for duplicate_id in _duplicates(neighbour_ids):
            errors.append(f"[guidelines] {guideline_id}: distinguish_from names {duplicate_id!r} twice")
        for neighbour_id in neighbour_ids:
            if neighbour_id == guideline_id:
                errors.append(f"[guidelines] {guideline_id}: distinguish_from names the guideline itself")
            elif neighbour_id not in valid_guideline_ids:
                errors.append(
                    f"[guidelines] {guideline_id}: distinguish_from {_unknown_guideline(neighbour_id)}"
                )
        prefix = match.group(1)
        if guideline.get("category") != prefix:
            errors.append(f"[guidelines] {guideline_id}: category {guideline.get('category')!r} != id prefix {prefix!r}")
        if prefix not in category_ids:
            errors.append(f"[guidelines] {guideline_id}: category prefix {prefix!r} is not defined")
        for key in LEGACY_GUIDELINE_KEYS:
            if key in guideline:
                errors.append(f"[guidelines] {guideline_id}: legacy key {key!r} is not allowed")
        for reference in guideline.get("references", []):
            source_id = reference.get("source_id")
            if source_id not in reference_ids:
                errors.append(f"[guidelines] {guideline_id}: reference source_id {source_id!r} is not defined")

    for profile in model["review_profiles"]:
        for duplicate_id in _duplicates(profile.get("guideline_ids", [])):
            errors.append(f"[review_profiles] {profile['id']}: guideline_id {duplicate_id!r} is listed twice")
        for guideline_id in profile.get("guideline_ids", []):
            if guideline_id not in valid_guideline_ids:
                errors.append(f"[review_profiles] {profile['id']}: guideline_id {_unknown_guideline(guideline_id)}")
        for package_id in profile.get("required_data", []) + profile.get("optional_data", []):
            if package_id not in data_package_ids:
                errors.append(f"[review_profiles] {profile['id']}: data package {package_id!r} is not defined")
        data_rationale = profile.get("data_rationale", {})
        rationale_checks = [
            ("required", "required_data"),
            ("optional", "optional_data"),
        ]
        for rationale_key, data_key in rationale_checks:
            expected_ids = profile.get(data_key, [])
            actual_ids = [entry.get("id") for entry in data_rationale.get(rationale_key, [])]
            if actual_ids != expected_ids:
                errors.append(
                    f"[review_profiles] {profile['id']}: data_rationale.{rationale_key} ids must match "
                    f"{data_key} exactly; expected {expected_ids!r}, got {actual_ids!r}"
                )

    element_usage: dict[str, list[str]] = defaultdict(list)
    for profile in model["review_profiles"]:
        for element in profile.get("applies_to", []):
            element_usage[element].append(profile["id"])
    for element, profile_ids in sorted(element_usage.items()):
        if len(profile_ids) > 1:
            errors.append(
                f"[review_profiles] element {element!r} is claimed by multiple profiles "
                f"{sorted(profile_ids)!r}; each element type must map to exactly one review profile"
            )

    selectable = model.get("selectable_elements", [])
    for duplicate_element in _duplicates([entry["element"] for entry in selectable]):
        errors.append(f"[selectable_elements] duplicate element {duplicate_element!r}")
    selectable_ids = {entry["element"] for entry in selectable}
    # Every clickable element must resolve to exactly one profile (totality of the tool lookup).
    for entry in selectable:
        element = entry["element"]
        mapped = element_usage.get(element, [])
        if not mapped:
            errors.append(
                f"[selectable_elements] element {element!r} maps to no review profile; every selectable "
                "element must be reviewable via exactly one profile"
            )
    # Every element a profile claims must be a declared selectable element (no strays or typos).
    for profile in model["review_profiles"]:
        for element in profile.get("applies_to", []):
            if element not in selectable_ids:
                errors.append(
                    f"[review_profiles] {profile['id']}: applies_to element {element!r} is not declared in "
                    "selectable_elements"
                )

    suggested_check_ids = {
        check["id"]
        for guideline in model["guidelines"]
        for check in guideline.get("tool", {}).get("suggested_checks", [])
    }
    for precheck in model["prechecks"]:
        if precheck["id"] not in suggested_check_ids:
            errors.append(f"[prechecks] {precheck['id']}: id is not referenced by any guideline tool.suggested_checks")
        for guideline_id in precheck.get("related_guideline_ids", []):
            if guideline_id not in valid_guideline_ids:
                errors.append(f"[prechecks] {precheck['id']}: guideline_id {_unknown_guideline(guideline_id)}")
        for package_id in precheck.get("expected_data", []):
            if package_id not in data_package_ids:
                errors.append(f"[prechecks] {precheck['id']}: data package {package_id!r} is not defined")
    return errors


def _matches_any(terms: list[str], text: str) -> bool:
    """Whether any published marker term appears in the text.

    Word-boundary, case-insensitive matching, which is how the tool integration
    page tells a tool to match them.
    """
    return any(
        re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, flags=re.IGNORECASE)
        for term in terms
    )


def _validate_tool_contract(model: dict[str, Any]) -> list[str]:
    """Invariants a consuming tool is entitled to rely on.

    These are the rules a tool would otherwise have to rediscover by reading the
    data: that one element resolves to one profile, that one profile has one
    selected-element package, that guideline element names come from the
    published vocabulary, and that a degraded review has a stated meaning.
    """
    errors: list[str] = []
    guideline_ids = {guideline["id"] for guideline in model["guidelines"]}
    package_by_id = {package["id"]: package for package in model["data_packages"]}
    role_by_element = {
        element["element"]: element["element_role"] for element in model["selectable_elements"]
    }
    selectable_names = set(role_by_element)

    for duplicate_id in _duplicates([state["id"] for state in model["availability_states"]]):
        errors.append(f"[availability_states] duplicate state id {duplicate_id!r}")

    # Availability is judged by whether the published fields are populated,
    # so every field needs a meaning a tool can map its own data onto.
    for package in model["data_packages"]:
        fields = package["required_fields"] + package["optional_fields"]
        meanings = package.get("field_meanings", {})
        for field in fields:
            if field not in meanings:
                errors.append(f"[data_packages] {package['id']}: field {field!r} has no field_meanings entry")
        for field in meanings:
            if field not in fields:
                errors.append(
                    f"[data_packages] {package['id']}: field_meanings names {field!r}, which is not one of its fields"
                )

    # A tool replaces {question} and sends the rest verbatim, so any other
    # brace, such as {{question}} or a stray }, would reach the model.
    instruction = model["review_pass_instruction"]
    remainder = instruction.replace("{question}", "", 1)
    if instruction.count("{question}") != 1 or "{" in remainder or "}" in remainder:
        errors.append(
            "[review_profiles] review_pass_instruction must contain {question} exactly once and no other "
            "brace"
        )

    selected_by_element_role: dict[str, list[str]] = defaultdict(list)
    for package in model["data_packages"]:
        is_selected = package["role"] == "selected_element"
        has_element_role = "element_role" in package
        if is_selected and not has_element_role:
            errors.append(f"[data_packages] {package['id']}: a selected_element package must declare element_role")
        if not is_selected and has_element_role:
            errors.append(f"[data_packages] {package['id']}: element_role is only for selected_element packages")
        if is_selected and has_element_role:
            selected_by_element_role[package["element_role"]].append(package["id"])
    for element_role, package_ids in sorted(selected_by_element_role.items()):
        if len(package_ids) > 1:
            errors.append(
                f"[data_packages] element role {element_role!r} has more than one selected-element package "
                f"{sorted(package_ids)!r}"
            )
    for element_role in sorted(set(role_by_element.values())):
        if element_role not in selected_by_element_role:
            errors.append(
                f"[data_packages] element role {element_role!r} is selectable but has no selected-element package"
            )

    for profile in model["review_profiles"]:
        roles = {role_by_element[element] for element in profile.get("applies_to", []) if element in role_by_element}
        if len(roles) > 1:
            errors.append(
                f"[review_profiles] {profile['id']}: applies_to mixes element roles {sorted(roles)!r}; "
                "a profile reviews one kind of element"
            )
        selected_ids = [
            package_id
            for package_id in profile.get("required_data", [])
            if package_by_id.get(package_id, {}).get("role") == "selected_element"
        ]
        if len(selected_ids) != 1:
            errors.append(
                f"[review_profiles] {profile['id']}: required_data must contain exactly one selected-element "
                f"package, found {sorted(selected_ids)!r}"
            )
        elif roles:
            expected_role = next(iter(roles))
            actual_role = package_by_id[selected_ids[0]].get("element_role")
            if actual_role != expected_role:
                errors.append(
                    f"[review_profiles] {profile['id']}: selected-element package {selected_ids[0]!r} is for "
                    f"element role {actual_role!r}, but the profile applies to {expected_role!r} elements"
                )
        for package_id in profile.get("optional_data", []):
            if package_by_id.get(package_id, {}).get("role") == "selected_element":
                errors.append(
                    f"[review_profiles] {profile['id']}: selected-element package {package_id!r} cannot be optional"
                )
        for entry in profile.get("when_absent", []):
            if entry["id"] not in profile.get("required_data", []):
                errors.append(
                    f"[review_profiles] {profile['id']}: when_absent names {entry['id']!r}, which is not required data"
                )
            for guideline_id in entry["unassessable_guideline_ids"]:
                if guideline_id not in profile.get("guideline_ids", []):
                    errors.append(
                        f"[review_profiles] {profile['id']}: when_absent {entry['id']} names guideline "
                        f"{guideline_id!r}, which this profile does not apply"
                    )
        for duplicate_id in _duplicates([entry["id"] for entry in profile.get("when_absent", [])]):
            errors.append(f"[review_profiles] {profile['id']}: duplicate when_absent entry {duplicate_id!r}")

        # Passes are a partition: a tool that fans out over them and merges the
        # findings must apply exactly the profile, no more and no less.
        passes = profile.get("review_passes", [])
        if passes:
            for duplicate_id in _duplicates([entry["id"] for entry in passes]):
                errors.append(f"[review_profiles] {profile['id']}: duplicate review pass {duplicate_id!r}")
            listed = [guideline_id for entry in passes for guideline_id in entry["guideline_ids"]]
            for duplicate_id in _duplicates(listed):
                errors.append(
                    f"[review_profiles] {profile['id']}: guideline {duplicate_id!r} is in more than one review pass"
                )
            profile_ids = profile.get("guideline_ids", [])
            for guideline_id in profile_ids:
                if guideline_id not in listed:
                    errors.append(
                        f"[review_profiles] {profile['id']}: guideline {guideline_id!r} is in no review pass"
                    )
            for guideline_id in sorted(set(listed) - set(profile_ids)):
                errors.append(
                    f"[review_profiles] {profile['id']}: review passes name {guideline_id!r}, which this "
                    "profile does not apply"
                )

    for precheck in model["prechecks"]:
        selected_ids = [
            package_id
            for package_id in precheck.get("expected_data", [])
            if package_by_id.get(package_id, {}).get("role") == "selected_element"
        ]
        if len(selected_ids) != 1:
            errors.append(
                f"[prechecks] {precheck['id']}: expected_data must name exactly one selected-element package, "
                f"so that the element the check runs on is unambiguous, found {sorted(selected_ids)!r}"
            )

    for guideline in model["guidelines"]:
        guideline_id = guideline["id"]
        tool = guideline.get("tool", {})
        for element in tool.get("applicable_elements", []):
            if element not in selectable_names:
                errors.append(
                    f"[guidelines] {guideline_id}: applicable element {element!r} is not a declared selectable element"
                )
        for duplicate_kind in _duplicates([entry["kind"] for entry in tool.get("markers", [])]):
            errors.append(f"[guidelines] {guideline_id}: duplicate marker kind {duplicate_kind!r}")
        for entry in tool.get("markers", []):
            for duplicate_term in _duplicates(entry["terms"]):
                errors.append(f"[guidelines] {guideline_id}: marker {entry['kind']} repeats term {duplicate_term!r}")
            for term in entry["terms"]:
                if term != term.strip() or term != term.lower():
                    errors.append(
                        f"[guidelines] {guideline_id}: marker term {term!r} must be lower case and trimmed"
                    )
        for entry in tool.get("markers", []):
            # An `expected` list says its terms are what a compliant element
            # looks like, so the guideline's own good example has to contain at
            # least one of them. A list that its own good example fails would
            # make every conforming element a candidate finding.
            if entry["effect"] == "expected" and not _matches_any(entry["terms"], guideline["examples"]["good"]):
                errors.append(
                    f"[guidelines] {guideline_id}: expected marker {entry['kind']} matches nothing in this "
                    "guideline's own good example"
                )
        for duplicate_threshold in _duplicates([entry["id"] for entry in tool.get("thresholds", [])]):
            errors.append(f"[guidelines] {guideline_id}: duplicate threshold id {duplicate_threshold!r}")
        for entry in tool.get("repair", []):
            if entry["action"] == "add_element" and "element_role" not in entry:
                errors.append(
                    f"[guidelines] {guideline_id}: repair action 'add_element' must name the element_role to add"
                )
            if entry.get("element_role") and entry["element_role"] not in selected_by_element_role:
                errors.append(
                    f"[guidelines] {guideline_id}: repair names element role {entry['element_role']!r}, "
                    "which is not a published element role"
                )

    guidance = model["authoring_guidance"]
    core_ids = [entry["id"] for entry in guidance["core_rules"]]
    for duplicate_id in _duplicates(core_ids):
        errors.append(f"[authoring_guidance] duplicate core rule {duplicate_id!r}")
    for core_id in core_ids:
        if core_id not in guideline_ids:
            errors.append(f"[authoring_guidance] core rule {core_id!r} is not a defined guideline")
    represented = {core_id.split(".", 1)[0] for core_id in core_ids}
    for category in model["categories"]:
        if category["id"] not in represented:
            errors.append(
                f"[authoring_guidance] category {category['id']!r} is represented by no core rule; a tool "
                "carrying only this set would never show that family"
            )

    centre = model["review_profile_diagram_layout"]["center"]
    if centre.get("role") != "selected_element":
        errors.append("[diagram_layout] the centre slot must carry role 'selected_element'")
    return errors


def _validate_dist_provenance(model: dict[str, Any], outputs: dict[Path, str]) -> list[str]:
    """Every tool-facing file must say which contract and content it carries.

    A file left on an older `schema_version`, or without the document block,
    tells an integrator it is quoting something it is not.
    """
    errors: list[str] = []
    for path, text in sorted(outputs.items(), key=lambda item: item[0].name):
        if path.suffix == ".json":
            document = json.loads(text)
            if document.get("schema_version") != model["schema_version"]:
                errors.append(
                    f"[dist] {path.name}: schema_version {document.get('schema_version')!r} does not match the "
                    f"contract version {model['schema_version']!r}"
                )
            if document.get("sccg_version") != model["sccg_version"]:
                errors.append(
                    f"[dist] {path.name}: sccg_version {document.get('sccg_version')!r} does not match "
                    f"{model['sccg_version']!r}"
                )
            if "document" not in document:
                errors.append(f"[dist] {path.name}: no document block, so a tool cannot say what it is quoting")
        elif path.suffix == ".jsonl":
            for line_number, line in enumerate(text.splitlines(), start=1):
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("schema_version") != model["schema_version"]:
                    errors.append(
                        f"[dist] {path.name} line {line_number}: schema_version "
                        f"{row.get('schema_version')!r} does not match the contract version "
                        f"{model['schema_version']!r}"
                    )
                    break
                if row.get("sccg_version") != model["sccg_version"]:
                    errors.append(
                        f"[dist] {path.name} line {line_number}: sccg_version {row.get('sccg_version')!r} "
                        f"does not match {model['sccg_version']!r}"
                    )
                    break
    return errors


# Per-concern files, and where each one's content sits in sccg.full.json.
SUPERSET_SECTIONS = {
    "review_profiles.json": None,
    "data_packages.json": None,
    "data_package_diagram_layout.json": None,
    "prechecks.json": None,
    "authoring_guidance.json": "authoring_guidance",
    "retrieval_manifest.json": None,
}
PER_FILE_KEYS = {"schema_version", "sccg_version", "document"}
# Every file carries these at its root; the whole-catalogue file must agree.
SHARED_ROOT_KEYS = ("schema_version", "sccg_version")


def _validate_full_is_superset(outputs: dict[Path, str]) -> list[str]:
    """sccg.full.json is published as sufficient on its own.

    A tool that loads only the whole-catalogue file must see everything a
    per-concern file carries, with the same content, or the two ways of
    loading SCCG would give a tool two different catalogues.
    """
    errors: list[str] = []
    by_name = {path.name: text for path, text in outputs.items()}
    full = json.loads(by_name["sccg.full.json"])
    for name, section in SUPERSET_SECTIONS.items():
        document = json.loads(by_name[name])
        base = full if section is None else full.get(section, {})
        where = "sccg.full.json" if section is None else f"sccg.full.json {section}"
        for key in SHARED_ROOT_KEYS:
            if document.get(key) != full.get(key):
                errors.append(f"[dist] {name}: {key} differs from sccg.full.json")
        # The per-file document block is a subset of the whole file's one.
        for key, value in document.get("document", {}).items():
            if full.get("document", {}).get(key) != value:
                errors.append(f"[dist] {name}: document.{key} differs from sccg.full.json document")
        for key, value in document.items():
            if key in PER_FILE_KEYS:
                continue
            if key not in base:
                errors.append(f"[dist] {name}: key {key!r} is missing from {where}")
            elif base[key] != value:
                errors.append(f"[dist] {name}: key {key!r} differs from {where}")
    return errors


def _leaf_paths(value: Any, prefix: str = "") -> set[str]:
    """Dotted leaf paths of a record, with [] marking a list of objects."""
    if isinstance(value, dict):
        paths: set[str] = set()
        for key, item in value.items():
            paths |= _leaf_paths(item, f"{prefix}.{key}" if prefix else key)
        return paths
    if isinstance(value, list) and not value:
        return set()
    if isinstance(value, list) and any(isinstance(item, (dict, list)) for item in value):
        paths = set()
        for item in value:
            paths |= _leaf_paths(item, f"{prefix}[]")
        return paths
    return {prefix}


def _path_covers(rule: str, path: str) -> bool:
    return path == rule or path.startswith(rule + ".") or path.startswith(rule + "[]")


def _validate_retrieval(model: dict[str, Any], outputs: dict[Path, str]) -> list[str]:
    """The retrieval manifest must describe the catalogue it ships with.

    A builder embeds what the record sections name and nothing else, so a rule
    field that is neither embedded nor deliberately excluded would silently go
    unsearched, and a hash that does not match the file on disk would let an
    index claim a catalogue it was not built from.
    """
    errors: list[str] = []
    by_name = {path.name: text for path, text in outputs.items()}
    manifest = json.loads(by_name["retrieval_manifest.json"])
    errors.extend(_safe_schema_errors(manifest, SCHEMAS / "retrieval_manifest.schema.json", "dist/retrieval_manifest.json"))
    retrieval = manifest.get("retrieval", {})
    if retrieval.get("active_guideline_ids") != [guideline["id"] for guideline in model["guidelines"]]:
        errors.append("[retrieval] active_guideline_ids do not match the active guidelines")
    if retrieval.get("active_guideline_count") != len(model["guidelines"]):
        errors.append("[retrieval] active_guideline_count does not match the active guidelines")
    for source in retrieval.get("canonical_sources", []):
        disk_path = CONTENT.parent / source["path"]
        if source["path"] not in retrieval.get("ingestion_allowlist", []):
            errors.append(f"[retrieval] {source['path']} is a canonical source but not in the ingestion allowlist")
        if disk_path.exists():
            # Universal-newline read, so a CRLF checkout hashes like the LF text.
            if text_sha256(disk_path.read_text(encoding="utf-8")) != source["sha256"]:
                errors.append(f"[retrieval] {source['path']} on disk does not match its sha256 in the manifest")
    if set(retrieval.get("ingestion_allowlist", [])) != {source["path"] for source in retrieval.get("canonical_sources", [])}:
        errors.append("[retrieval] ingestion_allowlist must name exactly the canonical sources")

    rows = [json.loads(line) for line in by_name["sccg.rules.jsonl"].splitlines() if line.strip()]
    embedded = [field["path"] for section in retrieval.get("record_sections", []) for field in section["fields"]]
    excluded = [entry["path"] for entry in retrieval.get("excluded_fields", [])]
    for duplicate in _duplicates(embedded + excluded):
        errors.append(f"[retrieval] field {duplicate!r} is classified more than once")
    seen_paths: set[str] = set()
    for row in rows:
        for path in sorted(_leaf_paths(row)):
            seen_paths.add(path)
            rules = [rule for rule in embedded + excluded if _path_covers(rule, path)]
            if not rules:
                errors.append(
                    f"[retrieval] {row['id']}: field {path!r} is neither embedded by a record section nor listed "
                    "in excluded_fields"
                )
            elif len(rules) > 1:
                errors.append(f"[retrieval] {row['id']}: field {path!r} is classified by {rules!r}")
    for path in embedded:
        if not any(_path_covers(path, seen) for seen in seen_paths):
            errors.append(f"[retrieval] record section field {path!r} matches no field of any rule row")
    row_keys = set(rows[0]) if rows else set()
    for field in retrieval.get("assessment_core_fields", []):
        if field not in row_keys:
            errors.append(f"[retrieval] assessment core field {field!r} is not a rule row field")
    for required in ("id", "statement"):
        if required not in retrieval.get("assessment_core_fields", []):
            errors.append(f"[retrieval] the assessment core must carry {required!r}")
    return errors


def _validate_schema_versions(model: dict[str, Any]) -> list[str]:
    """Every schema that pins schema_version pins the current contract."""
    errors: list[str] = []
    for path in sorted(SCHEMAS.glob("*.schema.json")):
        schema = load_json(path)
        const = schema.get("properties", {}).get("schema_version", {}).get("const")
        if const is not None and const != model["schema_version"]:
            errors.append(
                f"[schema] {path.name}: schema_version const {const!r} does not match {model['schema_version']!r}"
            )
    return errors


def _validate_generated(model: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    dist_outputs = build_dist_outputs(model)
    errors.extend(_validate_dist_provenance(model, dist_outputs))
    errors.extend(_validate_full_is_superset(dist_outputs))
    errors.extend(_validate_retrieval(model, dist_outputs))
    errors.extend(_validate_schema_versions(model))
    for path, expected in dist_outputs.items():
        errors.extend(_check_file_current(path, expected, str(path)))
    ai_export_schema = load_json(SCHEMAS / "ai_rule_export.schema.json")
    ai_export_validator = Draft7Validator(ai_export_schema)
    ai_export_path = DIST / "ai_rule_export.jsonl"
    if ai_export_path.exists():
        for line_number, line in enumerate(ai_export_path.read_text(encoding="utf-8").splitlines(), start=1):
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                errors.append(f"[schema] dist/ai_rule_export.jsonl line {line_number}: {error.msg}")
                continue
            for schema_error in sorted(ai_export_validator.iter_errors(row), key=lambda item: list(item.absolute_path)):
                location = "/".join(str(part) for part in schema_error.absolute_path) or "<root>"
                errors.append(
                    f"[schema] dist/ai_rule_export.jsonl line {line_number} {location}: {schema_error.message}"
                )
    original_index = INDEX.read_text(encoding="utf-8")
    try:
        expected_index = render_index(original_index, model)
    except MarkerError as error:
        errors.append(f"[generated] index.md: {error}")
    else:
        errors.extend(_check_file_current(INDEX, expected_index, "index.md"))
        errors.extend(_check_file_current(TOC, render_toc(expected_index, model), "_data/toc.yml"))
        errors.extend(_check_nav_anchors(expected_index, model))
    try:
        tool_doc_outputs = build_tool_doc_outputs(model)
    except ToolDocMarkerError as error:
        errors.append(f"[generated] tool-integration.md: {error}")
    else:
        for path, expected in tool_doc_outputs.items():
            errors.extend(_check_file_current(path, expected, str(path)))
    for path, expected in build_coverage_outputs(model).items():
        errors.extend(_check_file_current(path, expected, str(path)))
    return errors


EVAL_CASES = CONTENT.parent / "evals" / "retrieval" / "cases"


def _eval_case_documents() -> tuple[list[tuple[str, Any]], list[str]]:
    """Every evaluation case, with a label naming its file and line."""
    documents: list[tuple[str, Any]] = []
    errors: list[str] = []
    if not EVAL_CASES.exists():
        return documents, errors
    for path in sorted(EVAL_CASES.rglob("*")):
        if path.suffix not in (".json", ".jsonl") or not path.is_file():
            continue
        relative = path.relative_to(CONTENT.parent).as_posix()
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            entries = [(relative, text)]
        else:
            entries = [
                (f"{relative} line {number}", line)
                for number, line in enumerate(text.splitlines(), start=1)
                if line.strip()
            ]
        for label, raw in entries:
            try:
                documents.append((label, json.loads(raw)))
            except json.JSONDecodeError as error:
                errors.append(f"[evals] {label}: JSON parse error: {error.msg}")
    return documents, errors


def _validate_eval_cases(model: dict[str, Any]) -> list[str]:
    """Evaluation fixtures must match their schema and name real ids.

    They are never ingested into the retrieval corpus, but a fixture naming a
    profile, pass, or guideline that does not exist would score a retriever
    against a question it cannot answer.
    """
    documents, errors = _eval_case_documents()
    if not documents:
        return errors
    schema = load_json(SCHEMAS / "retrieval_eval_case.schema.json")
    validator = Draft7Validator(schema)
    guideline_ids = {guideline["id"] for guideline in model["guidelines"]}
    profiles = {profile["id"]: profile for profile in model["review_profiles"]}
    seen: dict[str, str] = {}
    for label, case in documents:
        schema_errors = sorted(validator.iter_errors(case), key=lambda item: list(item.absolute_path))
        for error in schema_errors:
            location = "/".join(str(part) for part in error.absolute_path) or "<root>"
            errors.append(f"[evals] {label} {location}: {error.message}")
        if schema_errors or not isinstance(case, dict):
            continue
        case_id = case["id"]
        if case_id in seen:
            errors.append(f"[evals] {label}: case id {case_id!r} is also used in {seen[case_id]}")
        seen[case_id] = label
        path_parts = label.split(" ", 1)[0].split("/")
        if case["split"] not in path_parts and f"{case['split']}.jsonl" not in path_parts:
            errors.append(f"[evals] {label}: split {case['split']!r} does not match the file location")
        if f"-{case['split']}-" not in case_id:
            errors.append(f"[evals] {label}: id {case_id!r} does not carry split {case['split']!r}")
        if case["split"] == "test" and case["provenance"]["source"] != "newly_constructed":
            errors.append(f"[evals] {label}: test cases must be newly_constructed, so they can support a final claim")
        if case["provenance"]["adjudication_status"] == "adjudicated" and not case["provenance"].get("adjudicators"):
            errors.append(f"[evals] {label}: adjudicated case names no adjudicator")
        named: list[str] = []
        profile_id = case.get("profile_id") or case.get("input", {}).get("profile_id")
        profile = profiles.get(profile_id) if profile_id else None
        if profile_id and profile is None:
            errors.append(f"[evals] {label}: profile {profile_id!r} is not defined")
            continue
        if case["kind"] == "retrieval":
            named = [gid for requirement in case["expected"] for gid in requirement["any_of"]]
            named += case.get("distractor_ids", []) + [entry["guideline_id"] for entry in case.get("required_content", [])]
            eligible = set(guideline_ids)
            if case["mode"] == "discovery" and (profile_id or case.get("pass_id")):
                errors.append(f"[evals] {label}: a discovery case names no profile or pass")
            if profile is not None:
                eligible = set(profile["guideline_ids"])
                pass_id = case.get("pass_id")
                if pass_id:
                    passes = {entry["id"]: entry for entry in profile.get("review_passes", [])}
                    if pass_id not in passes:
                        errors.append(f"[evals] {label}: pass {pass_id!r} is not a pass of {profile_id}")
                        continue
                    eligible = set(passes[pass_id]["guideline_ids"])
            for requirement in case["expected"]:
                if not set(requirement["any_of"]) & eligible:
                    errors.append(
                        f"[evals] {label}: expected {requirement['any_of']!r} has no id in the case's scope, "
                        "so retrieval cannot meet it"
                    )
        else:
            labels = case["labels"]
            named = [gid for defect in labels["defects"] for gid in defect["acceptable_guideline_ids"]]
            named += [gid for entry in labels["clean_aspects"] for gid in entry["guideline_ids"]]
            named += [gid for entry in labels.get("permitted_limitations", []) for gid in entry["guideline_ids"]]
            expected_packages = set(profile["required_data"] + profile["optional_data"])
            supplied = set(case["input"]["packages"])
            if supplied != expected_packages:
                errors.append(
                    f"[evals] {label}: packages must be exactly the profile's required and optional data; "
                    f"missing {sorted(expected_packages - supplied)!r}, extra {sorted(supplied - expected_packages)!r}"
                )
            if case["input"]["element"] not in profile["applies_to"]:
                errors.append(f"[evals] {label}: element {case['input']['element']!r} is not reviewed by {profile_id}")
            package_by_id = {package["id"]: package for package in model["data_packages"]}
            for package_id, supply in case["input"]["packages"].items():
                package = package_by_id.get(package_id)
                if package is None:
                    continue
                fields = set(package["required_fields"] + package["optional_fields"])
                data = supply.get("data")
                if supply["availability"] in ("available", "empty") and data is None:
                    errors.append(f"[evals] {label}: {package_id} is {supply['availability']} but carries no data")
                if supply["availability"] in ("not_implemented", "withheld") and data is not None:
                    errors.append(f"[evals] {label}: {package_id} is {supply['availability']} and must carry no data")
                if data is not None:
                    for field in sorted(set(data) - fields):
                        errors.append(f"[evals] {label}: {package_id} field {field!r} is not a published field")
                    if supply["availability"] == "available":
                        for field in package["required_fields"]:
                            if field not in data:
                                errors.append(f"[evals] {label}: available {package_id} lacks required field {field!r}")
            in_profile = set(profile["guideline_ids"])
            scope = case["input"]["scope"]
            if scope["type"] == "targeted" and not set(scope["guideline_ids"]) <= in_profile:
                errors.append(f"[evals] {label}: targeted scope names guidelines outside {profile_id}")
            for defect in labels["defects"]:
                if not set(defect["acceptable_guideline_ids"]) <= in_profile:
                    errors.append(
                        f"[evals] {label}: defect {defect['id']} names guidelines outside {profile_id}"
                    )
        for guideline_id in named:
            if guideline_id not in guideline_ids:
                errors.append(f"[evals] {label}: guideline {guideline_id!r} is not an active guideline")
    return errors


def main() -> int:
    errors = _validate_schemas()
    if errors:
        sys.stderr.write("Validation FAILED:\n")
        for error in errors:
            sys.stderr.write(f"  - {error}\n")
        sys.stderr.write("\nSchema validation failed; skipped cross-reference and generated-output checks.\n")
        sys.stderr.write(f"\n{len(errors)} error(s).\n")
        return 1
    model = load_content_model()
    errors.extend(_validate_cross_references(model))
    errors.extend(_validate_tool_contract(model))
    errors.extend(_validate_generated(model))
    errors.extend(_validate_eval_cases(model))

    if errors:
        sys.stderr.write("Validation FAILED:\n")
        for error in errors:
            sys.stderr.write(f"  - {error}\n")
        sys.stderr.write(f"\n{len(errors)} error(s).\n")
        return 1
    print(
        "OK: "
        f"{len(model['guidelines'])} guidelines, "
        f"{len(model['review_profiles'])} review profiles, "
        f"{len(model['data_packages'])} data packages, "
        f"{len(model['prechecks'])} pre-checks validated."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
