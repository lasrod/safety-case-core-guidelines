"""Scoring review runs against labels (PROTOCOL.md sections 4, 6, and 7).

Labels are read here and nowhere else. A finding's location matches a labelled
defect when both name the same package (the part before the first dot).
"""
from __future__ import annotations

import random
import statistics
from collections import defaultdict
from typing import Any

MARGIN = -0.02
MIN_ADJUDICATED_CASES = 30
MIN_LABELLED_DEFECTS = 60
BOOTSTRAP_ITERATIONS = 10_000


def _package(location: str) -> str:
    return (location or "").split(".", 1)[0].strip()


def score_review(case: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    labels = case["labels"]
    coverage = result["coverage"]
    findings = coverage["findings"]
    unavailable = {entry["package_id"] for entry in coverage["context_limitations"]
                   if entry["availability"] in ("not_implemented", "withheld")}
    clean_ids = {gid for aspect in labels["clean_aspects"] for gid in aspect["guideline_ids"]}
    defects = []
    matched: set[int] = set()
    for defect in labels["defects"]:
        package = _package(defect["location"])
        at_location = [i for i, f in enumerate(findings) if _package(f["location"]) == package]
        attributed = [i for i in at_location if findings[i]["guideline_id"] in defect["acceptable_guideline_ids"]]
        matched.update(attributed)
        defects.append({"id": defect["id"], "critical": bool(defect.get("critical")),
                        "detected": bool(attributed), "detected_any_guideline": bool(at_location),
                        "acceptable_guideline_ids": defect["acceptable_guideline_ids"]})
    true_positive = len(matched)
    false_positive, unlabelled, absence_violations = 0, 0, 0
    for index, finding in enumerate(findings):
        if _package(finding["location"]) in unavailable:
            absence_violations += 1
        if index in matched:
            continue
        if finding["guideline_id"] in clean_ids or not labels["defects"]:
            false_positive += 1
        else:
            unlabelled += 1
    expected_no_review = labels["expected_outcome"] == "no_review"
    return {
        "case_id": case["id"],
        "family": case.get("family"),
        "arm": result["arm"],
        "repetition": result["repetition"],
        "diagnostic": result.get("diagnostic", False),
        "execution": result["execution"],
        "outcome_correct": (result["execution"] == "not_performed") == expected_no_review,
        "defects": defects,
        "true_positive": true_positive,
        "false_positive": false_positive,
        "unlabelled": unlabelled,
        "absence_violations": absence_violations,
        "invariant_violations": len(coverage["invariant_violations"]),
        "discarded_findings": len(coverage["discarded_findings"]),
        "completed": result["execution"] == "completed",
        "unassessed": len(coverage["unassessed_guideline_ids"]),
        "cost_usd": result["totals"]["cost_usd"],
        "wall_ms": result["totals"]["wall_ms"],
        "model_requests": result["totals"]["model_requests"],
        "input_tokens": result["totals"]["input_tokens"],
        "output_tokens": result["totals"]["output_tokens"],
        "cache_read_input_tokens": result["totals"]["cache_read_input_tokens"],
        "tool_calls": result["totals"]["tool_calls"],
        "completion_calls": result["totals"]["completion_calls"],
        "pass_retries": result["totals"]["pass_retries"],
        "failed_requests": result["totals"]["failed_requests"],
    }


def _ratio(numerator: float, denominator: float) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def aggregate_arm(scores: list[dict[str, Any]]) -> dict[str, Any]:
    """Everything counted, including failed and incomplete reviews; diagnostic reruns excluded."""
    ordinary = [s for s in scores if not s["diagnostic"]]
    defects = [d for s in ordinary for d in s["defects"]]
    tp = sum(s["true_positive"] for s in ordinary)
    fp = sum(s["false_positive"] for s in ordinary)
    costs = [s["cost_usd"] for s in ordinary if s["cost_usd"] is not None]
    walls = sorted(s["wall_ms"] for s in ordinary)
    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for s in ordinary:
        by_family[s.get("family") or "unspecified"].append(s)
    return {
        "reviews": len(ordinary),
        "defect_recall": _ratio(sum(d["detected"] for d in defects), len(defects)),
        "detection_any_guideline": _ratio(sum(d["detected_any_guideline"] for d in defects), len(defects)),
        "critical_misses": sum(1 for d in defects if d["critical"] and not d["detected"]),
        "finding_precision": _ratio(tp, tp + fp),
        "unlabelled_findings": sum(s["unlabelled"] for s in ordinary),
        "absence_violations": sum(s["absence_violations"] for s in ordinary),
        "outcome_correct_rate": _ratio(sum(s["outcome_correct"] for s in ordinary), len(ordinary)),
        "completed_rate": _ratio(sum(s["completed"] for s in ordinary), len(ordinary)),
        "invariant_violations": sum(s["invariant_violations"] for s in ordinary),
        "total_cost_usd": round(sum(costs), 4) if len(costs) == len(ordinary) else None,
        "median_wall_ms": statistics.median(walls) if walls else None,
        "p95_wall_ms": walls[int(0.95 * (len(walls) - 1))] if len(walls) >= 20 else None,
        "wall_ms_distribution": walls,
        "model_requests": sum(s["model_requests"] for s in ordinary),
        "tool_calls": sum(s["tool_calls"] for s in ordinary),
        "completion_calls": sum(s["completion_calls"] for s in ordinary),
        "pass_retries": sum(s["pass_retries"] for s in ordinary),
        "failed_requests": sum(s["failed_requests"] for s in ordinary),
        "input_tokens": sum(s["input_tokens"] for s in ordinary),
        "output_tokens": sum(s["output_tokens"] for s in ordinary),
        "cache_read_input_tokens": sum(s["cache_read_input_tokens"] for s in ordinary),
        "by_family_recall": {family: _ratio(sum(d["detected"] for s in items for d in s["defects"]),
                                            sum(len(s["defects"]) for s in items))
                             for family, items in sorted(by_family.items())},
    }


def _case_metric(scores: list[dict[str, Any]], metric: str) -> dict[str, tuple[float, float]]:
    """Per case: (numerator, denominator) summed over repetitions."""
    totals: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for s in scores:
        if s["diagnostic"]:
            continue
        if metric == "recall":
            totals[s["case_id"]][0] += sum(d["detected"] for d in s["defects"])
            totals[s["case_id"]][1] += len(s["defects"])
        elif metric == "precision":
            totals[s["case_id"]][0] += s["true_positive"]
            totals[s["case_id"]][1] += s["true_positive"] + s["false_positive"]
        elif metric == "cost":
            totals[s["case_id"]][0] += s["cost_usd"] or 0.0
            totals[s["case_id"]][1] += 1
    return {case: (values[0], values[1]) for case, values in totals.items()}


def paired_bootstrap(scores: list[dict[str, Any]], arm: str, baseline: str, metric: str,
                     seed: int = 20261129) -> dict[str, Any]:
    """95% percentile interval of (arm - baseline), resampling cases with their repetitions."""
    a = _case_metric([s for s in scores if s["arm"] == arm], metric)
    b = _case_metric([s for s in scores if s["arm"] == baseline], metric)
    cases = sorted(set(a) & set(b))
    if not cases:
        return {"cases": 0, "difference": None, "interval": None}

    def difference(sample: list[str]) -> float | None:
        an, ad = sum(a[c][0] for c in sample), sum(a[c][1] for c in sample)
        bn, bd = sum(b[c][0] for c in sample), sum(b[c][1] for c in sample)
        if not ad or not bd:
            return None
        return an / ad - bn / bd

    rng = random.Random(seed)
    draws = sorted(d for d in (difference([rng.choice(cases) for _ in cases]) for _ in range(BOOTSTRAP_ITERATIONS))
                   if d is not None)
    point = difference(cases)
    if not draws or point is None:
        return {"cases": len(cases), "difference": point, "interval": None}
    return {"cases": len(cases), "difference": round(point, 4), "seed": seed, "iterations": BOOTSTRAP_ITERATIONS,
            "interval": [round(draws[int(0.025 * (len(draws) - 1))], 4), round(draws[int(0.975 * (len(draws) - 1))], 4)]}


def conclude(run: dict[str, Any], cases: list[dict[str, Any]], scores: list[dict[str, Any]],
             aggregates: dict[str, dict[str, Any]], candidate: str = "C", baseline: str = "A") -> dict[str, Any]:
    """proceed, revise, or inconclusive, by the frozen rules; never proceed without the evidence."""
    reasons: list[str] = []
    if not run["configuration"]["model"].get("measures", False):
        return {"conclusion": "not_a_measurement", "reasons": ["the provider is an offline stand-in, not a model"]}
    if run["suite"]["split"] != "test":
        reasons.append("a dev or pilot run cannot support a promotion decision")
    adjudicated = [c for c in cases if c["provenance"]["adjudication_status"] == "adjudicated"
                   and c["provenance"]["source"] == "newly_constructed"]
    defects = sum(len(c["labels"]["defects"]) for c in adjudicated)
    if len(adjudicated) < MIN_ADJUDICATED_CASES or defects < MIN_LABELLED_DEFECTS:
        reasons.append(f"{len(adjudicated)} adjudicated newly constructed cases with {defects} defects; the protocol needs "
                       f"{MIN_ADJUDICATED_CASES} and {MIN_LABELLED_DEFECTS}")
    if candidate not in aggregates or baseline not in aggregates:
        return {"conclusion": "inconclusive", "reasons": reasons + [f"arms {candidate} and {baseline} were not both run"]}
    recall = paired_bootstrap(scores, candidate, baseline, "recall")
    precision = paired_bootstrap(scores, candidate, baseline, "precision")
    quality = {"recall": recall, "precision": precision}
    cand, base = aggregates[candidate], aggregates[baseline]
    if cand["critical_misses"] > base["critical_misses"]:
        return {"conclusion": "revise", "reasons": reasons + ["new misses of critical defects"], "quality": quality}
    inferior = any(q["interval"] and q["interval"][1] < MARGIN for q in quality.values())
    if inferior:
        return {"conclusion": "revise", "reasons": reasons + ["quality is inferior beyond the margin"],
                "quality": quality}
    non_inferior = all(q["interval"] and q["interval"][0] >= MARGIN for q in quality.values())
    cost_ok = (cand["total_cost_usd"] is not None and base["total_cost_usd"]
               and cand["total_cost_usd"] <= 0.75 * base["total_cost_usd"])
    time_ok = (cand["median_wall_ms"] is not None and base["median_wall_ms"] is not None
               and cand["median_wall_ms"] <= base["median_wall_ms"])
    if reasons or not non_inferior:
        if not non_inferior:
            reasons.append("the intervals cannot separate acceptable performance from degradation")
        return {"conclusion": "inconclusive", "reasons": reasons, "quality": quality,
                "cost_target_met": bool(cost_ok), "time_target_met": bool(time_ok)}
    if not (cost_ok and time_ok):
        return {"conclusion": "revise", "reasons": ["quality held but the cost or time target was not met"],
                "quality": quality, "cost_target_met": bool(cost_ok), "time_target_met": bool(time_ok)}
    return {"conclusion": "proceed", "reasons": [], "quality": quality, "cost_target_met": True,
            "time_target_met": True}
