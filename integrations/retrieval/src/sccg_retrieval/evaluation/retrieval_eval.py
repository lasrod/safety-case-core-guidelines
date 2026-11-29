"""Retrieval-only evaluation, without a reviewing model (PROTOCOL.md section 3).

Every configuration is run through RetrievalService, the code path the MCP
tools use, so payload sizes and scope enforcement are measured as delivered.
Configurations: ranking (semantic, lexical) x chunking policy (one installed
index per policy) x result limit.
"""
from __future__ import annotations

import math
import platform
import statistics
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..embedding import EmbeddingConfig, create_embedder
from ..index import IndexHandle, dependency_versions, resolve_index, source_commit
from ..lexical import LexicalRanker
from ..search import SearchConfig
from ..service import DEFAULT_SEARCH_CONFIG, RetrievalService
from ..versions import EVAL_FORMAT_VERSION
from .cases import Suite, resolve_field

ARMS = ("semantic", "lexical")
LIMITS = (3, 5, 8)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def chance_recall(case: dict[str, Any], eligible: set[str], limit: int) -> float:
    """Expected recall of a uniformly random ranking of the eligible set, at the same limit.

    A requirement with m acceptable ids among n eligible is met by a random
    k-subset with probability 1 - C(n - m, k) / C(n, k).
    """
    n = len(eligible)
    k = min(limit, n)
    if n == 0:
        return 0.0
    total = 0.0
    for requirement in case["expected"]:
        m = len(set(requirement["any_of"]) & eligible)
        total += 1.0 - (math.comb(n - m, k) / math.comb(n, k) if n - m >= k else 0.0)
    return total / len(case["expected"])


def score_case(case: dict[str, Any], response: dict[str, Any], eligible: set[str]) -> dict[str, Any]:
    query = response["queries"][0]
    returned = [result["guideline_id"] for result in query["results"]]
    rank_of = {gid: position for position, gid in enumerate(returned, start=1)}
    met_ranks = []
    for requirement in case["expected"]:
        ranks = [rank_of[gid] for gid in requirement["any_of"] if gid in rank_of]
        met_ranks.append(min(ranks) if ranks else None)
    met = [rank for rank in met_ranks if rank is not None]
    delivered = {entry["id"]: entry["record"] for entry in response["guidelines"]}
    content = []
    for entry in case.get("required_content", []):
        record = delivered.get(entry["guideline_id"])
        intact = record is not None and any(entry["contains"] in text for text in resolve_field(record, entry["field"]))
        content.append({"guideline_id": entry["guideline_id"], "field": entry["field"], "intact": intact,
                        "delivered": record is not None})
    expected_ids = {gid for requirement in case["expected"] for gid in requirement["any_of"]}
    best_expected = min((rank_of[g] for g in expected_ids if g in rank_of), default=None)
    distractor_ranks = [rank_of[g] for g in case.get("distractor_ids", []) if g in rank_of]
    distractor_above = bool(distractor_ranks) and (best_expected is None or min(distractor_ranks) < best_expected)
    return {
        "returned_ids": returned,
        "requirements": len(case["expected"]),
        "requirements_met": len(met),
        "recall": len(met) / len(case["expected"]),
        "chance_recall": round(chance_recall(case, eligible, query["requested_limit"]), 4),
        "eligible_count": len(eligible),
        "hit": len(met) == len(case["expected"]),
        "reciprocal_rank": 1.0 / min(met) if met else 0.0,
        "required_content": content,
        "distractor_above_expected": distractor_above,
        "filter_violations": sorted(set(returned) - eligible),
        "duplicate_results": len(returned) - len(set(returned)),
        "fewer_than_requested": query["fewer_than_requested"],
        "payload_bytes": response["budget"]["returned_record_bytes"],
        "approx_tokens_estimate": round(response["budget"]["returned_record_bytes"] / 4),
        "records_omitted": len(response["budget"]["omitted_ids"]),
        "embed_ms": response["timing"]["embed_ms"],
        "lookup_ms": response["timing"]["lookup_ms"],
    }


def _mean(values: list[float]) -> float | None:
    return round(statistics.fmean(values), 4) if values else None


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 3) if values else None


def aggregate(results: list[dict[str, Any]]) -> dict[str, Any]:
    scored = [r for r in results if r["status"] == "scored"]
    content_entries = [entry for r in scored for entry in r["required_content"]]

    def by(key_of) -> dict[str, Any]:
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for result in scored:
            for key in key_of(result):
                groups[key].append(result)
        return {key: {"cases": len(items), "recall": _mean([r["recall"] for r in items]),
                      "chance_recall": _mean([r["chance_recall"] for r in items])}
                for key, items in sorted(groups.items())}

    return {
        "cases_scored": len(scored),
        "cases_skipped": len(results) - len(scored),
        "macro_recall": _mean([r["recall"] for r in scored]),
        "chance_macro_recall": _mean([r["chance_recall"] for r in scored]),
        "median_eligible_count": _median([r["eligible_count"] for r in scored]),
        "hit_rate": _mean([1.0 if r["hit"] else 0.0 for r in scored]),
        "mrr": _mean([r["reciprocal_rank"] for r in scored]),
        # Delivered: the guideline carrying the required text was returned at all (a ranking question).
        # Intact when delivered: the text arrived whole in the record (a truncation question; must be 1.0).
        "required_content_delivered": _mean([1.0 if entry["delivered"] else 0.0 for entry in content_entries]),
        "required_content_intact_when_delivered": _mean([1.0 if entry["intact"] else 0.0
                                                         for entry in content_entries if entry["delivered"]]),
        "required_content_entries": len(content_entries),
        "distractor_above_expected_rate": _mean([1.0 if r["distractor_above_expected"] else 0.0 for r in scored]),
        "filter_violations": sum(len(r["filter_violations"]) for r in scored),
        "duplicate_results": sum(r["duplicate_results"] for r in scored),
        "median_payload_bytes": _median([r["payload_bytes"] for r in scored]),
        "median_approx_tokens_estimate": _median([r["approx_tokens_estimate"] for r in scored]),
        "median_embed_ms": _median([r["embed_ms"] for r in scored]),
        "median_lookup_ms": _median([r["lookup_ms"] for r in scored]),
        "by_family": by(lambda r: [r["family"]] if r.get("family") else []),
        "by_failure_mode": by(lambda r: r["failure_mode_tags"]),
        "by_source": by(lambda r: [r["source"]]),
        "by_mode": by(lambda r: [r["mode"]]),
    }


def select_configuration(aggregates: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The protocol's frozen rule: highest macro recall among configurations passing the gates; a difference
    smaller than one case's worth is a tie, broken by smaller median payload, then by semantic over lexical."""
    passing = {name: agg for name, agg in aggregates.items()
               if agg["filter_violations"] == 0 and agg["duplicate_results"] == 0 and agg["cases_scored"]}
    if not passing:
        return {"selected": None, "reason": "no configuration passed the hard gates"}
    one_case = 1.0 / max(agg["cases_scored"] for agg in passing.values())
    best = max(agg["macro_recall"] for agg in passing.values())
    tied = {name: agg for name, agg in passing.items() if best - agg["macro_recall"] < one_case}
    ordered = sorted(tied.items(), key=lambda item: (item[1]["median_payload_bytes"],
                                                     0 if item[0].startswith("semantic") else 1))
    selected = ordered[0][0]
    return {
        "selected": selected,
        "best_macro_recall": best,
        "tie_margin": round(one_case, 4),
        "tied": sorted(tied),
        "reason": "highest dev macro recall; configurations within one case's worth tie, broken by smaller median "
                  "payload, then semantic over lexical",
    }


def run_retrieval_eval(
    suite: Suite,
    home: Path,
    index_refs: list[str],
    *,
    arms: tuple[str, ...] = ARMS,
    limits: tuple[int, ...] = LIMITS,
    search_config: SearchConfig | None = None,
) -> dict[str, Any]:
    started_at = _now()
    config = search_config or SearchConfig.load(DEFAULT_SEARCH_CONFIG)
    results: list[dict[str, Any]] = []
    indexes: list[dict[str, Any]] = []
    embedders: dict[str, Any] = {}
    startup: dict[str, Any] = {}
    for ref in index_refs:
        handle = IndexHandle.open(resolve_index(home, ref))
        manifest = handle.manifest
        identity = manifest["embedding"]["identity"]
        if identity not in embedders and "semantic" in arms:
            began = time.perf_counter()
            recorded = {k: v for k, v in manifest["embedding"].items() if k != "identity"}
            embedders[identity] = create_embedder(EmbeddingConfig.from_dict(recorded), home)
            startup[identity] = {"model_load_seconds": round(time.perf_counter() - began, 3),
                                 "model_name": manifest["embedding"]["model_name"]}
        indexes.append({"index_id": handle.index_id, "chunking": manifest["chunking"]["policy"],
                        "build_fingerprint": manifest["build_fingerprint"], "embedding_identity": identity,
                        "points": manifest["counts"]["points"]})
        services: dict[str, RetrievalService] = {}
        if "semantic" in arms:
            services["semantic"] = RetrievalService(handle, embedders[identity], config)
        if "lexical" in arms:
            base = RetrievalService(handle, None, config)
            services["lexical"] = RetrievalService(handle, None, config,
                                                   ranker=LexicalRanker(base.points, base.order, config))
        try:
            for arm, service in services.items():
                # One discarded warm-up query, so latency is warm.
                service.search_guidelines({"index_id": handle.index_id, "queries": ["warm-up query"], "limit": 1})
                for limit in limits:
                    name = f"{arm}/{manifest['chunking']['policy']}/k{limit}"
                    for case in suite.cases:
                        base_result = {"case_id": case["id"], "arm": name, "repetition": 0,
                                       "family": case.get("family"), "failure_mode_tags": case["failure_mode_tags"],
                                       "source": case["provenance"]["source"], "mode": case["mode"],
                                       "expected": [req["any_of"] for req in case["expected"]]}
                        if case["corpus"]["sccg_version"] != service.catalog.sccg_version:
                            results.append({**base_result, "status": "skipped",
                                            "reason": "case labelled against another content version"})
                            continue
                        request = {"index_id": handle.index_id, "queries": [case["query"]], "limit": limit}
                        if case["mode"] == "review":
                            request["profile_id"] = case["profile_id"]
                            if case.get("pass_id"):
                                request["pass_id"] = case["pass_id"]
                        response = service.search_guidelines(request)
                        if response["status"] != "ok":
                            results.append({**base_result, "status": "error", "error": response["error"]})
                            continue
                        eligible = set(response["scope"]["eligible_guideline_ids"])
                        results.append({**base_result, "status": "scored", **score_case(case, response, eligible)})
        finally:
            for service in services.values():
                service.close()
    names = sorted({result["arm"] for result in results})
    aggregates = {name: aggregate([r for r in results if r["arm"] == name]) for name in names}
    return {
        "eval_format_version": EVAL_FORMAT_VERSION,
        "run_id": f"retrieval-{suite.split}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}",
        "kind": "retrieval",
        "status": "completed" if all(r["status"] != "error" for r in results) else "incomplete",
        "started_at": started_at,
        "finished_at": _now(),
        "suite": suite.record(),
        "configuration": {
            "arms": names,
            "indexes": indexes,
            "index_id": indexes[0]["index_id"] if len(indexes) == 1 else None,
            "build_fingerprint": indexes[0]["build_fingerprint"] if len(indexes) == 1 else None,
            "embedding_identity": indexes[0]["embedding_identity"] if indexes else None,
            "search_config": config.data,
            "repetitions": 1,
            "startup": startup,
        },
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "packages": dependency_versions(),
                        "source_commit": source_commit(Path(__file__).resolve().parent).get("commit")},
        "results": results,
        "aggregate": {"by_configuration": aggregates,
                      "selection": select_configuration(aggregates) if suite.split == "dev" else
                      {"selected": None, "reason": "held-out run; selection is made on dev"}},
        "notes": [
            "Labels are unadjudicated; see each case's provenance.",
            "approx_tokens_estimate is returned bytes / 4, an estimate, not a tokenizer count.",
            "Latency is warm, after one discarded query; model load is reported once under configuration.startup.",
        ],
    }


def summary_markdown(run: dict[str, Any], misses_for: str | None = None) -> str:
    aggregates = run["aggregate"]["by_configuration"]
    selection = run["aggregate"]["selection"]
    lines = [
        f"# Retrieval evaluation `{run['run_id']}`",
        "",
        f"- Suite: `{run['suite']['id']}` ({run['suite']['split']}), {len(run['suite']['case_ids'])} cases, "
        f"cases sha256 `{run['suite']['cases_sha256'][:16]}…`, adjudicated: {run['suite']['adjudicated_case_count']}",
        f"- Indexes: " + ", ".join(f"`{i['index_id']}` ({i['chunking']}, {i['points']} points)"
                                   for i in run["configuration"]["indexes"]),
        f"- Embedding identity: `{run['configuration']['embedding_identity']}`",
        f"- Status: {run['status']}; started {run['started_at']}, finished {run['finished_at']}",
        "",
        "| Configuration | Recall | Chance recall | Hit rate | MRR | Required content delivered | Intact when delivered "
        "| Distractor above expected | Median payload bytes | Median embed ms | Median lookup ms | Filter violations |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, agg in aggregates.items():
        lines.append(
            f"| `{name}` | {agg['macro_recall']} | {agg['chance_macro_recall']} | {agg['hit_rate']} | {agg['mrr']} | {agg['required_content_delivered']} "
            f"({agg['required_content_entries']}) | {agg['required_content_intact_when_delivered']} | {agg['distractor_above_expected_rate']} | "
            f"{agg['median_payload_bytes']} | {agg['median_embed_ms']} | {agg['median_lookup_ms']} | "
            f"{agg['filter_violations']} |"
        )
    if run["suite"]["split"] == "test":
        lines += ["", "This is the held-out run. The configuration was selected on dev, and nothing here revisits it.", ""]
        target = misses_for
    else:
        lines += ["", f"Selection by the frozen rule: **`{selection['selected']}`** — {selection['reason']}. "
                      f"Tied within {selection.get('tie_margin')}: "
                      f"{', '.join(f'`{t}`' for t in selection.get('tied', []))}.", ""]
        target = misses_for or selection["selected"]
    if target:
        agg = aggregates[target]
        lines += [f"## `{target}` by source, mode, family, and failure mode", "",
                  "| Group | Cases | Recall | Chance recall |", "| --- | --- | --- | --- |"]
        for group in ("by_source", "by_mode", "by_family", "by_failure_mode"):
            for key, value in agg[group].items():
                lines.append(f"| {group[3:]}: {key} | {value['cases']} | {value['recall']} | {value['chance_recall']} |")
        misses = [r for r in run["results"] if r["arm"] == target and r["status"] == "scored" and not r["hit"]]
        lines += ["", f"## Misses of `{target}` ({len(misses)})", "",
                  "| Case | Source | Met | Expected (any of each) | Returned, in rank order |", "| --- | --- | --- | --- | --- |"]
        for miss in misses:
            expected = "; ".join("/".join(group) for group in miss["expected"])
            lines.append(f"| `{miss['case_id']}` | {miss['source']} | {miss['requirements_met']}/{miss['requirements']} "
                         f"| {expected} | {', '.join(miss['returned_ids'])} |")
    return "\n".join(lines) + "\n"


def reaggregate(run: dict[str, Any]) -> dict[str, Any]:
    """Recompute aggregates from a saved run's per-case results, without running retrieval again."""
    names = sorted({result["arm"] for result in run["results"]})
    aggregates = {name: aggregate([r for r in run["results"] if r["arm"] == name]) for name in names}
    if run["suite"]["split"] == "test":
        selection = {"selected": None, "reason": "held-out run; selection is made on dev"}
    else:
        selection = select_configuration(aggregates)
    return {**run, "aggregate": {"by_configuration": aggregates, "selection": selection}}
