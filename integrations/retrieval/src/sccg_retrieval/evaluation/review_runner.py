"""Reference review runner for arms A, B, and C (PROTOCOL.md section 4).

- A, published workflow: one request per pass with review_pass_instruction
  verbatim and every record of the pass in full.
- B, minimal start: the same pass instruction and case, no guideline text, and
  the three retrieval tools.
- C, retrieval with completion: B, then the assessment cores of every guideline
  of the pass still unjudged, fetched through sccg_get_guidelines.

Every arm keeps the published pass split, the same system prompt, the same
submit_review output contract, and the same model settings. Retrieval tools
run through RetrievalService, the implementation the MCP server uses. Only a
case's allowlisted input reaches the model (cases.review_input); labels stay
with the scorer. Every model request, tool call, retry, completion fetch, and
failure is recorded and counted.
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from ..coverage import ReviewLedger
from ..service import RetrievalService
from .cases import review_input
from .providers import Provider, request_cost, worst_case_cost

ARMS = ("A", "B", "C")
JUDGMENT_ENUM = ["finding", "no_finding_on_supplied_data", "limited_assessment_on_supplied_data", "not_assessed"]

SYSTEM_PROMPT = """\
You review one element of a safety case against the Safety Case Core Guidelines (SCCG).

Judge only from the case data supplied, and apply the availability rule you are given for packages that are not available. Report each candidate finding under the one guideline id it breaks, name where it is (a package id and field, such as SELECTED_CLAIM.text), and explain what you see. Quote a guideline's statement or short_rule rather than paraphrasing it.

For each guideline you consider, give one judgment: finding; no_finding_on_supplied_data; limited_assessment_on_supplied_data, saying what limited it; or not_assessed. When you are done, call submit_review exactly once with all your judgments and findings."""

SUBMIT_TOOL = {
    "name": "submit_review",
    "description": "Submit this request's judgments and findings. Call it exactly once, at the end.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["judgments", "findings"],
        "properties": {
            "judgments": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["guideline_id", "judgment", "limitation"],
                    "properties": {
                        "guideline_id": {"type": "string"},
                        "judgment": {"type": "string", "enum": JUDGMENT_ENUM},
                        "limitation": {"type": "string", "description": "What limited the judgment; empty if nothing."},
                    },
                },
            },
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["guideline_id", "location", "explanation", "repair"],
                    "properties": {
                        "guideline_id": {"type": "string"},
                        "location": {"type": "string"},
                        "explanation": {"type": "string"},
                        "repair": {"type": "string", "description": "The repair you would offer; empty if none."},
                    },
                },
            },
        },
    },
}

RETRIEVAL_TOOLS = [
    {
        "name": "sccg_get_review_profile",
        "description": "Resolve the review profile: expected guideline ids, passes with their instructions, data "
                       "packages, availability rules, and the index_id. No guideline bodies.",
        "input_schema": {"type": "object", "additionalProperties": False, "properties": {
            "profile_id": {"type": "string"}, "element": {"type": "string"}, "element_role": {"type": "string"},
            "index_id": {"type": "string"}}},
    },
    {
        "name": "sccg_search_guidelines",
        "description": "Search SCCG guidelines with up to three short queries describing what you see. With "
                       "profile_id and pass_id only that pass is searched. Returns each guideline once, as its whole "
                       "canonical record, with its scope. Scores only rank results.",
        "input_schema": {"type": "object", "additionalProperties": False, "required": ["index_id", "queries"],
                         "properties": {
                             "index_id": {"type": "string"},
                             "queries": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
                             "profile_id": {"type": "string"}, "pass_id": {"type": "string"},
                             "limit": {"type": "integer", "minimum": 1, "maximum": 10}}},
    },
    {
        "name": "sccg_get_guidelines",
        "description": "Fetch guidelines by exact id. Each comes back found, retired (with replacements), or "
                       "unknown. detail=core returns only the published assessment-core fields.",
        "input_schema": {"type": "object", "additionalProperties": False, "required": ["index_id", "ids"],
                         "properties": {
                             "index_id": {"type": "string"},
                             "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
                             "detail": {"type": "string", "enum": ["full", "core"]},
                             "profile_id": {"type": "string"}, "pass_id": {"type": "string"}}},
    },
]

NUDGE = "Call submit_review now with your judgments and findings for this request."
COMPLETION = (
    "These guidelines of this pass have not been judged yet. Below are their assessment cores: the exact published "
    "statement, rule, review questions, and distinction notes. Fetch a full record with sccg_get_guidelines if you "
    "need its rationale or examples. Give a judgment for each, then call submit_review once."
)


class SpendCapReached(Exception):
    pass


@dataclass
class Spend:
    cap_usd: float | None
    spent_usd: float = 0.0

    def check(self, estimate: float) -> None:
        if self.cap_usd is not None and self.spent_usd + estimate > self.cap_usd:
            raise SpendCapReached(f"the next request could take spend past the cap of ${self.cap_usd:.2f}")

    def add(self, cost: float | None) -> None:
        self.spent_usd += cost or 0.0


@dataclass
class Trace:
    requests: list[dict[str, Any]] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    retries: int = 0


def _tag(name: str, data: Any) -> str:
    return f"<{name}>\n{json.dumps(data, ensure_ascii=False, indent=1)}\n</{name}>"


def _case_block(case_input: dict[str, Any]) -> str:
    return _tag("case", case_input)


def _pass_units(service: RetrievalService, case_input: dict[str, Any]) -> list[dict[str, Any]]:
    """The published passes of the profile, narrowed to a targeted scope; one unit when there are no passes."""
    catalog = service.catalog
    profile = catalog.profiles[case_input["profile_id"]]
    scope = case_input["scope"]
    wanted = set(scope.get("guideline_ids") or profile["guideline_ids"])
    passes = catalog.passes(profile["id"]) or [
        {"id": None, "question": None, "guideline_ids": profile["guideline_ids"]}]
    units = []
    for entry in passes:
        ids = [gid for gid in entry["guideline_ids"] if gid in wanted]
        if ids:
            units.append({"id": entry["id"], "question": entry["question"], "guideline_ids": ids})
    return units


def _opening(arm: str, service: RetrievalService, case_input: dict[str, Any], unit: dict[str, Any]) -> str:
    catalog = service.catalog
    parts = []
    if unit["question"]:
        parts.append(catalog.render_pass_instruction(unit["question"]))
    if case_input["scope"]["type"] == "targeted":
        parts.append("This is a targeted review of these guidelines only: " + ", ".join(unit["guideline_ids"]) + ".")
    if arm == "A":
        parts.append(f"Guidelines for this request, as canonical SCCG records (content {catalog.sccg_version}):")
        parts.append(_tag("guidelines", [catalog.record(gid) for gid in unit["guideline_ids"]]))
        parts.append("Give a judgment for every guideline listed above.")
    else:
        where = f"profile_id={case_input['profile_id']}"
        if unit["id"]:
            where += f", pass_id={unit['id']}"
        parts.append(
            "You have no guideline text yet. Find the guidelines relevant to this element with "
            f"sccg_search_guidelines ({where}, index_id={service.index_id}) and fetch exact ids with "
            "sccg_get_guidelines. This review covers every guideline of this "
            + ("pass" if unit["id"] else "profile")
            + ". Only a guideline whose scope says eligible_for_findings may carry a finding here."
        )
        parts.append("Give a judgment for each guideline you assessed.")
    parts.append(f"When a data package is not available: {catalog.when_unavailable}")
    parts.append(_case_block(case_input))
    if case_input.get("review_intent"):
        parts.append(f"Review intent: {case_input['review_intent']}")
    return "\n\n".join(parts)


def _execute_tool(service: RetrievalService, name: str, arguments: dict[str, Any], review_id: str) -> dict[str, Any]:
    request = dict(arguments) if isinstance(arguments, dict) else {}
    if name != "sccg_get_review_profile":
        request["review_id"] = review_id
    return service.call(name, request)


def _run_pass(arm: str, service: RetrievalService, provider: Provider, settings: dict[str, Any],
              pricing: dict[str, Any], spend: Spend, ledger: ReviewLedger, trace: Trace,
              case_input: dict[str, Any], unit: dict[str, Any], review_id: str, selected_location: str) -> str:
    """One attempt at one pass. Returns 'completed' or a failure reason."""
    tools = [SUBMIT_TOOL] if arm == "A" else RETRIEVAL_TOOLS + [SUBMIT_TOOL]
    messages: list[dict[str, Any]] = [{"role": "user", "content": _opening(arm, service, case_input, unit)}]
    if arm == "A":
        ledger.record_prompt_delivery(unit["guideline_ids"])
    context = {"arm": arm, "pass_id": unit["id"], "profile_id": case_input["profile_id"],
               "index_id": service.index_id, "selected_location": selected_location}
    phase, nudged = "initial", False
    for _ in range(settings["max_model_requests_per_pass"]):
        size = len(SYSTEM_PROMPT) + len(json.dumps(messages, default=str))
        spend.check(worst_case_cost(size, settings["max_tokens"], settings.get("model"), pricing))
        try:
            response = provider.create(system=SYSTEM_PROMPT, messages=messages, tools=tools, context=context)
        except Exception as error:  # an API failure after the SDK's own retries
            trace.requests.append({"pass_id": unit["id"], "phase": phase, "error": f"{type(error).__name__}: {error}"})
            return f"model request failed: {type(error).__name__}"
        cost = request_cost(response.usage, response.model or settings.get("model"), pricing)
        spend.add(cost)
        trace.requests.append({"pass_id": unit["id"], "phase": phase, "stop_reason": response.stop_reason,
                               "usage": response.usage, "usage_is_estimate": response.usage_is_estimate,
                               "cost_usd": cost, "latency_ms": response.latency_ms,
                               "request_id": response.request_id, "model": response.model})
        if response.stop_reason == "refusal":
            return "the model declined the request"
        if response.stop_reason == "max_tokens":
            return "the response hit max_tokens"
        messages.append({"role": "assistant", "content": response.content})
        uses = [block for block in response.blocks if block.get("type") == "tool_use"]
        results: list[dict[str, Any]] = []
        submitted = False
        for use in uses:
            if use["name"] == "submit_review":
                payload = use.get("input") or {}
                ledger.record_judgments(unit["id"], payload.get("judgments", []), payload.get("findings", []))
                submitted = True
                results.append({"type": "tool_result", "tool_use_id": use["id"], "content": "Recorded."})
                continue
            started = time.perf_counter()
            tool_response = _execute_tool(service, use["name"], use.get("input") or {}, review_id)
            elapsed = (time.perf_counter() - started) * 1000
            ledger.record_tool_response(tool_response, completion=False)
            trace.tool_calls.append({"pass_id": unit["id"], "phase": phase, "tool": use["name"],
                                     "status": tool_response["status"],
                                     "retrieval_status": tool_response.get("retrieval_status"),
                                     "error": tool_response.get("error", {}).get("code"),
                                     "elapsed_ms": round(elapsed, 3), "timing": tool_response.get("timing"),
                                     "returned_record_bytes": tool_response.get("budget", {}).get("returned_record_bytes", 0)})
            results.append({"type": "tool_result", "tool_use_id": use["id"],
                            "content": json.dumps(tool_response, ensure_ascii=False),
                            **({"is_error": True} if tool_response["status"] != "ok" else {})})
        if submitted and arm == "C" and phase == "initial":
            judged = {gid for gid, entry in ledger.judgments.items() if entry["judgment"] != "not_assessed"}
            unresolved = [gid for gid in unit["guideline_ids"] if gid not in judged]
            if unresolved:
                cores = []
                for start in range(0, len(unresolved), service.config.max_ids_per_get):
                    request = {"index_id": service.index_id, "ids": unresolved[start:start + service.config.max_ids_per_get],
                               "detail": "core", "profile_id": case_input["profile_id"]}
                    if unit["id"]:
                        request["pass_id"] = unit["id"]
                    started = time.perf_counter()
                    fetched = _execute_tool(service, "sccg_get_guidelines", request, review_id)
                    ledger.record_tool_response(fetched, completion=True)
                    trace.tool_calls.append({"pass_id": unit["id"], "phase": "completion",
                                             "tool": "sccg_get_guidelines", "status": fetched["status"],
                                             "retrieval_status": fetched.get("retrieval_status"),
                                             "error": fetched.get("error", {}).get("code"),
                                             "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
                                             "timing": fetched.get("timing"),
                                             "returned_record_bytes": fetched.get("budget", {}).get("returned_record_bytes", 0)})
                    if fetched["status"] != "ok":
                        return "completion fetch failed: " + fetched["error"]["code"]
                    cores += [r["guideline"]["record"] for r in fetched["results"] if r["outcome"] == "found"]
                    if fetched["budget"]["omitted_ids"]:
                        return "completion fetch exhausted the review budget"
                messages.append({"role": "user", "content": results + [
                    {"type": "text", "text": COMPLETION + "\n\n" + _tag("guidelines", cores)}]})
                phase, nudged = "completion", False
                continue
        if submitted:
            return "completed"
        if uses:
            messages.append({"role": "user", "content": results})
            continue
        if not nudged:
            messages.append({"role": "user", "content": NUDGE})
            nudged = True
            continue
        return "no submit_review after a reminder"
    return "the pass used its request limit"


def run_review(case: dict[str, Any], arm: str, repetition: int, service: RetrievalService, provider: Provider,
               settings: dict[str, Any], pricing: dict[str, Any], spend: Spend) -> dict[str, Any]:
    if arm not in ARMS:
        raise ValueError(f"unknown arm {arm!r}")
    started = time.perf_counter()
    case_input = review_input(case)
    catalog = service.catalog
    profile = catalog.profiles[case_input["profile_id"]]
    scope = case_input["scope"]
    review_id = f"{case['id']}/{arm}/{repetition}/{uuid.uuid4().hex[:8]}"
    ledger = ReviewLedger(review_id, catalog, service.provenance(), profile["id"], scope["type"],
                          scope.get("guideline_ids"))
    selected = next(pid for pid in profile["required_data"] if catalog.data_packages[pid]["role"] == "selected_element")
    availability = {pid: supply["availability"] for pid, supply in case_input["packages"].items()}
    ledger.set_context(availability, profile["required_data"], selected)
    trace = Trace()
    stop_reason = None
    if availability.get(selected) == "available":
        for unit in _pass_units(service, case_input):
            outcome, attempts = "", 0
            for attempt in range(1 + settings["pass_retries"]):
                attempts = attempt + 1
                if attempt:
                    trace.retries += 1
                try:
                    outcome = _run_pass(arm, service, provider, settings, pricing, spend, ledger, trace,
                                        case_input, unit, review_id, f"{selected}.text")
                except SpendCapReached as error:
                    outcome, stop_reason = "spend cap reached", str(error)
                    break
                if outcome == "completed":
                    break
            status = "completed" if outcome == "completed" and attempts == 1 else (
                "recovered" if outcome == "completed" else "failed")
            ledger.record_pass(unit["id"] or "single", status, attempts, "retry" if status == "recovered" else None)
            if any(c.get("error") == "review_budget_exhausted" for c in trace.tool_calls):
                ledger.mark_budget_exhausted()
            if stop_reason:
                break
    coverage = ledger.result()
    tokens = {key: sum(r.get("usage", {}).get(key, 0) for r in trace.requests)
              for key in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")}
    costs = [r.get("cost_usd") for r in trace.requests if "usage" in r]
    return {
        "case_id": case["id"],
        "arm": arm,
        "repetition": repetition,
        "diagnostic": False,
        "review_id": review_id,
        "execution": coverage["execution"],
        "coverage": coverage,
        "trace": {"requests": trace.requests, "tool_calls": trace.tool_calls},
        "totals": {
            "model_requests": sum(1 for r in trace.requests if "usage" in r),
            "failed_requests": sum(1 for r in trace.requests if "error" in r),
            **tokens,
            "cost_usd": round(sum(c for c in costs if c is not None), 6) if all(c is not None for c in costs) else None,
            "usage_is_estimate": any(r.get("usage_is_estimate") for r in trace.requests),
            "model_latency_ms": round(sum(r.get("latency_ms", 0) for r in trace.requests), 1),
            "tool_calls": len(trace.tool_calls),
            "completion_calls": sum(1 for c in trace.tool_calls if c["phase"] == "completion"),
            "retrieval_ms": round(sum((c.get("timing") or {}).get("embed_ms", 0) +
                                      (c.get("timing") or {}).get("lookup_ms", 0) for c in trace.tool_calls), 3),
            "returned_record_bytes": sum(c["returned_record_bytes"] for c in trace.tool_calls),
            "pass_retries": trace.retries,
            "wall_ms": round((time.perf_counter() - started) * 1000, 1),
        },
        "spend_cap_reached": stop_reason,
    }


def run_review_with_fallback(case: dict[str, Any], repetition: int, service: RetrievalService, provider: Provider,
                             settings: dict[str, Any], pricing: dict[str, Any], spend: Spend) -> dict[str, Any]:
    """Arm C, then the published workflow (arm A) if C could not complete.

    This is the opt-in shape a consumer would ship: a retrieval-based review
    that falls back to the existing workflow rather than report a partial one.
    The result is arm A's coverage when the fallback ran, with both attempts'
    requests, tool calls, and costs counted, and fallback_used set.
    """
    first = run_review(case, "C", repetition, service, provider, settings, pricing, spend)
    if first["execution"] != "incomplete":
        return {**first, "arm": "C+fallback", "fallback": None}
    second = run_review(case, "A", repetition, service, provider, settings, pricing, spend)
    totals = {}
    for key, value in second["totals"].items():
        other = first["totals"].get(key)
        if isinstance(value, bool) or isinstance(other, bool):
            totals[key] = bool(value) or bool(other)
        elif value is None or other is None:
            totals[key] = None
        else:
            totals[key] = round(value + other, 6)
    coverage = {**second["coverage"],
                "retrieval": {**second["coverage"]["retrieval"], "fallback_used": True,
                              "calls": first["coverage"]["retrieval"]["calls"],
                              "statuses": first["coverage"]["retrieval"]["statuses"],
                              "completion_calls": first["coverage"]["retrieval"]["completion_calls"]}}
    return {
        **second,
        "arm": "C+fallback",
        "execution": coverage["execution"],
        "coverage": coverage,
        "trace": {"requests": first["trace"]["requests"] + second["trace"]["requests"],
                  "tool_calls": first["trace"]["tool_calls"] + second["trace"]["tool_calls"]},
        "totals": totals,
        "fallback": {"from_review_id": first["review_id"], "reasons": first["coverage"]["execution_reasons"]},
        "spend_cap_reached": first["spend_cap_reached"] or second["spend_cap_reached"],
    }
