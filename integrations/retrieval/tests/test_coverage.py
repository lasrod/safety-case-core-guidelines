"""Coverage: delivered is not assessed, and an unfinished review is never a clean one."""
from __future__ import annotations

from jsonschema import Draft7Validator

from sccg_retrieval.coverage import ReviewLedger
from sccg_retrieval.service import RetrievalService

from conftest import load_schema

COVERAGE = Draft7Validator(load_schema("review_coverage.schema.json"))
PACKAGES_OK = {"SELECTED_CLAIM": "available", "PARENT": "available", "CHILDREN": "empty"}
REQUIRED = ["SELECTED_CLAIM", "PARENT", "CHILDREN"]


def ledger(service: RetrievalService, **kwargs) -> ReviewLedger:
    entry = ReviewLedger("rev-1", service.catalog, service.provenance(), "claim_review", **kwargs)
    entry.set_context(dict(PACKAGES_OK), REQUIRED, "SELECTED_CLAIM")
    return entry


def checked(record: dict) -> dict:
    errors = list(COVERAGE.iter_errors(record))
    assert not errors, [e.message for e in errors[:5]]
    return record


def judge_all(entry: ReviewLedger, service: RetrievalService, judgment="no_finding_on_supplied_data") -> None:
    for item in service.catalog.passes("claim_review"):
        entry.record_judgments(item["id"], [{"guideline_id": g, "judgment": judgment} for g in item["guideline_ids"]], [])
        entry.record_pass(item["id"], "completed")


def test_full_profile_review_with_everything_delivered_completes(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_prompt_delivery(service.catalog.profiles["claim_review"]["guideline_ids"])
    judge_all(entry, service)
    result = checked(entry.result())
    assert result["execution"] == "completed" and not result["unassessed_guideline_ids"]
    assert result["context_limitations"] == [{"package_id": "CHILDREN", "availability": "empty", "required": True}]


def test_judgment_without_delivery_does_not_count(service: RetrievalService) -> None:
    entry = ledger(service)
    response = service.search_guidelines({"index_id": service.index_id, "queries": ["claim wording"],
                                          "profile_id": "claim_review", "pass_id": "wording"})
    entry.record_tool_response(response)
    delivered = {g["id"] for g in response["guidelines"]}
    judge_all(entry, service)
    result = checked(entry.result())
    assert result["execution"] == "incomplete"
    assert set(result["assessed_guideline_ids"]) == delivered
    assert {v["code"] for v in result["invariant_violations"]} == {"assessed_without_delivery"}


def test_delivery_alone_is_not_assessment(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_prompt_delivery(service.catalog.profiles["claim_review"]["guideline_ids"])
    for item in service.catalog.passes("claim_review"):
        entry.record_pass(item["id"], "completed")
    result = checked(entry.result())
    assert result["execution"] == "incomplete" and len(result["unassessed_guideline_ids"]) == 33
    assert all(g["delivery"] == "full" and g["judgment"] == "not_assessed" for g in result["guidelines"])


def test_failed_pass_makes_the_review_incomplete(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_prompt_delivery(service.catalog.profiles["claim_review"]["guideline_ids"])
    judge_all(entry, service)
    entry.record_pass("sufficiency", "failed", attempts=2)
    result = checked(entry.result())
    assert result["execution"] == "incomplete"
    assert any("sufficiency" in reason for reason in result["execution_reasons"])


def test_recovered_pass_completes_but_stays_visible(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_prompt_delivery(service.catalog.profiles["claim_review"]["guideline_ids"])
    judge_all(entry, service)
    entry.record_pass("sufficiency", "recovered", attempts=2, recovery="retry")
    result = checked(entry.result())
    assert result["execution"] == "completed"
    assert {"id": "sufficiency", "status": "recovered", "attempts": 2, "recovery": "retry"} in result["passes"]


def test_unavailable_selected_element_is_no_review_not_a_clean_one(service: RetrievalService) -> None:
    entry = ReviewLedger("rev-2", service.catalog, service.provenance(), "claim_review")
    entry.set_context({"SELECTED_CLAIM": "withheld", "PARENT": "available"}, REQUIRED, "SELECTED_CLAIM")
    entry.record_judgments("wording", [], [{"guideline_id": "CL.1", "location": "SELECTED_CLAIM.text",
                                            "explanation": "invented"}])
    result = checked(entry.result())
    assert result["execution"] == "not_performed"
    assert result["findings"] == [] and result["assessed_guideline_ids"] == []
    assert {v["code"] for v in result["invariant_violations"]} >= {"findings_without_review"}


def test_exhausted_budget_is_incomplete(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_prompt_delivery(service.catalog.profiles["claim_review"]["guideline_ids"])
    judge_all(entry, service)
    entry.record_tool_response({"tool": "sccg_search_guidelines", "status": "error",
                                "retrieval_status": "budget_exhausted", "provenance": service.provenance()})
    result = checked(entry.result())
    assert result["execution"] == "incomplete" and result["retrieval"]["statuses"]["budget_exhausted"] == 1


def test_findings_are_kept_only_in_their_own_pass_and_scope(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_prompt_delivery(service.catalog.profiles["claim_review"]["guideline_ids"] + ["EV.5"])
    entry.record_judgments("reasoning", [{"guideline_id": "LF.3", "judgment": "finding"}], [
        {"guideline_id": "LF.3", "location": "SELECTED_CLAIM.text", "explanation": "argues from absence"},
        {"guideline_id": "CL.5", "location": "SELECTED_CLAIM.text", "explanation": "unbounded"},
        {"guideline_id": "EV.5", "location": "EVIDENCE_ITEM", "explanation": "neighbour"},
        {"guideline_id": "AR.3", "location": "SELECTED_CLAIM.text", "explanation": "retired id"},
    ])
    result = checked(entry.result())
    assert [f["guideline_id"] for f in result["findings"]] == ["LF.3"]
    reasons = {f["guideline_id"]: f["discard_reason"] for f in result["discarded_findings"]}
    assert reasons == {"CL.5": "outside_pass", "EV.5": "interpretation_only", "AR.3": "unknown_or_retired_id"}


def test_targeted_scope_is_declared_up_front(service: RetrievalService) -> None:
    entry = ledger(service, scope_type="targeted", guideline_ids=["LF.1", "LF.3"])
    entry.record_prompt_delivery(["LF.1", "LF.3"])
    entry.record_judgments("reasoning", [{"guideline_id": "LF.1", "judgment": "no_finding_on_supplied_data"},
                                         {"guideline_id": "LF.3", "judgment": "limited_assessment_on_supplied_data",
                                          "limitation": "EVIDENCE_BASIS withheld"},
                                         {"guideline_id": "LF.7", "judgment": "no_finding_on_supplied_data"}], [])
    entry.record_pass("reasoning", "completed")
    result = checked(entry.result())
    assert result["execution"] == "completed" and result["requested_scope"]["pass_ids"] == ["reasoning"]
    assert {v["code"] for v in result["invariant_violations"]} == {"out_of_scope_assessment"}


def test_mixed_index_delivery_is_rejected(service: RetrievalService) -> None:
    entry = ledger(service)
    entry.record_delivery("CL.1", "full", "sccg-0.10.0-ffffffffffffffff")
    assert entry.delivery == {}
    result = checked(entry.result())
    assert any(v["code"] == "mixed_index" for v in result["invariant_violations"])


def test_result_is_repeatable(service: RetrievalService) -> None:
    entry = ledger(service)
    judge_all(entry, service)
    assert entry.result() == entry.result()
