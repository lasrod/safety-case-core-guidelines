"""Shared helpers for SCCG content loading and deterministic generation."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
GUIDELINES_DIR = CONTENT / "guidelines"
TOOL_SUPPORT_DIR = CONTENT / "tool_support"
SCHEMAS = ROOT / "schemas"
DIST = ROOT / "dist"
GENERATED = ROOT / "generated"
TEMPLATES = ROOT / "templates"
DATA = ROOT / "_data"
INDEX = ROOT / "index.md"
TOC = DATA / "toc.yml"

LEGACY_GUIDELINE_KEYS = {"guideline", "why", "example", "tool_guidance"}
ID_RE = re.compile(r"^([A-Z]{2})\.(\d+)$")


class UniqueKeyLoader(yaml.SafeLoader):
    """A safe loader that refuses a mapping which names a key twice.

    PyYAML keeps the last value of a repeated key without a word, so a second
    `sccg_version` would silently replace the first. The error names the file,
    the key, and the lines of both occurrences.
    """

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: dict[Any, yaml.Node] = {}
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node, deep=True)
            try:
                first = seen.get(key)
            except TypeError:
                continue  # an unhashable key; the base constructor reports it
            if first is not None:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"found duplicate key {key!r} (first defined on line {first.start_mark.line + 1})",
                    key_node.start_mark,
                )
            seen[key] = key_node
        return super().construct_mapping(node, deep=deep)


class DuplicateKeyError(ValueError):
    pass


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate key {key!r}")
        result[key] = value
    return result


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as stream:
        return yaml.load(stream, Loader=UniqueKeyLoader)  # noqa: S506 - a SafeLoader subclass


def parse_json(text: str, label: str) -> Any:
    """Parse JSON, refusing an object that names a key twice."""
    try:
        return json.loads(text, object_pairs_hook=_unique_pairs)
    except DuplicateKeyError as error:
        raise DuplicateKeyError(f"{label}: {error}") from None


def load_json(path: Path) -> Any:
    return parse_json(path.read_text(encoding="utf-8"), str(path))


def json_text(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def jsonl_text(rows: list[dict[str, Any]]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)


def yaml_text(data: Any) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000)


def write_if_changed(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8", newline="\n")
    return True


def category_order_from_id_scheme(id_scheme: list[dict[str, Any]] | None) -> list[str]:
    if not id_scheme:
        return []
    return [entry["prefix"] for entry in id_scheme if isinstance(entry, dict) and entry.get("prefix")]


def category_sort_key(category_id: str, category_order: list[str]) -> tuple[int, str]:
    try:
        return (category_order.index(category_id), "")
    except ValueError:
        return (len(category_order), category_id)


def guideline_sort_key(guideline: dict[str, Any], category_order: list[str]) -> tuple[int, int, str]:
    guideline_id = guideline.get("id", "")
    match = ID_RE.match(guideline_id)
    if not match:
        return (len(category_order), 0, guideline_id)
    category_id, suffix = match.groups()
    return (category_sort_key(category_id, category_order)[0], int(suffix), guideline_id)


def slugify_anchor(text: str) -> str:
    text = text.lower().replace("_", " ")
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text).strip("-")


def format_references(refs: list[dict[str, Any]], source_names: dict[str, str]) -> str:
    parts: list[str] = []
    for ref in refs:
        source_id = ref.get("source_id", "")
        base = ref.get("display_name") or source_names.get(source_id) or source_id
        clauses = ref.get("clauses") or []
        if clauses:
            parts.append(f"{base} {'; '.join(clauses)}")
        else:
            parts.append(base)
    return ", ".join(parts)


def load_content_model() -> dict[str, Any]:
    sccg = load_yaml(CONTENT / "sccg.yaml")
    references = load_yaml(CONTENT / "references.yaml")
    review_profiles = load_yaml(TOOL_SUPPORT_DIR / "review_profiles.yaml")
    data_packages = load_yaml(TOOL_SUPPORT_DIR / "data_packages.yaml")
    data_package_diagram_layout = load_yaml(TOOL_SUPPORT_DIR / "data_package_diagram_layout.yaml")
    prechecks = load_yaml(TOOL_SUPPORT_DIR / "prechecks.yaml")
    authoring_guidance = load_yaml(TOOL_SUPPORT_DIR / "authoring_guidance.yaml")
    category_order = category_order_from_id_scheme(sccg.get("id_scheme"))

    categories: list[dict[str, Any]] = []
    guidelines: list[dict[str, Any]] = []
    category_files: dict[str, str] = {}
    for path in sorted(GUIDELINES_DIR.glob("*.yaml")):
        category_document = load_yaml(path)
        category = category_document["category"]
        category_id = category["id"]
        category_files[category_id] = path.name
        categories.append(category)
        guidelines.extend(category_document.get("guidelines", []))

    categories.sort(key=lambda category: category_sort_key(category["id"], category_order))
    guidelines.sort(key=lambda guideline: guideline_sort_key(guideline, category_order))

    return {
        "schema_version": sccg["schema_version"],
        "sccg_version": sccg["sccg_version"],
        "document": sccg["document"],
        "source_policy": sccg["source_policy"],
        "method_application_guidance": sccg["method_application_guidance"],
        "id_scheme": sccg["id_scheme"],
        "required_guideline_sections": sccg["required_guideline_sections"],
        "reference_sources": references["reference_sources"],
        "categories": categories,
        "guidelines": guidelines,
        "retired_guidelines": sccg["retired_guidelines"],
        "review_profiles": review_profiles["review_profiles"],
        "selectable_elements": review_profiles["selectable_elements"],
        "review_pass_instruction": review_profiles["review_pass_instruction"],
        "review_pass_merge": review_profiles["review_pass_merge"],
        "data_packages": data_packages["data_packages"],
        "availability_states": data_packages["availability_states"],
        "when_unavailable": data_packages["when_unavailable"],
        "when_partial": data_packages["when_partial"],
        "value_types": data_packages["value_types"],
        "item_types": data_packages["item_types"],
        "review_profile_diagram_layout": data_package_diagram_layout["review_profile_diagram_layout"],
        "prechecks": prechecks["prechecks"],
        "authoring_guidance": authoring_guidance["authoring_guidance"],
        "_category_files": category_files,
    }


def public_model(model: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in model.items() if not key.startswith("_")}


def guidelines_by_category(model: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    by_category = {category["id"]: [] for category in model["categories"]}
    source_names = {
        source["id"]: source["display_name"] for source in model["reference_sources"]
    }
    for guideline in model["guidelines"]:
        item = dict(guideline)
        item["anchor"] = slugify_anchor(guideline["id"])
        item.setdefault("distinguish_from", [])
        item["references_display"] = format_references(guideline.get("references", []), source_names)
        by_category.setdefault(guideline["category"], []).append(item)
    return by_category

# Field types, as value_types in data_packages.yaml writes them.
LIST_PREFIX = "list of "
SCALAR_TYPES: dict[str, dict[str, Any]] = {
    "string": {"type": "string"},
    "boolean": {"type": "boolean"},
    "positive integer": {"type": "integer", "minimum": 1},
}


class FieldTypeError(ValueError):
    """A field type that names nothing the catalogue defines."""


def item_type_fields(model: dict[str, Any], item_id: str) -> dict[str, dict[str, Any]]:
    """An item type's fields, those of the type it extends first."""
    by_id = {item["id"]: item for item in model["item_types"]}
    chain: list[dict[str, Any]] = []
    at: str | None = item_id
    while at is not None:
        if at not in by_id:
            raise FieldTypeError(f"item type {at!r} is not defined")
        if any(item["id"] == at for item in chain):
            raise FieldTypeError(f"item type {item_id!r} extends itself through {at!r}")
        chain.append(by_id[at])
        at = by_id[at].get("extends")
    # Published JSON sorts keys, so the order is fixed here rather than taken
    # from the source: a base type's fields first, then required before
    # optional, then by name.
    fields: dict[str, dict[str, Any]] = {}
    for item in reversed(chain):
        for name in sorted(item["fields"], key=lambda name: (not item["fields"][name]["required"], name)):
            fields[name] = item["fields"][name]
    return fields


def value_schema(model: dict[str, Any], type_name: str, max_items: int | None = None) -> dict[str, Any]:
    """The JSON Schema for one value of the given type."""
    if type_name.startswith(LIST_PREFIX):
        schema: dict[str, Any] = {"type": "array", "items": value_schema(model, type_name[len(LIST_PREFIX):])}
        if max_items is not None:
            schema["maxItems"] = max_items
        return schema
    if max_items is not None:
        raise FieldTypeError(f"max_items is set on {type_name!r}, which is not a list")
    if type_name in SCALAR_TYPES:
        return dict(SCALAR_TYPES[type_name])
    item_type_fields(model, type_name)  # raises if it names nothing
    return {"$ref": f"#/definitions/{type_name}"}


def payload_schema(model: dict[str, Any]) -> dict[str, Any]:
    """dist/data_package_payloads.schema.json: what a tool sends in each package, as JSON Schema.

    A package's content is checked against definitions/<PACKAGE_ID>, an
    item against definitions/<item_type>. Fields the catalogue does not
    name are allowed, as value_types says.
    """
    definitions: dict[str, Any] = {}
    for item in model["item_types"]:
        fields = item_type_fields(model, item["id"])
        definitions[item["id"]] = {
            "description": item["description"],
            "type": "object",
            "required": [name for name, spec in fields.items() if spec["required"]],
            "properties": {
                name: {"description": spec["meaning"], **value_schema(model, spec["type"])}
                for name, spec in fields.items()
            },
        }
    for package in model["data_packages"]:
        limits = package.get("max_items", {})
        definitions[package["id"]] = {
            "description": package["description"],
            "type": "object",
            "required": list(package["required_fields"]),
            "properties": {
                name: {
                    "description": package["field_meanings"][name],
                    **value_schema(model, package["field_types"][name], limits.get(name)),
                }
                for name in package["required_fields"] + package["optional_fields"]
            },
        }
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "SCCG data package payloads",
        "description": (
            "The content a tool sends for each data package, generated from the catalogue's field_types and "
            "item_types. Check a package's content against definitions/<package id>, for example "
            "definitions/PARENT. A list is never longer than the package's max_items; a tool that held more "
            "reports the package as partial. " + model["value_types"]
        ),
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "definitions": definitions,
    }
