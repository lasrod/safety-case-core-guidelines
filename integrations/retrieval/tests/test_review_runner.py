"""The review runner, offline: arms, completion, failures, accounting, boundaries, scoring, conclusions."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig
from sccg_retrieval.embedding import HashEmbedder
from sccg_retrieval.evaluation.cases import load_suite
from sccg_retrieval.evaluation.providers import ScriptedProvider, request_cost
from sccg_retrieval.evaluation.review_eval import (blocked_run, load_pricing, load_settings, preconditions,
                                                   run_review_eval)
from sccg_retrieval.evaluation.review_runner import Spend, run_review
from sccg_retrieval.evaluation.scoring import conclude, paired_bootstrap, score_review
from sccg_retrieval.index import build_index

from conftest import EVALS, load_schema, open_service

SUITES = EVALS / "suites"
COVERAGE = Draft7Validator(load_schema("review_coverage.schema.json"))


@pytest.fixture(scope="module")
def review_service(tmp_path_factory, catalog: Catalog, hash_config):
    home = tmp_path_factory.mktemp("review-home")
    build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), home, promote_after=True)
    service = open_service(home, hash_config)
    yield service
    service.close()


@pytest.fixture(scope="module")
def dev_cases() -> dict[str, dict]:
    return {case["id"]: case for case in load_suite(SUITES / "review-dev.json").cases}


def claim_case(dev_cases):
    return next(c for c in dev_cases.values() if c["input"]["profile_id"] == "claim_review"
                and c["input"]["scope"]["type"] == "full_profile" and c["labels"]["expected_outcome"] == "review")


def review(case, arm, service, provider=None, cap=None, **overrides):
    settings = {**load_settings(), **overrides}
    provider = provider or ScriptedProvider()
    return run_review(case, arm, 0, service, provider, settings, load_pricing(), Spend(cap)), provider


def test_labels_never_reach_the_model(review_service, dev_cases) -> None:
    provider = ScriptedProvider()
    for case in dev_cases.values():
        for arm in ("A", "B", "C"):
            review(case, arm, review_service, provider)
    sent = json.dumps(provider.requests)
    for case in dev_cases.values():
        labels = case["labels"]
        for defect in labels["defects"]:
            assert defect["description"] not in sent
        for aspect in labels["clean_aspects"] + labels.get("permitted_limitations", []):
            assert aspect.get("note", aspect.get("reason")) not in sent
        if labels.get("explanation"):
            assert labels["explanation"] not in sent
    assert "acceptable_guideline_ids" not in sent and "adjudication_status" not in sent


def test_arm_a_sends_records_and_b_starts_without_them(review_service, dev_cases) -> None:
    case = claim_case(dev_cases)
    a_result, a_provider = review(case, "A", review_service)
    assert a_result["execution"] == "completed" and a_result["totals"]["tool_calls"] == 0
    first = a_provider.requests[0]["messages"][0]["content"]
    assert "<guidelines>" in first and review_service.catalog.review_pass_instruction.split("{question}")[0] in first
    assert {g["delivery"] for g in a_result["coverage"]["guidelines"]} == {"full"}
    b_result, b_provider = review(case, "B", review_service)
    assert "<guidelines>" not in b_provider.requests[0]["messages"][0]["content"]
    assert b_provider.requests[0]["tools"] == ["sccg_get_review_profile", "sccg_search_guidelines",
                                               "sccg_get_guidelines", "submit_review"]
    assert b_result["execution"] == "incomplete", "partial coverage is reported, never relabelled targeted"
    assert b_result["coverage"]["requested_scope"]["type"] == "full_profile"
    assert b_result["coverage"]["unassessed_guideline_ids"]


def test_arm_c_completes_coverage_and_counts_it(review_service, dev_cases) -> None:
    result, _ = review(claim_case(dev_cases), "C", review_service)
    coverage = result["coverage"]
    assert not list(COVERAGE.iter_errors(coverage))
    assert result["execution"] == "completed" and not coverage["unassessed_guideline_ids"]
    assert result["totals"]["completion_calls"] >= 1
    assert coverage["retrieval"]["completion_calls"] == result["totals"]["completion_calls"]
    assert "core" in {g["delivery"] for g in coverage["guidelines"]}
    assert result["totals"]["model_requests"] > 4 and result["totals"]["returned_record_bytes"] > 0


def test_no_review_makes_no_request(review_service, dev_cases) -> None:
    case = next(c for c in dev_cases.values() if c["labels"]["expected_outcome"] == "no_review")
    for arm in ("A", "B", "C"):
        result, provider = review(case, arm, review_service)
        assert result["execution"] == "not_performed" and not provider.requests
        assert score_review(case, result)["outcome_correct"]


def test_unrecovered_pass_failure_is_incomplete(review_service, dev_cases) -> None:
    provider = ScriptedProvider(skip_submit_passes={"reasoning"})
    result, _ = review(claim_case(dev_cases), "A", review_service, provider)
    passes = {p["id"]: p for p in result["coverage"]["passes"]}
    assert passes["reasoning"] == {"id": "reasoning", "status": "failed", "attempts": 2, "recovery": None}
    assert result["execution"] == "incomplete" and result["totals"]["pass_retries"] == 1
    nudges = [r for r in provider.requests if r["context"]["pass_id"] == "reasoning"]
    assert len(nudges) == 4, "each attempt is the request and one reminder"


def test_spend_cap_stops_and_is_reported(review_service, dev_cases) -> None:
    result, _ = review(claim_case(dev_cases), "A", review_service, cap=0.01)
    assert result["spend_cap_reached"] and result["execution"] == "incomplete"
    assert any(p["status"] in ("failed", "not_run") for p in result["coverage"]["passes"])


def test_cost_uses_provider_usage_and_pinned_prices() -> None:
    usage = {"input_tokens": 1_000_000, "output_tokens": 100_000, "cache_read_input_tokens": 500_000,
             "cache_creation_input_tokens": 200_000}
    assert request_cost(usage, "claude-opus-5-5", load_pricing()) == pytest.approx(4.0 + 2.0 + 0.1 + 1.0)
    assert request_cost(usage, "unknown-model", load_pricing()) is None


def _synthetic(case_labels, findings, limitations=()):
    case = {"id": "rev-dev-x", "labels": case_labels}
    result = {"arm": "C", "repetition": 0, "execution": "completed",
              "coverage": {"findings": findings, "context_limitations": list(limitations), "invariant_violations": [],
                           "discarded_findings": [], "unassessed_guideline_ids": []},
              "totals": {key: 0 for key in ("cost_usd", "wall_ms", "model_requests", "input_tokens", "output_tokens",
                                            "cache_read_input_tokens", "tool_calls", "completion_calls",
                                            "pass_retries", "failed_requests")}}
    return case, result


def test_scoring_separates_detection_attribution_and_noise() -> None:
    labels = {"expected_outcome": "review",
              "defects": [{"id": "d1", "location": "SELECTED_CLAIM.text", "description": "x",
                           "acceptable_guideline_ids": ["CL.6"], "critical": True},
                          {"id": "d2", "location": "EVIDENCE_PATH", "description": "y",
                           "acceptable_guideline_ids": ["EV.1"]}],
              "clean_aspects": [{"guideline_ids": ["RD.4"], "note": "no promotional words"}]}
    findings = [
        {"guideline_id": "CL.6", "location": "SELECTED_CLAIM.text", "explanation": ""},
        {"guideline_id": "AR.1", "location": "EVIDENCE_PATH.path", "explanation": ""},
        {"guideline_id": "RD.4", "location": "SELECTED_CLAIM.text", "explanation": ""},
        {"guideline_id": "SU.1", "location": "EVIDENCE_BASIS.basis", "explanation": ""},
    ]
    case, result = _synthetic(labels, findings, [{"package_id": "EVIDENCE_BASIS", "availability": "withheld"}])
    score = score_review(case, result)
    detected = {d["id"]: (d["detected"], d["detected_any_guideline"]) for d in score["defects"]}
    assert detected == {"d1": (True, True), "d2": (False, True)}
    assert (score["true_positive"], score["false_positive"], score["unlabelled"]) == (1, 1, 2)
    assert score["absence_violations"] == 1


def test_bootstrap_is_paired_and_seeded() -> None:
    scores = []
    for index in range(8):
        for arm, detected in (("A", True), ("C", index % 2 == 0)):
            scores.append({"case_id": f"c{index}", "arm": arm, "diagnostic": False, "true_positive": 1,
                           "false_positive": 0, "cost_usd": 1.0,
                           "defects": [{"detected": detected, "critical": False}]})
    first = paired_bootstrap(scores, "C", "A", "recall")
    assert first == paired_bootstrap(scores, "C", "A", "recall")
    assert first["difference"] == -0.5 and first["interval"][0] < -0.5 < first["interval"][1]


def test_conclusions_never_overreach(review_service) -> None:
    suite = load_suite(SUITES / "review-dev.json")
    run = run_review_eval(suite, review_service, ScriptedProvider(), load_settings(), load_pricing(), ["A", "C"], 1,
                          None)
    errors = [e.message for e in Draft7Validator(load_schema("retrieval_eval_run.schema.json")).iter_errors(run)]
    assert not errors, errors[:5]
    assert run["aggregate"]["conclusion"]["conclusion"] == "not_a_measurement"
    assert any(note.startswith("OFFLINE PLUMBING CHECK") for note in run["notes"])
    measured = {**run, "configuration": {**run["configuration"], "model": {"measures": True}}}
    scores = [r["score"] for r in run["results"]]
    verdict = conclude(measured, suite.cases, scores, run["aggregate"]["by_arm"])
    assert verdict["conclusion"] in ("inconclusive", "revise")
    assert any("adjudicated" in reason for reason in verdict["reasons"])


def test_blocked_preconditions_are_precise() -> None:
    dev = load_suite(SUITES / "review-dev.json")
    reasons = preconditions(dev, "anthropic", "no Anthropic credential", None, False)
    assert len(reasons) == 2 and "credential" in reasons[0] and "spending budget" in reasons[1]
    test = load_suite(SUITES / "review-test.json", final=True)
    assert any("adjudicated" in r for r in preconditions(test, "anthropic", None, 5.0, False))
    assert preconditions(test, "anthropic", None, 5.0, True) == []
    record = blocked_run(dev, ["A", "B", "C"], reasons, load_settings())
    assert not list(Draft7Validator(load_schema("retrieval_eval_run.schema.json")).iter_errors(record))
    assert "results" not in record and record["status"] == "blocked"
