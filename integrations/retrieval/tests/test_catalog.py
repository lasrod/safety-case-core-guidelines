"""Canonical lookup: verified loading, exact records, explicit outcomes, profile scope."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.cli import main as cli_main
from sccg_retrieval.errors import IntegrityError, RetrievalError
from sccg_retrieval.hashing import sha256_json


def test_counts_come_from_the_catalogue(catalog: Catalog, rule_rows: dict) -> None:
    assert len(catalog.records) == len(rule_rows) == catalog.retrieval["active_guideline_count"]
    assert catalog.active_ids == catalog.retrieval["active_guideline_ids"]
    assert set(catalog.profiles) == set(catalog.retrieval["profile_registry"]["profile_ids"])


def test_exact_lookup_returns_the_published_row(catalog: Catalog, rule_rows: dict) -> None:
    for guideline_id, row in rule_rows.items():
        lookup = catalog.lookup(guideline_id)
        assert lookup.outcome == "found"
        assert lookup.record == row
        assert catalog.record_sha256(guideline_id) == sha256_json(row)


def test_unknown_and_retired_are_different_outcomes(catalog: Catalog) -> None:
    assert catalog.lookup("ZZ.1").outcome == "unknown"
    assert catalog.lookup("cl.1").outcome == "unknown", "lookup is exact, never case-folded"
    retired = catalog.lookup("AR.3")
    assert retired.outcome == "retired"
    assert retired.record is None
    assert retired.retirement is not None
    # One-to-many replacement, in published order.
    assert retired.retirement.replaced_by == ("AR.7", "AR.6")
    assert "Cite AR.7 for placement and AR.6 for missing context" in retired.retirement.note
    assert catalog.lookup("RD.6").retirement.replaced_by == ("RD.3", "SU.2")


def test_core_is_an_exact_projection(catalog: Catalog) -> None:
    fields = catalog.retrieval["assessment_core_fields"]
    for guideline_id in catalog.active_ids:
        core = catalog.core(guideline_id)
        assert list(core) == [field for field in fields if field in catalog.record(guideline_id)]
        for field, value in core.items():
            assert value == catalog.record(guideline_id)[field]
    # The CL.6 exception lives in the statement, so the core carries it.
    assert "unless the claim is intentionally kept at a higher level" in catalog.core("CL.6")["statement"]


def test_profile_resolution(catalog: Catalog) -> None:
    profile, resolved = catalog.resolve_profile(element="GSN Goal")
    assert profile["id"] == "claim_review" and resolved == {"element": "GSN Goal"}
    assert catalog.resolve_profile(element_role="evidence")[0]["id"] == "evidence_review"
    assert catalog.resolve_profile("claim_review", "CAE Claim")[0]["id"] == "claim_review"
    with pytest.raises(RetrievalError) as conflict:
        catalog.resolve_profile("claim_review", "GSN Solution")
    assert conflict.value.code == "ambiguous_profile_request"
    with pytest.raises(RetrievalError) as unknown:
        catalog.resolve_profile(element="GSN Widget")
    assert unknown.value.code == "unknown_element"
    with pytest.raises(RetrievalError) as missing:
        catalog.resolve_profile("no_such_review")
    assert missing.value.code == "unknown_profile"
    with pytest.raises(RetrievalError) as none:
        catalog.resolve_profile()
    assert none.value.code == "invalid_request"


def test_every_element_resolves_to_exactly_one_profile(catalog: Catalog) -> None:
    for entry in catalog.selectable_elements:
        profile, _ = catalog.resolve_profile(element=entry["element"])
        assert entry["element"] in profile["applies_to"]


def test_pass_scope_and_interpretation_only_neighbours(catalog: Catalog) -> None:
    scope = catalog.scope("claim_review", "reasoning")
    reasoning = next(entry for entry in catalog.passes("claim_review") if entry["id"] == "reasoning")
    assert scope.eligible_ids == tuple(reasoning["guideline_ids"])
    # In the profile, but in another pass.
    other_pass = catalog.guideline_scope(scope, "CL.1")
    assert other_pass == {"in_scope": False, "eligible_for_findings": False, "role": "interpretation_only",
                          "pass_id": "reasoning", "owning_pass_id": "wording"}
    # Outside the profile altogether: LF.5's note names EV.5.
    neighbours = {entry["id"]: entry for entry in catalog.neighbours(scope, "LF.5")}
    assert neighbours["EV.5"] == {"id": "EV.5", "in_scope": False, "role": "interpretation_only", "owning_pass_id": None}
    with pytest.raises(RetrievalError) as bad_pass:
        catalog.scope("claim_review", "style")
    assert bad_pass.value.code == "unknown_pass"
    with pytest.raises(RetrievalError) as orphan_pass:
        catalog.scope(None, "reasoning")
    assert orphan_pass.value.code == "invalid_request"


def test_discovery_scope_never_authorises_findings(catalog: Catalog) -> None:
    scope = catalog.scope(None)
    assert scope.mode == "discovery"
    assert scope.eligible_ids == tuple(catalog.active_ids)
    assert catalog.guideline_scope(scope, "CL.1")["eligible_for_findings"] is False


def test_pass_instruction_is_rendered_verbatim(catalog: Catalog) -> None:
    question = catalog.passes("claim_review")[0]["question"]
    rendered = catalog.render_pass_instruction(question)
    assert rendered == catalog.review_pass_instruction.replace("{question}", question)
    assert "{" not in rendered


def test_citation_url(catalog: Catalog) -> None:
    assert catalog.citation_url("CL.1") == "https://lasrod.github.io/safety-case-core-guidelines/#cl1"
    assert catalog.citation_url("SU.11").endswith("#su11")


def test_tampered_source_is_refused(catalog_copy: Path) -> None:
    rules = catalog_copy / "sccg.rules.jsonl"
    rules.write_text(rules.read_text(encoding="utf-8").replace("falsifiable", "falsifyable", 1), encoding="utf-8")
    with pytest.raises(IntegrityError, match="does not match the manifest"):
        Catalog.load(catalog_copy)


def test_missing_source_is_refused(catalog_copy: Path) -> None:
    (catalog_copy / "prechecks.json").unlink()
    with pytest.raises(IntegrityError, match="missing"):
        Catalog.load(catalog_copy)


def test_crlf_checkout_verifies_like_lf(catalog_copy: Path) -> None:
    for path in catalog_copy.iterdir():
        text = path.read_bytes().replace(b"\r\n", b"\n")
        path.write_bytes(text.replace(b"\n", b"\r\n"))
    assert Catalog.load(catalog_copy).catalog_id


def test_only_allowlisted_files_are_read(catalog_copy: Path) -> None:
    (catalog_copy / "evaluation_labels.jsonl").write_text('{"secret": "Tarrowmere"}\n', encoding="utf-8")
    loaded = Catalog.load(catalog_copy)
    assert set(loaded.texts) == set(loaded.source_names())
    assert not any("Tarrowmere" in text for text in loaded.texts.values())


def test_cli_get_reports_each_outcome(capsys: pytest.CaptureFixture[str], dist_dir: Path) -> None:
    assert cli_main(["catalog", "get", "CL.6", "AR.3", "XX.1", "--dist", str(dist_dir)]) == 0
    output = json.loads(capsys.readouterr().out)
    outcomes = {entry["requested_id"]: entry["outcome"] for entry in output["results"]}
    assert outcomes == {"CL.6": "found", "AR.3": "retired", "XX.1": "unknown"}
    assert output["results"][1]["retirement"]["replaced_by"] == ["AR.7", "AR.6"]
