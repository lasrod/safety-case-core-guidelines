"""The three read-only retrieval operations, over one pinned index.

This is the only implementation of the tool contract: the MCP server, the CLI,
and the evaluation runners all call it. Every call returns a response dict that
conforms to schemas/retrieval_response.schema.json; a request the service
cannot answer gets an error response with a published code, never an
exception.

A service is opened on one concrete index and keeps it for its lifetime.
Refreshing to another index is a restart, so a review that pinned an index_id
at its start sees that index on every call; a call naming another index is
refused with index_mismatch.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from .catalog import Catalog, Scope
from .embedding import Embedder, EmbeddingConfig, create_embedder, require_compatible
from .errors import IntegrityError, RetrievalError
from .hashing import canonical_json, sha256_json
from .index import COLLECTION, IndexHandle, open_client, resolve_index, validate_index
from .search import DenseRanker, Ranker, SearchConfig
from .versions import RETRIEVAL_CONTRACT_VERSION

DEFAULT_SEARCH_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "search" / "default.json"
SCORE_NOTICE = "Scores are ranking signals, not probabilities that a guideline applies or that a finding is correct."
DISCOVERY_NOTICE = (
    "Discovery mode: no review profile was applied. These results are not a profile review, say nothing about "
    "guidelines that were not returned, and do not authorise findings."
)
PASS_NOTICE = (
    "Only guidelines of pass {pass_id} of {profile_id} were searched. A neighbour named in a distinction note but "
    "outside this pass is interpretation-only: it may inform a judgment, but a finding under it belongs to the pass "
    "or profile that carries it."
)
OMITTED_NOTICE = (
    "Some records did not fit the response budget and were not sent; no record was cut. Fetch the ids in "
    "budget.omitted_ids with sccg_get_guidelines."
)
CONTINUATION = "Call sccg_get_guidelines with these ids and the same index_id."

SEARCH = "sccg_search_guidelines"
GET = "sccg_get_guidelines"
PROFILE = "sccg_get_review_profile"


def record_bytes(record: dict[str, Any]) -> int:
    return len(canonical_json(record).encode("utf-8"))


class RetrievalService:
    def __init__(self, handle: IndexHandle, embedder: Embedder | None, config: SearchConfig,
                 ranker: Ranker | None = None) -> None:
        self.handle = handle
        self.manifest = handle.manifest
        self.catalog: Catalog = handle.catalog()
        self.config = config
        self.points = handle.points()
        self.order = {gid: position for position, gid in enumerate(self.catalog.active_ids)}
        largest = max(record_bytes(record) for record in self.catalog.records)
        if largest > config.max_response_bytes:
            raise IntegrityError(
                f"max_response_bytes {config.max_response_bytes} is smaller than the largest record ({largest}); "
                "every record must fit a response whole"
            )
        if embedder is not None:
            require_compatible(embedder, self.manifest["embedding"])
        self.embedder = embedder
        self._client = None
        if ranker is None and config.data.get("ranking") == "lexical":
            from .lexical import LexicalRanker

            ranker = LexicalRanker(self.points, self.order, config)
        if ranker is None and embedder is not None:
            self._client = open_client(handle.directory)
            ranker = DenseRanker(self._client, COLLECTION, embedder, self.points, self.order, config)
        self.ranker = ranker
        self._reviews: dict[str, dict[str, int]] = {}

    @classmethod
    def open(
        cls,
        home: Path,
        ref: str = "current",
        *,
        config: SearchConfig | None = None,
        embedder: Embedder | None = None,
        embedder_factory: Callable[[EmbeddingConfig, Path], Embedder] = create_embedder,
        deep_validation: bool = False,
    ) -> RetrievalService:
        """Resolve one concrete index, verify it, and check the query embedder before serving."""
        directory = resolve_index(home, ref)
        report = validate_index(directory, check_qdrant=deep_validation)
        if not report["ok"]:
            raise IntegrityError("refusing to serve an index that fails validation: " + str(report["failures"]))
        handle = IndexHandle.open(directory)
        config = config or SearchConfig.load(DEFAULT_SEARCH_CONFIG)
        if config.data.get("ranking", "semantic") not in ("semantic", "lexical"):
            raise IntegrityError(f"unknown ranking {config.data.get('ranking')!r}")
        if embedder is None and config.data.get("ranking", "semantic") == "semantic":
            recorded = {key: value for key, value in handle.manifest["embedding"].items() if key != "identity"}
            embedder = embedder_factory(EmbeddingConfig.from_dict(recorded), home)
        return cls(handle, embedder, config)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    # Envelope

    @property
    def index_id(self) -> str:
        return self.handle.index_id

    def provenance(self) -> dict[str, Any]:
        return {
            "index_id": self.index_id,
            "sccg_version": self.catalog.sccg_version,
            "schema_version": self.catalog.schema_version,
            "catalog_id": self.catalog.catalog_id,
            "build_fingerprint": self.manifest["build_fingerprint"],
            "embedding_identity": self.manifest["embedding"]["identity"],
            "chunking_policy": f"{self.manifest['chunking']['policy']}@{self.manifest['chunking']['version']}",
            "retrieval_contract_version": RETRIEVAL_CONTRACT_VERSION,
        }

    def _envelope(self, tool: str) -> dict[str, Any]:
        return {"retrieval_contract_version": RETRIEVAL_CONTRACT_VERSION, "tool": tool, "status": "ok",
                "provenance": self.provenance()}

    def _error(self, tool: str, error: RetrievalError, retrieval_status: str | None = None,
               review_id: str | None = None) -> dict[str, Any]:
        response = {**self._envelope(tool), "status": "error", "error": error.as_dict()}
        if retrieval_status is not None:
            response["retrieval_status"] = retrieval_status
        if review_id is not None and review_id in self._reviews:
            response["review_budget"] = self._review_budget_view(review_id)
        return response

    # Request checks

    def _check_pins(self, request: dict[str, Any], require_index: bool) -> None:
        index_id = request.get("index_id")
        if index_id is None and require_index:
            raise RetrievalError("invalid_request", "index_id is required; resolve it with sccg_get_review_profile "
                                 "at the start of the review and pass it on every call")
        if index_id is not None and index_id != self.index_id:
            raise RetrievalError("index_mismatch", f"this service serves {self.index_id}, not {index_id}",
                                 {"served_index_id": self.index_id, "requested_index_id": index_id})
        version = request.get("sccg_version")
        if version is not None and version != self.catalog.sccg_version:
            raise RetrievalError("version_mismatch", f"this index holds content {self.catalog.sccg_version}, "
                                 f"not {version}", {"served_sccg_version": self.catalog.sccg_version})

    @staticmethod
    def _optional_str(request: dict[str, Any], key: str) -> str | None:
        value = request.get(key)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise RetrievalError("invalid_request", f"{key} must be a non-empty string")
        return value

    def _review_budget_view(self, review_id: str) -> dict[str, Any]:
        state = self._reviews[review_id]
        exhausted = state["calls"] >= self.config.review_max_calls or state["bytes"] >= self.config.review_max_bytes
        return {"review_id": review_id, "calls_used": state["calls"], "max_calls": self.config.review_max_calls,
                "bytes_used": state["bytes"], "max_bytes": self.config.review_max_bytes,
                "status": "exhausted" if exhausted else "within_budget"}

    def _open_review_call(self, review_id: str | None) -> int:
        """Count one call against the review budget; return the bytes it may still deliver."""
        if review_id is None:
            return self.config.max_response_bytes
        state = self._reviews.setdefault(review_id, {"calls": 0, "bytes": 0})
        if state["calls"] >= self.config.review_max_calls or state["bytes"] >= self.config.review_max_bytes:
            raise RetrievalError("review_budget_exhausted", f"review {review_id} has used its tool budget",
                                 {"calls_used": state["calls"], "bytes_used": state["bytes"]})
        state["calls"] += 1
        return min(self.config.max_response_bytes, self.config.review_max_bytes - state["bytes"])

    def _close_review_call(self, review_id: str | None, delivered: int, response: dict[str, Any]) -> None:
        if review_id is None:
            return
        self._reviews[review_id]["bytes"] += delivered
        response["review_budget"] = self._review_budget_view(review_id)

    # Delivery

    def _delivered(self, guideline_id: str, scope: Scope, detail: str) -> dict[str, Any]:
        record = self.catalog.record(guideline_id) if detail == "full" else self.catalog.core(guideline_id)
        entry = {
            "id": guideline_id,
            "delivery": detail,
            "record": record,
            "record_sha256": self.catalog.record_sha256(guideline_id),
            "citation_url": self.catalog.citation_url(guideline_id),
            "scope": self.catalog.guideline_scope(scope, guideline_id),
            "neighbours": self.catalog.neighbours(scope, guideline_id),
        }
        if detail == "core":
            entry["core_sha256"] = sha256_json(record)
        return entry

    # sccg_get_review_profile

    def get_review_profile(self, request: dict[str, Any]) -> dict[str, Any]:
        try:
            self._check_pins(request, require_index=False)
            profile, resolved = self.catalog.resolve_profile(
                self._optional_str(request, "profile_id"),
                self._optional_str(request, "element"),
                self._optional_str(request, "element_role"),
            )
        except RetrievalError as error:
            return self._error(PROFILE, error)
        selected = next(pid for pid in profile["required_data"]
                        if self.catalog.data_packages[pid]["role"] == "selected_element")
        return {
            **self._envelope(PROFILE),
            "profile": {
                "id": profile["id"],
                "display_name": profile["display_name"],
                "description": profile["description"],
                "applies_to": profile["applies_to"],
                "element_role": self.catalog.profile_element_role(profile),
                "selected_element_package": selected,
                "required_data": profile["required_data"],
                "optional_data": profile["optional_data"],
                "data_rationale": profile["data_rationale"],
                "when_absent": profile.get("when_absent", []),
            },
            "resolved_from": resolved,
            "expected_guideline_ids": list(profile["guideline_ids"]),
            "passes": [
                {"id": entry["id"], "display_name": entry["display_name"], "question": entry["question"],
                 "guideline_ids": entry["guideline_ids"],
                 "instruction": self.catalog.render_pass_instruction(entry["question"])}
                for entry in self.catalog.passes(profile["id"])
            ],
            "review_pass_instruction": self.catalog.review_pass_instruction,
            "review_pass_merge": self.catalog.review_pass_merge,
            "availability_states": self.catalog.availability_states,
            "when_unavailable": self.catalog.when_unavailable,
            "retired_guideline_ids": sorted(self.catalog.retired),
            "guideline_bodies_included": False,
        }

    # sccg_search_guidelines

    def _search_request(self, request: dict[str, Any]) -> tuple[list[str], int, Scope]:
        queries = request.get("queries")
        if not isinstance(queries, list) or not queries:
            raise RetrievalError("invalid_request", "queries must be a non-empty list of strings")
        if len(queries) > self.config.max_queries:
            raise RetrievalError("invalid_request", f"at most {self.config.max_queries} queries per call",
                                 {"max_queries": self.config.max_queries})
        cleaned = []
        for query in queries:
            if not isinstance(query, str) or not query.strip():
                raise RetrievalError("invalid_request", "every query must be a non-empty string")
            if len(query) > self.config.max_query_chars:
                raise RetrievalError("invalid_request", f"a query may hold at most {self.config.max_query_chars} "
                                     "characters")
            cleaned.append(query.strip())
        limit = request.get("limit", self.config.default_limit)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= self.config.max_limit:
            raise RetrievalError("invalid_request", f"limit must be an integer from 1 to {self.config.max_limit}")
        scope = self.catalog.scope(self._optional_str(request, "profile_id"), self._optional_str(request, "pass_id"))
        return cleaned, limit, scope

    def search_guidelines(self, request: dict[str, Any]) -> dict[str, Any]:
        review_id = request.get("review_id")
        try:
            self._check_pins(request, require_index=True)
            queries, limit, scope = self._search_request(request)
            if self.ranker is None:
                raise RetrievalError("retrieval_failed", "this service was opened without a query embedder")
        except RetrievalError as error:
            return self._error(SEARCH, error, "failed")
        try:
            cap = self._open_review_call(review_id)
        except RetrievalError as error:
            return self._error(SEARCH, error, "budget_exhausted", review_id)
        query_results, order = [], []
        embed_ms = lookup_ms = 0.0
        try:
            for position, query in enumerate(queries):
                ranked = self.ranker.rank(query, scope.eligible_ids, limit)
                embed_ms += ranked.embed_ms
                lookup_ms += ranked.lookup_ms
                results = []
                for rank, hit in enumerate(ranked.hits, start=1):
                    results.append({
                        "rank": rank,
                        "guideline_id": hit.guideline_id,
                        "score": round(hit.score, 6),
                        "score_kind": self.ranker.score_kind,
                        "matched_sections": [{"section_id": s, "chunk_index": c, "score": round(v, 6)}
                                             for s, c, v in hit.sections],
                    })
                    if hit.guideline_id not in order:
                        order.append(hit.guideline_id)
                query_results.append({
                    "query_index": position,
                    "query": query,
                    "status": "succeeded" if results else "empty_result",
                    "requested_limit": limit,
                    "returned_count": len(results),
                    "fewer_than_requested": len(results) < limit,
                    "eligible_guideline_count": ranked.eligible_guideline_count,
                    "results": results,
                })
        except (IntegrityError, RuntimeError, OSError, ValueError) as error:
            self._close_review_call(review_id, 0, {})
            return self._error(SEARCH, RetrievalError("retrieval_failed", f"search failed: {error}"), "failed",
                               review_id)
        delivered, omitted, used = [], [], 0
        for guideline_id in order:
            entry = self._delivered(guideline_id, scope, "full")
            size = record_bytes(entry["record"])
            if used + size > cap:
                omitted.append(guideline_id)
                continue
            delivered.append(entry)
            used += size
        notices = [SCORE_NOTICE]
        if scope.mode == "discovery":
            notices.append(DISCOVERY_NOTICE)
        elif scope.pass_id:
            notices.append(PASS_NOTICE.format(pass_id=scope.pass_id, profile_id=scope.profile_id))
        if omitted:
            notices.append(OMITTED_NOTICE)
        budget = {"status": "records_omitted" if omitted else "within_budget", "max_response_bytes": cap,
                  "returned_record_bytes": used, "omitted_ids": omitted}
        if omitted:
            budget["continuation"] = CONTINUATION
        response = {
            **self._envelope(SEARCH),
            "mode": scope.mode,
            "scope": scope.as_dict(),
            "retrieval_status": "succeeded" if order else "empty_result",
            "queries": query_results,
            "guidelines": delivered,
            "budget": budget,
            "notices": notices,
            "timing": {"embed_ms": round(embed_ms, 3), "lookup_ms": round(lookup_ms, 3)},
        }
        self._close_review_call(review_id, used, response)
        return response

    # sccg_get_guidelines

    def get_guidelines(self, request: dict[str, Any]) -> dict[str, Any]:
        review_id = request.get("review_id")
        try:
            self._check_pins(request, require_index=True)
            ids = request.get("ids")
            if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i.strip() for i in ids):
                raise RetrievalError("invalid_request", "ids must be a non-empty list of guideline ids")
            unique = list(dict.fromkeys(i.strip() for i in ids))
            if len(unique) > self.config.max_ids_per_get:
                raise RetrievalError("invalid_request", f"at most {self.config.max_ids_per_get} ids per call",
                                     {"max_ids_per_get": self.config.max_ids_per_get})
            detail = request.get("detail", "full")
            if detail not in ("full", "core"):
                raise RetrievalError("invalid_request", "detail must be full or core")
            scope = self.catalog.scope(self._optional_str(request, "profile_id"),
                                       self._optional_str(request, "pass_id"))
        except RetrievalError as error:
            return self._error(GET, error, "failed")
        try:
            cap = self._open_review_call(review_id)
        except RetrievalError as error:
            return self._error(GET, error, "budget_exhausted", review_id)
        started = time.perf_counter()
        results, omitted, used = [], [], 0
        for requested in unique:
            lookup = self.catalog.lookup(requested)
            if lookup.outcome == "found":
                entry = self._delivered(requested, scope, detail)
                size = record_bytes(entry["record"])
                if used + size > cap:
                    omitted.append(requested)
                    results.append({"requested_id": requested, "outcome": "omitted_by_budget",
                                    "message": "Not sent: the response budget is used. Request it again."})
                    continue
                used += size
                results.append({"requested_id": requested, "outcome": "found", "guideline": entry})
            elif lookup.outcome == "retired":
                retirement = lookup.retirement
                assert retirement is not None
                results.append({"requested_id": requested, "outcome": "retired", "retirement": {
                    "id": retirement.id,
                    "title": retirement.title,
                    "retired_in": retirement.retired_in,
                    "note": retirement.note,
                    "replaced_by": [
                        {"id": rid, "title": self.catalog.record(rid)["title"],
                         "short_rule": self.catalog.record(rid)["short_rule"],
                         "scope": self.catalog.guideline_scope(scope, rid)}
                        for rid in retirement.replaced_by
                    ],
                }})
            else:
                results.append({"requested_id": requested, "outcome": "unknown",
                                "message": f"{requested!r} is neither an active nor a retired guideline id in "
                                           f"content {self.catalog.sccg_version}."})
        budget = {"status": "records_omitted" if omitted else "within_budget", "max_response_bytes": cap,
                  "returned_record_bytes": used, "omitted_ids": omitted}
        if omitted:
            budget["continuation"] = CONTINUATION
        response = {
            **self._envelope(GET),
            "detail": detail,
            "scope": scope.as_dict(),
            "retrieval_status": "succeeded",
            "results": results,
            "budget": budget,
            "timing": {"embed_ms": 0.0, "lookup_ms": round((time.perf_counter() - started) * 1000, 3)},
        }
        self._close_review_call(review_id, used, response)
        return response

    def call(self, tool: str, request: dict[str, Any]) -> dict[str, Any]:
        handlers = {PROFILE: self.get_review_profile, SEARCH: self.search_guidelines, GET: self.get_guidelines}
        if tool not in handlers:
            raise KeyError(f"unknown tool {tool!r}")
        return handlers[tool](request)
