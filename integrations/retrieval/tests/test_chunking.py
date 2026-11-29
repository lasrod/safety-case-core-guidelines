"""Sections: labelled, deterministic, complete, and never truncated."""
from __future__ import annotations

from collections import Counter

import pytest

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig, Chunk, build_chunks, record_sections, verify_coverage
from sccg_retrieval.errors import IndexBuildError


def words(text: str) -> int:
    return len(text.split()) + 2


def test_sections_are_deterministic(catalog: Catalog) -> None:
    first = build_chunks(catalog, ChunkingConfig(), words, 80)
    second = build_chunks(catalog, ChunkingConfig(), words, 80)
    assert first == second


def test_every_section_kind_is_labelled(catalog: Catalog) -> None:
    chunks = build_chunks(catalog, ChunkingConfig(), words, 80)
    for chunk in chunks:
        record = catalog.record(chunk.guideline_id)
        assert chunk.text.startswith(f"{chunk.guideline_id} {record['title']}. ")
        if chunk.section_kind == "example_of_defect":
            assert "Example of a defect, which does not satisfy this guideline:" in chunk.text.splitlines()[0]
        if chunk.section_kind == "example_of_acceptable_argument":
            assert "Example of an acceptable argument" in chunk.text.splitlines()[0]
    kinds = Counter(chunk.section_kind for chunk in chunks if chunk.chunk_index == 0)
    for kind in ("criterion", "interpretation", "review_questions", "example_of_defect",
                 "example_of_acceptable_argument", "tool_guidance"):
        assert kinds[kind] == len(catalog.active_ids), kind
    assert kinds["distinction"] == sum(len(catalog.record(gid)["distinguish_from"]) for gid in catalog.active_ids)


def test_one_distinction_section_per_note(catalog: Catalog) -> None:
    sections = {s.section_id: s for s in record_sections(catalog, "AR.6", "sccg-sections")}
    for entry in catalog.record("AR.6")["distinguish_from"]:
        section = sections[f"distinction:{entry['id']}"]
        assert " ".join(unit.text for unit in section.units) == " ".join(entry["note"].split())


def test_no_input_exceeds_the_window_and_splits_overlap(catalog: Catalog) -> None:
    limit = 80
    chunks = build_chunks(catalog, ChunkingConfig(overlap_units=1), words, limit)
    assert max(chunk.token_count for chunk in chunks) <= limit
    assert all(words(chunk.text) == chunk.token_count for chunk in chunks)
    split = [c for c in chunks if c.chunk_count > 1]
    assert split, "the test window should force some sections to split"
    by_section: dict[tuple[str, str], list[Chunk]] = {}
    for chunk in split:
        by_section.setdefault((chunk.guideline_id, chunk.section_id), []).append(chunk)
    overlapping = 0
    for parts in by_section.values():
        for before, after in zip(parts, parts[1:]):
            last_line = before.text.splitlines()[-1]
            if last_line.split(": ", 1)[-1].split(". ")[-1] in after.text:
                overlapping += 1
    assert overlapping, "split sections should repeat a unit across the boundary"


def test_a_unit_that_cannot_fit_fails_instead_of_truncating(catalog: Catalog) -> None:
    with pytest.raises(IndexBuildError, match="rather than truncate"):
        build_chunks(catalog, ChunkingConfig(), words, 30)


def test_coverage_check_catches_a_dropped_unit(catalog: Catalog) -> None:
    chunks = build_chunks(catalog, ChunkingConfig(), words, 256)
    victim = next(c for c in chunks if c.guideline_id == "CL.6" and c.section_id == "criterion")
    damaged = [c for c in chunks if c is not victim]
    damaged.append(Chunk(victim.guideline_id, victim.section_id, victim.section_kind, 0, 1,
                         victim.text.replace("unless the claim is intentionally kept at a higher level", ""),
                         victim.token_count))
    problems = verify_coverage(catalog, damaged, "sccg-sections")
    assert any("CL.6 statement" in problem for problem in problems)


def test_record_windows_control(catalog: Catalog) -> None:
    chunks = build_chunks(catalog, ChunkingConfig("sccg-record-windows"), words, 120)
    assert {chunk.section_id for chunk in chunks} == {"record"}
    defect_lines = [line for c in chunks for line in c.text.splitlines() if line.startswith("Example of a defect")]
    assert len({c.guideline_id for c in chunks}) == len(catalog.active_ids)
    assert defect_lines and all("Defective text" in line or "Problem" in line for line in defect_lines)


def test_unknown_policy_is_refused() -> None:
    with pytest.raises(IndexBuildError):
        ChunkingConfig("whole-file")
