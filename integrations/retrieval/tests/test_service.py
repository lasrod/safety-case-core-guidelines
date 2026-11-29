"""The tool contract: scope, ranking by guideline, whole records, budgets, explicit outcomes."""
from __future__ import annotations

from typing import Any

import pytest
from jsonschema import Draft7Validator

from sccg_retrieval.errors import IncompatibleEmbedderError
from sccg_retrieval.hashing import sha256_json
from sccg_retrieval.search import group_hits
from sccg_retrieval.service import RetrievalService

from conftest import load_schema

RESPONSE = Draft7Validator(load_schema("retrieval_response.schema.json"))


def valid(response: dict[str, Any]) -> dict[str, Any]:
    errors = sorted(RESPONSE.iter_errors(response), key=lambda e: list(e.absolute_path))
    assert not errors, [f"{list(e.absolute_path)}: {e.message}" for e in errors[:5]]
    return response


def variant(service: RetrievalService, **overrides) -> RetrievalService:
    """Same index and ranker, other limits; Qdrant local storage admits one client."""
    return RetrievalService(service.handle, None, service.config.with_overrides(**overrides), ranker=service.ranker)


def search(service: RetrievalService, *queries: str, **extra) -> dict[str, Any]:
    return valid(service.search_guidelines({"index_id": service.index_id, "queries": list(queries), **extra}))


def test_profile_tool_returns_scope_without_bodies(service: RetrievalService) -> None:
    response = valid(service.get_review_profile({"element": "GSN Goal"}))
    assert response["status"] == "ok" and response["guideline_bodies_included"] is False
    assert response["provenance"]["index_id"] == service.index_id
    assert response["expected_guideline_ids"] == service.catalog.profiles["claim_review"]["guideline_ids"]
    assert [p["id"] for p in response["passes"]] == ["wording", "structure", "sufficiency", "reasoning"]
    for entry in response["passes"]:
        assert entry["instruction"] == service.catalog.review_pass_instruction.replace("{question}", entry["question"])
    assert response["when_unavailable"] == service.catalog.when_unavailable
    assert response["profile"]["selected_element_package"] == "SELECTED_CLAIM"
    assert "statement" not in str(response["profile"])


def test_review_search_only_returns_the_pass(service: RetrievalService) -> None:
    eligible = set(service.catalog.scope("claim_review", "reasoning").eligible_ids)
    response = search(service, "the argument relies on nothing having gone wrong", "evidence chosen to look good",
                      profile_id="claim_review", pass_id="reasoning")
    assert response["mode"] == "review" and response["retrieval_status"] == "succeeded"
    for query in response["queries"]:
        assert {r["guideline_id"] for r in query["results"]} <= eligible
    for entry in response["guidelines"]:
        assert entry["scope"]["eligible_for_findings"] and entry["scope"]["role"] == "assessable"
    assert any("Only guidelines of pass reasoning" in notice for notice in response["notices"])


def test_results_are_distinct_guidelines_with_whole_records(service: RetrievalService) -> None:
    response = search(service, "claim evidence argument", "claim evidence argument", limit=5,
                      profile_id="claim_review")
    for query in response["queries"]:
        ids = [r["guideline_id"] for r in query["results"]]
        assert len(ids) == len(set(ids)) == 5, "several sections of one guideline count once"
    delivered = [entry["id"] for entry in response["guidelines"]]
    assert len(delivered) == len(set(delivered)), "a record is delivered once per batch"
    for entry in response["guidelines"]:
        assert entry["record"] == service.catalog.record(entry["id"])
        assert entry["record_sha256"] == sha256_json(entry["record"])
        assert entry["citation_url"].endswith("#" + entry["id"].lower().replace(".", ""))


def test_crowding_is_impossible() -> None:
    hits = [("A.1", f"s{i}", 0, 0.9 - i * 0.001) for i in range(20)] + [("B.1", "s", 0, 0.5), ("C.1", "s", 0, 0.4)]
    ranked = group_hits(hits, {"A.1": 0, "B.1": 1, "C.1": 2}, 3, 3)
    assert [hit.guideline_id for hit in ranked] == ["A.1", "B.1", "C.1"]
    assert len(ranked[0].sections) == 3


def test_fewer_than_requested_is_reported(service: RetrievalService) -> None:
    response = search(service, "a challenge to a claim", profile_id="challenge_review", limit=10)
    query = response["queries"][0]
    assert query["eligible_guideline_count"] == 4
    assert query["returned_count"] == 4 and query["fewer_than_requested"] is True


def test_discovery_mode_says_it_is_not_a_review(service: RetrievalService) -> None:
    response = search(service, "how should I word an assumption")
    assert response["mode"] == "discovery"
    assert any(notice.startswith("Discovery mode") for notice in response["notices"])
    assert all(not entry["scope"]["eligible_for_findings"] for entry in response["guidelines"])


def test_out_of_pass_neighbour_is_interpretation_only(service: RetrievalService) -> None:
    response = valid(service.get_guidelines({"index_id": service.index_id, "ids": ["LF.5", "EV.5", "CL.1"],
                                             "profile_id": "claim_review", "pass_id": "reasoning"}))
    by_id = {r["requested_id"]: r for r in response["results"]}
    lf5 = by_id["LF.5"]["guideline"]
    assert lf5["scope"]["role"] == "assessable"
    assert {"id": "EV.5", "in_scope": False, "role": "interpretation_only", "owning_pass_id": None} in lf5["neighbours"]
    assert lf5["record"]["distinguish_from"] == service.catalog.record("LF.5")["distinguish_from"]
    assert by_id["EV.5"]["guideline"]["scope"]["eligible_for_findings"] is False
    assert by_id["CL.1"]["guideline"]["scope"]["owning_pass_id"] == "wording"


def test_exact_lookup_outcomes_are_distinct(service: RetrievalService) -> None:
    response = valid(service.get_guidelines({"index_id": service.index_id, "ids": ["CL.6", "AR.3", "QQ.9", "CL.6"]}))
    outcomes = [(r["requested_id"], r["outcome"]) for r in response["results"]]
    assert outcomes == [("CL.6", "found"), ("AR.3", "retired"), ("QQ.9", "unknown")]
    retirement = response["results"][1]["retirement"]
    assert [r["id"] for r in retirement["replaced_by"]] == ["AR.7", "AR.6"]
    assert retirement["note"] == service.catalog.retired["AR.3"].note
    assert "unless the claim is intentionally kept at a higher level" in \
        response["results"][0]["guideline"]["record"]["statement"]


def test_core_detail_is_the_published_projection(service: RetrievalService) -> None:
    response = valid(service.get_guidelines({"index_id": service.index_id, "ids": ["AR.6"], "detail": "core",
                                             "profile_id": "claim_review"}))
    entry = response["results"][0]["guideline"]
    assert entry["delivery"] == "core" and entry["record"] == service.catalog.core("AR.6")
    assert entry["record_sha256"] == service.catalog.record_sha256("AR.6")
    # The last distinction note of a long record arrives intact.
    assert entry["record"]["distinguish_from"][-1] == service.catalog.record("AR.6")["distinguish_from"][-1]


def test_response_budget_omits_whole_records(service: RetrievalService) -> None:
    from sccg_retrieval.service import record_bytes

    biggest = max(record_bytes(r) for r in service.catalog.records)
    tight = variant(service, max_response_bytes=biggest + 10)
    response = search(tight, "claim", "evidence", "argument", limit=5, profile_id="claim_review")
    assert response["budget"]["status"] == "records_omitted"
    assert response["budget"]["omitted_ids"] and "continuation" in response["budget"]
    assert response["budget"]["returned_record_bytes"] <= biggest + 10
    for entry in response["guidelines"]:
        assert entry["record"] == service.catalog.record(entry["id"]), "never a partial record"
    returned = {e["id"] for e in response["guidelines"]}
    assert returned.isdisjoint(response["budget"]["omitted_ids"])


def test_budget_smaller_than_a_record_is_refused(service: RetrievalService) -> None:
    from sccg_retrieval.errors import IntegrityError

    with pytest.raises(IntegrityError, match="largest record"):
        variant(service, max_response_bytes=100)


def test_review_budget_is_enforced_across_calls(service: RetrievalService) -> None:
    capped = variant(service, review_max_calls=2)
    request = {"index_id": service.index_id, "queries": ["claim"], "profile_id": "claim_review", "review_id": "r1"}
    first = valid(capped.search_guidelines(request))
    assert first["review_budget"]["calls_used"] == 1
    valid(capped.get_guidelines({"index_id": service.index_id, "ids": ["CL.1"], "review_id": "r1"}))
    third = valid(capped.search_guidelines(request))
    assert third["status"] == "error" and third["error"]["code"] == "review_budget_exhausted"
    assert third["retrieval_status"] == "budget_exhausted"
    other = valid(capped.search_guidelines({**request, "review_id": "r2"}))
    assert other["status"] == "ok", "budgets are per review"


@pytest.mark.parametrize("request_update, code", [
    ({"index_id": "sccg-0.10.0-0000000000000000"}, "index_mismatch"),
    ({"index_id": None}, "invalid_request"),
    ({"sccg_version": "0.9.0"}, "version_mismatch"),
    ({"queries": ["a", "b", "c", "d"]}, "invalid_request"),
    ({"queries": ["  "]}, "invalid_request"),
    ({"limit": 11}, "invalid_request"),
    ({"limit": True}, "invalid_request"),
    ({"pass_id": "reasoning"}, "invalid_request"),
    ({"profile_id": "claim_review", "pass_id": "style"}, "unknown_pass"),
    ({"profile_id": "nope"}, "unknown_profile"),
])
def test_search_errors_are_explicit(service: RetrievalService, request_update, code) -> None:
    request = {"index_id": service.index_id, "queries": ["claim"], **request_update}
    request = {key: value for key, value in request.items() if value is not None}
    response = valid(service.search_guidelines(request))
    assert response["status"] == "error" and response["error"]["code"] == code
    assert response["retrieval_status"] == "failed"


def test_failed_lookup_is_not_an_empty_result(service: RetrievalService) -> None:
    class Broken:
        score_kind = "cosine_max_section"

        def rank(self, *args):
            raise RuntimeError("storage unavailable")

    broken = RetrievalService(service.handle, None, service.config, ranker=Broken())
    response = valid(broken.search_guidelines({"index_id": service.index_id, "queries": ["claim"]}))
    assert response["status"] == "error" and response["error"]["code"] == "retrieval_failed"
    assert response["retrieval_status"] == "failed"


def test_profile_errors(service: RetrievalService) -> None:
    assert valid(service.get_review_profile({"element": "GSN Widget"}))["error"]["code"] == "unknown_element"
    conflict = valid(service.get_review_profile({"profile_id": "claim_review", "element": "GSN Solution"}))
    assert conflict["error"]["code"] == "ambiguous_profile_request"
    assert valid(service.get_review_profile({}))["error"]["code"] == "invalid_request"


def test_incompatible_query_embedder_is_refused(service: RetrievalService, hash_config) -> None:
    from sccg_retrieval.embedding import EmbeddingConfig, HashEmbedder

    other = HashEmbedder(EmbeddingConfig.from_dict({**hash_config.data, "model_name": "sccg-test/other-64"}))
    with pytest.raises(IncompatibleEmbedderError):
        RetrievalService(service.handle, other, service.config, ranker=service.ranker)
