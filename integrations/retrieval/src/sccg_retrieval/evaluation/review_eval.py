"""The controlled review experiment: preconditions, runs, scoring, and the run record.

A paid run needs credentials, an explicit spend cap, and, for the final split,
adjudicated cases. When a precondition is missing, blocked_run() records
exactly which, and nothing is measured.
"""
from __future__ import annotations

import json
import platform
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..index import dependency_versions, source_commit
from ..service import RetrievalService
from ..versions import EVAL_FORMAT_VERSION
from .cases import Suite
from .providers import Provider
from .review_runner import ARMS, Spend, run_review
from .scoring import MIN_ADJUDICATED_CASES, aggregate_arm, conclude, paired_bootstrap, score_review

CONFIG_DIR = Path(__file__).resolve().parents[3] / "configs"


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _run_id(split: str) -> str:
    return f"review-{split}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"


def _environment() -> dict[str, Any]:
    return {"python": platform.python_version(), "platform": platform.platform(),
            "packages": dependency_versions(), "source_commit": source_commit(Path(__file__).resolve().parent).get("commit")}


def preconditions(suite: Suite, provider_name: str, provider_error: str | None, max_spend_usd: float | None,
                  allow_unadjudicated: bool) -> list[str]:
    reasons = []
    if provider_name == "anthropic":
        if provider_error:
            reasons.append(f"no usable provider: {provider_error}")
        if not max_spend_usd or max_spend_usd <= 0:
            reasons.append("no spending budget has been authorised: pass --max-spend-usd with the approved amount")
    adjudicated = sum(1 for case in suite.cases if case["provenance"]["adjudication_status"] == "adjudicated")
    if suite.split == "test" and adjudicated < MIN_ADJUDICATED_CASES and not allow_unadjudicated:
        reasons.append(f"the final comparison needs at least {MIN_ADJUDICATED_CASES} adjudicated cases; the suite has "
                       f"{adjudicated} (every case is unadjudicated)")
    return reasons


def blocked_run(suite: Suite, arms: list[str], reasons: list[str], settings: dict[str, Any]) -> dict[str, Any]:
    return {
        "eval_format_version": EVAL_FORMAT_VERSION,
        "run_id": _run_id(suite.split),
        "kind": "review",
        "status": "blocked",
        "blocked_reasons": reasons,
        "started_at": _now(),
        "suite": suite.record(),
        "configuration": {"arms": arms, "model": {k: settings.get(k) for k in ("provider", "model", "effort")},
                          "budgets": {}},
        "environment": _environment(),
        "notes": ["Nothing was measured. The runner, accounting, and scoring are verified offline by the test suite."],
    }


def run_review_eval(suite: Suite, service: RetrievalService, provider: Provider, settings: dict[str, Any],
                    pricing: dict[str, Any], arms: list[str], repetitions: int,
                    max_spend_usd: float | None) -> dict[str, Any]:
    started_at = _now()
    spend = Spend(max_spend_usd)
    results, scores = [], []
    cap_hit = None
    for repetition in range(repetitions):
        for case in suite.cases:
            for arm in arms:
                result = run_review(case, arm, repetition, service, provider, settings, pricing, spend)
                results.append(result)
                score = score_review(case, result)
                scores.append(score)
                cap_hit = cap_hit or result["spend_cap_reached"]
    by_arm = {arm: aggregate_arm([s for s in scores if s["arm"] == arm]) for arm in arms}
    comparisons = {}
    for arm in arms:
        if arm != "A" and "A" in arms:
            comparisons[f"{arm}-A"] = {metric: paired_bootstrap(scores, arm, "A", metric)
                                       for metric in ("recall", "precision", "cost")}
    run = {
        "eval_format_version": EVAL_FORMAT_VERSION,
        "run_id": _run_id(suite.split),
        "kind": "review",
        "status": "incomplete" if cap_hit else "completed",
        "started_at": started_at,
        "finished_at": _now(),
        "suite": suite.record(),
        "configuration": {
            "arms": arms,
            "index_id": service.index_id,
            "build_fingerprint": service.manifest["build_fingerprint"],
            "embedding_identity": service.manifest["embedding"]["identity"],
            "search_config": service.config.data,
            "model": {**provider.describe(), "measures": provider.measures,
                      "max_model_requests_per_pass": settings["max_model_requests_per_pass"],
                      "pass_retries": settings["pass_retries"]},
            "pricing": pricing,
            "budgets": {"max_spend_usd": max_spend_usd, "spent_usd": round(spend.spent_usd, 6),
                        "review_max_calls": service.config.review_max_calls,
                        "review_max_bytes": service.config.review_max_bytes,
                        "max_response_bytes": service.config.max_response_bytes},
            "repetitions": repetitions,
        },
        "environment": _environment(),
        "results": [{**result, "score": score} for result, score in zip(results, scores)],
        "aggregate": {"by_arm": by_arm, "comparisons": comparisons},
        "notes": [],
    }
    run["aggregate"]["conclusion"] = conclude(run, suite.cases, scores, by_arm)
    if cap_hit:
        run["notes"].append(f"Stopped at the spend cap: {cap_hit}. Reviews not run are incomplete and counted.")
    if not provider.measures:
        run["notes"].append("OFFLINE PLUMBING CHECK: the provider is a scripted stand-in. Token counts are "
                            "character estimates; nothing here measures a model's quality, cost, or speed.")
    return run


def summary_markdown(run: dict[str, Any]) -> str:
    lines = [f"# Review evaluation `{run['run_id']}`", ""]
    if run["status"] == "blocked":
        lines += ["**Blocked; nothing was measured.**", ""] + [f"- {reason}" for reason in run["blocked_reasons"]]
        return "\n".join(lines) + "\n"
    model = run["configuration"]["model"]
    spent = (f"spent ${run['configuration']['budgets']['spent_usd']} of cap "
             f"{run['configuration']['budgets']['max_spend_usd']}" if model["measures"] else
             "no money spent; cost figures below price character estimates at list prices and mean nothing")
    lines += [f"- Suite `{run['suite']['id']}` ({run['suite']['split']}), {len(run['suite']['case_ids'])} cases, "
              f"{run['configuration']['repetitions']} repetitions; index `{run['configuration']['index_id']}`",
              f"- Provider `{model['provider']}`, model `{model.get('model')}`; {spent}",
              f"- Conclusion: **{run['aggregate']['conclusion']['conclusion']}** — "
              + "; ".join(run["aggregate"]["conclusion"].get("reasons", [])), ""]
    lines += [n for n in run["notes"]] + [""]
    keys = ["reviews", "defect_recall", "detection_any_guideline", "critical_misses", "finding_precision",
            "unlabelled_findings", "absence_violations", "outcome_correct_rate", "completed_rate", "total_cost_usd",
            "median_wall_ms", "model_requests", "tool_calls", "completion_calls", "pass_retries", "input_tokens",
            "output_tokens", "cache_read_input_tokens"]
    arms = list(run["aggregate"]["by_arm"])
    lines += ["| Metric | " + " | ".join(arms) + " |", "| --- | " + " | ".join("---" for _ in arms) + " |"]
    for key in keys:
        lines.append(f"| {key} | " + " | ".join(str(run["aggregate"]["by_arm"][a][key]) for a in arms) + " |")
    for name, comparison in run["aggregate"]["comparisons"].items():
        lines += ["", f"Paired {name}: " + "; ".join(f"{metric} {value['difference']} {value['interval']}"
                                                     for metric, value in comparison.items())]
    return "\n".join(lines) + "\n"


def load_settings(path: Path | None = None) -> dict[str, Any]:
    return json.loads((path or CONFIG_DIR / "review" / "experiment.json").read_text(encoding="utf-8"))


def load_pricing(path: Path | None = None) -> dict[str, Any]:
    return json.loads((path or CONFIG_DIR / "pricing" / "anthropic-2026-11.json").read_text(encoding="utf-8"))


__all__ = ["ARMS", "blocked_run", "load_pricing", "load_settings", "preconditions", "run_review_eval",
           "summary_markdown"]
