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


def compact_json_text(data: Any, width: int = 200) -> str:
    """json_text, but a value that fits within `width` stays on one line.

    For large generated files: a fraction of the size, and a diff still shows what changed.
    """

    def render(value: Any, indent: int, lead: int) -> str:
        line = json.dumps(value, ensure_ascii=False, sort_keys=True)
        if not isinstance(value, (dict, list)) or not value or indent + lead + len(line) <= width:
            return line
        pad = " " * (indent + 2)
        if isinstance(value, dict):
            keys = [(json.dumps(key, ensure_ascii=False) + ": ", value[key]) for key in sorted(value)]
            rows = [pad + key + render(item, indent + 2, len(key)) for key, item in keys]
        else:
            rows = [pad + render(item, indent + 2, 0) for item in value]
        opening, closing = "{}" if isinstance(value, dict) else "[]"
        return opening + "\n" + ",\n".join(rows) + "\n" + " " * indent + closing

    return render(data, 0, 0) + "\n"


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
        "element_types": review_profiles["element_types"],
        "review_pass_instruction": review_profiles["review_pass_instruction"],
        "review_pass_merge": review_profiles["review_pass_merge"],
        "review_result": review_profiles["review_result"],
        "data_packages": data_packages["data_packages"],
        "availability_states": data_packages["availability_states"],
        "when_unavailable": data_packages["when_unavailable"],
        "when_partial": data_packages["when_partial"],
        "value_types": data_packages["value_types"],
        "item_types": data_packages["item_types"],
        "marker_matching": prechecks["marker_matching"],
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


def review_roles(model: dict[str, Any]) -> dict[str, str]:
    """Only entries with a role can be selected for review."""
    return {entry["element"]: entry["element_role"] for entry in model["element_types"] if "element_role" in entry}


def payload_schema(model: dict[str, Any]) -> dict[str, Any]:
    """dist/data_package_payloads.schema.json: what a tool sends in each package, as JSON Schema.

    A package's content is checked against definitions/<PACKAGE_ID>, an
    item against definitions/<item_type>. Fields the catalogue does not
    name are allowed, as value_types says.
    """
    definitions: dict[str, Any] = {}
    roles = review_roles(model)
    names = [entry["element"] for entry in model["element_types"]]

    def names_for(*allowed: str) -> list[str]:
        return [name for name, assigned in roles.items() if assigned in allowed]

    for item in model["item_types"]:
        fields = item_type_fields(model, item["id"])
        definitions[item["id"]] = {
            "description": item["description"],
            "type": "object",
            "required": [name for name, spec in fields.items() if spec["required"]],
            "properties": {
                name: {"description": spec["meaning"], **value_schema(model, spec["type"], spec.get("max_items"))}
                for name, spec in fields.items()
            },
        }
        if "element_type" in fields:
            item_schema = definitions[item["id"]]
            props = item_schema["properties"]
            props["element_type"]["enum"] = names_for("strategy") if item["id"] == "strategy_element" else names
            props["source_type"]["pattern"] = r"\S"
            item_schema.update({
                "if": {"properties": {"element_type": {"const": "Other"}}, "required": ["element_type"]},
                "then": {"required": ["source_type"]},
                "else": {"not": {"required": ["source_type"]}},
            })
    for item_id in ("challenge", "parent_element", "relationship_challenge"):
        definitions[item_id]["properties"]["resolution"]["enum"] = ["open", "answered", "sustained"]
    # The inventory is optional when unknown. A cut always carries the retained prefix.
    support = definitions["support_node"]
    support["dependencies"] = {"other_evidence_omitted": ["other_evidence_ids"]}
    support["properties"]["other_evidence_ids"].update(uniqueItems=True, items={"type": "string", "minLength": 1})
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
        if "element_type" in package["field_types"]:
            # EVIDENCE_ITEM describes the evidence selected for review.
            role = "evidence" if package["id"] == "EVIDENCE_ITEM" else package["element_role"]
            definition = definitions[package["id"]]
            definition["properties"]["element_type"]["enum"] = names_for(role)
            definition["not"] = {"required": ["source_type"]}

    # Shared item types have narrower meanings in these lists. Draft 7 ignores
    # siblings of $ref, so combine the item and its field constraint with allOf.
    def restrict_items(package: str, field: str, *allowed: str) -> None:
        prop = definitions[package]["properties"][field]
        constraint = {"properties": {"element_type": {"enum": names_for(*allowed)}}}
        prop["items"] = {"allOf": [prop["items"], constraint]}

    restrict_items("SUPPORTED_CLAIMS", "supported_claims", "claim", "challenge", "justification")
    restrict_items("SUPPORTED_CLAIMS", "intermediates", "strategy", "evidence")
    restrict_items("SUPPORTED_CLAIMS", "unresolved_references", "evidence")
    restrict_items("EVIDENCE_PATH", "evidence_items", "evidence")
    restrict_items("EVIDENCE_PATH", "undeveloped_elements", "claim", "strategy")
    intermediate = definitions["SUPPORTED_CLAIMS"]["properties"]["intermediates"]
    intermediate["items"]["allOf"].append({"not": {"required": ["other_evidence_ids"]}})
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "SCCG data package payloads",
        "description": (
            "The content a tool sends for each data package, generated from the catalogue's field_types and "
            "item_types. Check a package's content against definitions/<package id>, for example "
            "definitions/PARENT. A list respects its package or item field limit. A tool that held more "
            "reports the package as partial. " + model["value_types"]
        ),
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "definitions": definitions,
    }


# The codes and states whose meaning the generated result schema encodes.
RESULT_VOCABULARY = {
    "assessment_codes": ("finding", "no_finding", "not_applicable", "cannot_judge"),
    "pass_states": ("completed", "failed"),
    "review_states": ("complete", "incomplete", "not_performed"),
}


def _ids(entries: list[dict[str, Any]]) -> list[str]:
    return [entry["id"] for entry in entries]


def review_passes_of(profile: dict[str, Any]) -> list[tuple[str | None, list[str]]]:
    """(pass id, guideline ids) for each pass; a profile without passes is one pass with no id."""
    if profile.get("review_passes"):
        return [(item["id"], list(item["guideline_ids"])) for item in profile["review_passes"]]
    return [(None, list(profile["guideline_ids"]))]


def _unique_by(field: str, values: list[str | None]) -> dict[str, Any]:
    """Draft 7 uniqueItems compares whole objects. Forbid a repeated key in later slots.

    The caller bounds the array length by the number of possible values.
    """
    rules = []
    for value in values:
        matches = {"properties": {field: {"const": value}}}
        for i in range(len(values) - 1):
            rules.append({
                "if": {"items": [True] * i + [matches]},
                "then": {"items": [True] * (i + 1), "additionalItems": {"not": matches}},
            })
    return {"allOf": rules} if rules else {}


def _review_profile_constraint(profile: dict[str, Any], selected_ids: set[str]) -> dict[str, Any]:
    """Bind the element and every pass to the chosen profile, regardless of pass order."""
    profile_id = {"const": profile["id"]}
    packages = profile["required_data"] + profile["optional_data"]
    selected = [name for name in packages if name in selected_ids]
    pass_ids = [pass_id for pass_id, _ in review_passes_of(profile)]
    passes: dict[str, Any] = {
        "maxItems": len(pass_ids),
        "items": {"properties": {"profile_id": profile_id}},
    }
    passes.update(_unique_by("pass_id", pass_ids))
    return {
        "if": {"properties": {"profile_id": profile_id}},
        "then": {
            "properties": {
                "element_type": {"enum": profile["applies_to"]},
                "package_availability": {"propertyNames": {"enum": packages}},
                "passes": passes,
            },
            "allOf": [
                {
                    "if": {"properties": {"status": {"const": "complete"}}},
                    "then": {"properties": {"passes": {"minItems": len(pass_ids)}}},
                },
                {
                    "if": {"properties": {"status": {"const": "not_performed"}}},
                    "then": {"properties": {"package_availability": _subject_constraint(selected, selected, False)}},
                    "else": {"properties": {"package_availability": _subject_constraint(selected, packages, True)}},
                },
            ],
        },
    }


def _subject_constraint(selected: list[str], required: list[str], performed: bool) -> dict[str, Any]:
    """Every performed review has its subject and records even optional package states."""
    state = {"const": "available"} if performed else {"enum": ["empty", "withheld", "not_implemented"]}
    return {
        "required": required,
        "properties": {name: {"properties": {"state": state}} for name in selected},
    }


def _availability_schema(model: dict[str, Any]) -> dict[str, Any]:
    """Omissions can affect any supporting list, including lists without a size limit."""
    states = _ids(model["availability_states"])
    entries = {}
    for package in model["data_packages"]:
        lists = [
            name for name, kind in package["field_types"].items()
            if package["role"] == "supporting" and kind.startswith(LIST_PREFIX)
        ]
        # A bounded list inside a sent item contributes a total under its own name.
        for field in lists.copy():
            item = package["field_types"][field].removeprefix(LIST_PREFIX)
            if item not in SCALAR_TYPES:
                lists.extend(name for name, spec in item_type_fields(model, item).items()
                             if "max_items" in spec and name not in lists)
        entry = {
            "type": "object",
            "required": ["state"],
            "additionalProperties": False,
            "properties": {"state": {"enum": [s for s in states if s != "partial" or lists]}},
        }
        if lists:
            entry["properties"]["omitted"] = {
                "type": "object",
                "minProperties": 1,
                "additionalProperties": False,
                "properties": {field: {"type": "integer", "minimum": 1} for field in lists},
            }
            entry["if"] = {"properties": {"state": {"const": "partial"}}}
            entry["then"] = {"required": ["omitted"]}
            entry["else"] = {"not": {"required": ["omitted"]}}
        entries[package["id"]] = entry
    return {
        "description": "Package states recorded by the tool from the packets used for this review.",
        "type": "object",
        "additionalProperties": False,
        "properties": entries,
    }


def review_result_schema(model: dict[str, Any]) -> dict[str, Any]:
    """dist/review_result.schema.json: what a review returns, as JSON Schema.

    The root is one review of one element under one profile. A completed
    pass has exactly one assessment for each guideline it carries: a
    maxItems of the pass's size and a contains for each of its guidelines.
    """
    result = model["review_result"]
    meanings = {
        key: "; ".join(f"{entry['id']}: {entry['meaning']}" for entry in result[key])
        for key in RESULT_VOCABULARY
    }
    guideline_ids = [guideline["id"] for guideline in model["guidelines"]]
    definitions: dict[str, Any] = {
        "finding": {
            "description": "One defect under one guideline. It cites the guideline by id and does not restate its text.",
            "type": "object",
            "required": ["problem", "why_it_matters"],
            "properties": {
                "problem": {"description": "What is wrong with the element.", "type": "string", "minLength": 1},
                "why_it_matters": {"description": "Why it matters for this element.", "type": "string", "minLength": 1},
                "repair": {"description": "A suggested repair, using the guideline's repair where it has one.", "type": "string", "minLength": 1},
                "concerns": {
                    "description": "Ids of elements other than the selected one that the finding is about, such as the parent it is judged against.",
                    "type": "array",
                    "items": {"type": "string", "minLength": 1},
                },
            },
        },
        "assessment": {
            "description": "The result for one guideline. " + meanings["assessment_codes"],
            "type": "object",
            "required": ["guideline_id", "code"],
            "properties": {
                "guideline_id": {"type": "string", "enum": guideline_ids},
                "code": {"type": "string", "enum": _ids(result["assessment_codes"])},
                "findings": {"type": "array", "minItems": 1, "items": {"$ref": "#/definitions/finding"}},
                "cannot_judge": {
                    "description": "Identify the supporting package and explain why it was insufficient.",
                    "type": "object",
                    "required": ["package", "reason"],
                    "additionalProperties": False,
                    "properties": {
                        "package": {"type": "string"},
                        "reason": {"type": "string", "pattern": r"\S"},
                    },
                },
            },
            "allOf": [
                {
                    "if": {"properties": {"code": {"const": "finding"}}},
                    "then": {"required": ["findings"]},
                    "else": {"not": {"required": ["findings"]}},
                },
                {
                    "if": {"properties": {"code": {"const": "cannot_judge"}}},
                    "then": {"required": ["cannot_judge"]},
                    "else": {"not": {"required": ["cannot_judge"]}},
                },
            ],
        },
    }
    selected_ids = {p["id"] for p in model["data_packages"] if p["role"] == "selected_element"}
    passes = []
    for profile in model["review_profiles"]:
        supporting = [name for name in profile["required_data"] + profile["optional_data"] if name not in selected_ids]
        for pass_id, ids in review_passes_of(profile):
            name = profile["id"] if pass_id is None else f"{profile['id']}.{pass_id}"
            passes.append({"$ref": f"#/definitions/{name}"})
            definitions[name] = {
                "description": f"A pass of {profile['id']}" + (f", {pass_id}" if pass_id else ", which has no passes")
                + f": {len(ids)} guidelines, each assessed once when the pass completed.",
                "properties": {
                    "profile_id": {"const": profile["id"]},
                    "pass_id": {"const": pass_id},
                    "assessments": {
                        "maxItems": len(ids),
                        "items": {
                            "properties": {
                                "guideline_id": {"enum": ids},
                                "cannot_judge": {"properties": {"package": {"enum": supporting}}},
                            }
                        },
                    },
                },
                "if": {"properties": {"status": {"const": "completed"}}},
                "then": {
                    "properties": {
                        "assessments": {
                            "minItems": len(ids),
                            "allOf": [
                                {"contains": {"required": ["guideline_id"], "properties": {"guideline_id": {"const": each}}}}
                                for each in ids
                            ],
                        }
                    }
                },
                # Completed passes already require every ID within maxItems.
                "else": {"properties": {"assessments": _unique_by("guideline_id", ids)}},
            }
    definitions["pass_result"] = {
        "description": "The result of one pass. " + meanings["pass_states"],
        "type": "object",
        "required": ["profile_id", "pass_id", "status", "assessments"],
        "properties": {
            "profile_id": {"type": "string"},
            "pass_id": {"description": "The pass's id, or null for a profile without passes.", "type": ["string", "null"]},
            "status": {"type": "string", "enum": _ids(result["pass_states"])},
            "reason": {"description": "Why a failed pass failed.", "type": "string", "minLength": 1},
            "assessments": {"type": "array", "items": {"$ref": "#/definitions/assessment"}},
        },
        "if": {"properties": {"status": {"const": "failed"}}},
        "then": {"required": ["reason"]},
        "anyOf": passes,
    }
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "SCCG review result",
        "description": (
            "What a review of one element under one profile returns, generated from the catalogue's review_result "
            "and review_profiles. Send review_result.instruction with every review request. " + meanings["review_states"]
        ),
        "schema_version": model["schema_version"],
        "sccg_version": model["sccg_version"],
        "type": "object",
        "required": ["sccg_version", "profile_id", "element_id", "element_type", "status", "passes", "package_availability"],
        "properties": {
            "sccg_version": {"description": "The catalogue version the review applied.", "const": model["sccg_version"]},
            "profile_id": {"type": "string", "enum": [profile["id"] for profile in model["review_profiles"]]},
            "element_id": {"type": "string", "minLength": 1},
            "element_type": {"type": "string", "enum": list(review_roles(model))},
            "status": {"type": "string", "enum": _ids(result["review_states"])},
            "reason": {"description": "Why the review was not performed.", "type": "string", "pattern": r"\S"},
            "performed_by": {
                "description": "Who or what performed the review, so a person can tell an independent review from one by the argument's author.",
                "type": "string",
                "minLength": 1,
            },
            "partial_packages": False,
            "package_availability": _availability_schema(model),
            "passes": {"type": "array", "items": {"$ref": "#/definitions/pass_result"}},
        },
        "allOf": [
            *[_review_profile_constraint(profile, selected_ids) for profile in model["review_profiles"]],
            {
                "if": {"properties": {"status": {"const": "not_performed"}}},
                "then": {"required": ["reason"], "properties": {"passes": {"maxItems": 0}}},
            },
            {
                "if": {"properties": {"status": {"const": "complete"}}},
                "then": {"properties": {"passes": {"minItems": 1, "items": {"properties": {"status": {"const": "completed"}}}}}},
            },
            {
                "if": {"properties": {"status": {"const": "incomplete"}}},
                "then": {"properties": {"passes": {"contains": {"properties": {"status": {"const": "failed"}}}}}},
            },
        ],
        "definitions": definitions,
    }
