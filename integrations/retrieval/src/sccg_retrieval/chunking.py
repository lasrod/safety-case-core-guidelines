"""Turning canonical records into embedding inputs.

Which fields are embedded, under which labels, is read from the record
sections in dist/retrieval_manifest.json, never kept here.

Policies:

- sccg-sections@1.0.0: one input sequence per record section (criterion,
  rationale, review questions, example of a defect, example of an acceptable
  argument, one per distinction note, tool guidance). Every input starts with
  the guideline id, title, and section label, so an example of a defect is
  never read as guidance.
- sccg-record-windows@1.0.0: a control. The whole record as one sequence, each
  field carrying its section and field label.

Fields are cut into units at line breaks, then at sentence ends; a list of
strings inside a list item, such as a marker's terms, is one comma-separated
unit. Units are packed greedily into inputs measured with the embedding
model's own tokenizer, prefixes and special tokens included. When a sequence
needs more than one input, the next input repeats the previous input's last
unit (overlap_units = 1) if it fits. A unit that does not fit on its own with
its heading fails the build: no input is ever truncated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

from .catalog import Catalog
from .errors import IndexBuildError

POLICY_VERSIONS = {"sccg-sections": "1.0.0", "sccg-record-windows": "1.0.0"}
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=\S)")


@dataclass(frozen=True)
class ChunkingConfig:
    policy: str = "sccg-sections"
    overlap_units: int = 1

    def __post_init__(self) -> None:
        if self.policy not in POLICY_VERSIONS:
            raise IndexBuildError(f"unknown chunking policy {self.policy!r}")
        if self.overlap_units < 0:
            raise IndexBuildError("overlap_units must not be negative")

    @property
    def version(self) -> str:
        return POLICY_VERSIONS[self.policy]

    @property
    def label(self) -> str:
        return f"{self.policy}@{self.version}"

    def as_dict(self, max_input_tokens: int) -> dict[str, Any]:
        return {
            "policy": self.policy,
            "version": self.version,
            "overlap_units": self.overlap_units,
            "unit_boundaries": "line breaks, then sentence ends; a list of strings inside a list item is one unit",
            "max_input_tokens": max_input_tokens,
            "on_overflow": "fail",
        }


@dataclass(frozen=True)
class Unit:
    field_path: str
    field_label: str
    text: str


@dataclass(frozen=True)
class Section:
    guideline_id: str
    section_id: str
    kind: str
    label: str
    heading: str
    units: tuple[Unit, ...]


@dataclass(frozen=True)
class Chunk:
    guideline_id: str
    section_id: str
    section_kind: str
    chunk_index: int
    chunk_count: int
    text: str
    token_count: int

    @property
    def section_key(self) -> str:
        return f"{self.section_id}#{self.chunk_index}"


def _split_prose(text: str) -> list[str]:
    units: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            units.extend(part.strip() for part in _SENTENCE_END.split(line) if part.strip())
    return units


def field_texts(record: dict[str, Any], path: str) -> list[tuple[str, bool]]:
    """Text values at a dotted path, each flagged True when it is a term list.

    [] steps into a list of objects. A list of strings found inside a list
    item, such as tool.markers[].terms, is returned as one comma-separated text.
    """
    values: list[tuple[Any, bool]] = [(record, False)]
    for part in path.split("."):
        is_list = part.endswith("[]")
        key = part[:-2] if is_list else part
        stepped: list[tuple[Any, bool]] = []
        for value, inside_item in values:
            if isinstance(value, dict) and key in value:
                stepped.append((value[key], inside_item))
        if is_list:
            stepped = [(item, True) for value, _ in stepped if isinstance(value, list) for item in value]
        values = stepped
    texts: list[tuple[str, bool]] = []
    for value, inside_item in values:
        if isinstance(value, list):
            strings = [str(item) for item in value if str(item).strip()]
            if inside_item:
                if strings:
                    texts.append((", ".join(strings), True))
            else:
                texts.extend((item, False) for item in strings)
        elif isinstance(value, str) and value.strip():
            texts.append((value, False))
        elif value is not None and not isinstance(value, (dict, str)):
            texts.append((str(value), False))
    return texts


def _units(record: dict[str, Any], fields: list[dict[str, str]], label_prefix: str = "") -> list[Unit]:
    units: list[Unit] = []
    for field in fields:
        label = f"{label_prefix}{field['label']}"
        for text, is_terms in field_texts(record, field["path"]):
            parts = [text.strip()] if is_terms else _split_prose(text)
            units.extend(Unit(field["path"], label, part) for part in parts)
    return units


def record_sections(catalog: Catalog, guideline_id: str, policy: str) -> list[Section]:
    record = catalog.record(guideline_id)
    title = record["title"]
    sections: list[Section] = []
    for definition in catalog.retrieval["record_sections"]:
        per_item = definition.get("per_item")
        if per_item:
            for item in record.get(per_item, []):
                item_key = item[definition["item_key"]]
                # Resolve the item's own fields by narrowing the path to this item.
                item_record = {per_item: [item]}
                units = _units(item_record, definition["fields"])
                sections.append(Section(
                    guideline_id,
                    f"{definition['id']}:{item_key}",
                    definition["kind"],
                    f"{definition['label']}, {item_key}",
                    f"{guideline_id} {title}. {definition['label']}, {item_key}:",
                    tuple(units),
                ))
        else:
            units = _units(record, definition["fields"])
            sections.append(Section(
                guideline_id,
                definition["id"],
                definition["kind"],
                definition["label"],
                f"{guideline_id} {title}. {definition['label']}:",
                tuple(units),
            ))
    sections = [section for section in sections if section.units]
    if policy == "sccg-sections":
        return sections
    if policy == "sccg-record-windows":
        units: list[Unit] = []
        for section in sections:
            units.extend(
                Unit(unit.field_path, f"{section.label}. {unit.field_label}", unit.text) for unit in section.units
            )
        return [Section(guideline_id, "record", "record", "Guideline record",
                        f"{guideline_id} {title}. Guideline record:", tuple(units))]
    raise IndexBuildError(f"unknown chunking policy {policy!r}")


def render(heading: str, units: list[Unit] | tuple[Unit, ...]) -> str:
    """Heading, then one line per field; a field's label starts its line."""
    lines = [heading]
    previous: str | None = None
    for unit in units:
        if unit.field_label != previous:
            lines.append(f"{unit.field_label}: {unit.text}")
            previous = unit.field_label
        else:
            lines[-1] += f" {unit.text}"
    return "\n".join(lines)


def pack(
    section: Section,
    count_tokens: Callable[[str], int],
    max_tokens: int,
    overlap_units: int,
) -> list[tuple[str, int]]:
    """Pack a section's units into inputs that fit, never cutting a unit."""

    def measure(units: list[Unit]) -> int:
        return count_tokens(render(section.heading, units))

    units = list(section.units)
    packed: list[tuple[str, int]] = []
    index = 0
    while index < len(units):
        start = index
        current: list[Unit] = []
        if packed and overlap_units and start > 0:
            overlap = units[max(0, start - overlap_units):start]
            if measure(overlap + [units[start]]) <= max_tokens:
                current = list(overlap)
        while index < len(units) and measure(current + [units[index]]) <= max_tokens:
            current.append(units[index])
            index += 1
        if index == start:
            tokens = measure([units[start]])
            raise IndexBuildError(
                f"{section.guideline_id} {section.section_id}: a unit of {tokens} tokens with its heading does not "
                f"fit the {max_tokens}-token model window ({units[start].text[:80]!r}); the build fails rather "
                "than truncate"
            )
        text = render(section.heading, current)
        packed.append((text, measure(current)))
    return packed


def build_chunks(
    catalog: Catalog,
    config: ChunkingConfig,
    count_tokens: Callable[[str], int],
    max_tokens: int,
) -> list[Chunk]:
    """Every embedding input for the catalogue, in catalogue and section order."""
    chunks: list[Chunk] = []
    for guideline_id in catalog.active_ids:
        for section in record_sections(catalog, guideline_id, config.policy):
            packed = pack(section, count_tokens, max_tokens, config.overlap_units)
            for index, (text, tokens) in enumerate(packed):
                chunks.append(Chunk(guideline_id, section.section_id, section.kind, index, len(packed), text, tokens))
    problems = verify_coverage(catalog, chunks, config.policy)
    if problems:
        raise IndexBuildError("source fields are not fully represented:\n  " + "\n  ".join(problems[:20]))
    return chunks


def _normalise(text: str) -> str:
    return " ".join(text.split())


def verify_coverage(catalog: Catalog, chunks: list[Chunk], policy: str) -> list[str]:
    """Every unit of every embedded field reaches some input of its guideline.

    Also checks that cutting a field into units lost no text, and that every
    guideline has at least one input. Needs no tokenizer.
    """
    problems: list[str] = []
    by_guideline: dict[str, list[Chunk]] = {}
    for chunk in chunks:
        by_guideline.setdefault(chunk.guideline_id, []).append(chunk)
    embedded_fields = [field for section in catalog.retrieval["record_sections"] for field in section["fields"]]
    for guideline_id in catalog.active_ids:
        own = by_guideline.get(guideline_id, [])
        if not own:
            problems.append(f"{guideline_id} has no embedding input")
            continue
        texts = [_normalise(chunk.text) for chunk in own]
        record = catalog.record(guideline_id)
        for field in embedded_fields:
            for text, is_terms in field_texts(record, field["path"]):
                parts = [text.strip()] if is_terms else _split_prose(text)
                if _normalise(" ".join(parts)) != _normalise(text):
                    problems.append(f"{guideline_id} {field['path']}: cutting into units lost text")
                for part in parts:
                    if not any(_normalise(part) in chunk_text for chunk_text in texts):
                        problems.append(f"{guideline_id} {field['path']}: {part[:60]!r} reaches no input")
        for section in record_sections(catalog, guideline_id, policy):
            if not any(chunk.section_id == section.section_id for chunk in own):
                problems.append(f"{guideline_id} section {section.section_id} has no input")
    return problems
