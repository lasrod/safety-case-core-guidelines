"""What a review covered, reconciled against what it was delivered.

The ledger records the declared scope before the review starts, every guideline
delivery (from tool responses, or from a prompt in the published workflow),
every pass outcome, and the reviewer's judgments and findings. result()
produces the coverage record of schemas/review_coverage.schema.json and checks
the invariants against the trace:

- A guideline counts as assessed only when it is in the requested scope, its
  core or full record was delivered under the pinned index, and the reviewer
  returned a judgment other than not_assessed. Delivery alone is not
  assessment.
- A finding counts only under a guideline of its own pass (review_pass_merge),
  in scope, delivered, and not interpretation-only. Others are discarded and
  listed.
- A full-profile review is completed only when every expected guideline is
  assessed, every pass completed or was recovered, and the review budget was
  not exhausted. Anything else is incomplete; it is never relabelled targeted.
- If the selected element was unavailable there was nothing to review: the
  execution is not_performed, which is not an empty result.
"""
from __future__ import annotations

from typing import Any

from .catalog import Catalog
from .versions import RETRIEVAL_CONTRACT_VERSION

JUDGMENTS = ("finding", "no_finding_on_supplied_data", "limited_assessment_on_supplied_data", "not_assessed")
DELIVERY_RANK = {"not_delivered": 0, "core": 1, "full": 2}


class ReviewLedger:
    def __init__(
        self,
        review_id: str,
        catalog: Catalog,
        provenance: dict[str, Any],
        profile_id: str,
        scope_type: str = "full_profile",
        guideline_ids: list[str] | None = None,
    ) -> None:
        if scope_type not in ("full_profile", "targeted"):
            raise ValueError("scope_type must be full_profile or targeted")
        profile = catalog.profiles[profile_id]
        if scope_type == "full_profile":
            expected = list(profile["guideline_ids"])
        else:
            if not guideline_ids:
                raise ValueError("a targeted scope names its guideline ids before the review starts")
            outside = [gid for gid in guideline_ids if gid not in profile["guideline_ids"]]
            if outside:
                raise ValueError(f"targeted ids {outside!r} are not in {profile_id}")
            expected = list(guideline_ids)
        self.review_id = review_id
        self.catalog = catalog
        self.provenance = provenance
        self.profile_id = profile_id
        self.scope_type = scope_type
        self.expected = expected
        self.pass_of = {gid: catalog.owning_pass(profile_id, gid) for gid in profile["guideline_ids"]}
        self.pass_ids = [entry["id"] for entry in catalog.passes(profile_id)]
        if scope_type == "targeted":
            self.pass_ids = [pid for pid in self.pass_ids if any(self.pass_of[g] == pid for g in expected)]
        if not self.pass_ids:
            # A profile without passes is reviewed in one request, recorded as the pass "single".
            self.pass_ids = ["single"]
        self.delivery: dict[str, str] = {}
        self.passes: dict[str, dict[str, Any]] = {}
        self.judgments: dict[str, dict[str, Any]] = {}
        self.findings: list[dict[str, Any]] = []
        self.discarded: list[dict[str, Any]] = []
        self.violations: list[dict[str, Any]] = []
        self.retrieval_calls = 0
        self.completion_calls = 0
        self.fallback_used = False
        self.statuses = {"succeeded": 0, "empty_result": 0, "failed": 0, "budget_exhausted": 0}
        self.budget_exhausted = False
        self.selected_available: bool | None = None
        self.context: list[dict[str, Any]] = []

    # Trace

    def _violation(self, code: str, message: str, guideline_id: str | None = None) -> None:
        entry: dict[str, Any] = {"code": code, "message": message}
        if guideline_id:
            entry["guideline_id"] = guideline_id
        self.violations.append(entry)

    def record_delivery(self, guideline_id: str, delivery: str, index_id: str) -> None:
        if index_id != self.provenance["index_id"]:
            self._violation("mixed_index", f"{guideline_id} was delivered from {index_id}, not the pinned index",
                            guideline_id)
            return
        if DELIVERY_RANK[delivery] > DELIVERY_RANK.get(self.delivery.get(guideline_id, "not_delivered"), 0):
            self.delivery[guideline_id] = delivery

    def record_prompt_delivery(self, guideline_ids: list[str]) -> None:
        """Records sent in full in a request, as the published workflow does."""
        for guideline_id in guideline_ids:
            self.record_delivery(guideline_id, "full", self.provenance["index_id"])

    def record_tool_response(self, response: dict[str, Any], completion: bool = False) -> None:
        tool = response.get("tool")
        if tool == "sccg_get_review_profile":
            return
        self.retrieval_calls += 1
        if completion:
            self.completion_calls += 1
        status = response.get("retrieval_status", "failed")
        self.statuses[status] = self.statuses.get(status, 0) + 1
        if status == "budget_exhausted":
            self.budget_exhausted = True
        if response.get("status") != "ok":
            return
        index_id = response["provenance"]["index_id"]
        if tool == "sccg_search_guidelines":
            for entry in response["guidelines"]:
                self.record_delivery(entry["id"], entry["delivery"], index_id)
        elif tool == "sccg_get_guidelines":
            for result in response["results"]:
                if result["outcome"] == "found":
                    entry = result["guideline"]
                    self.record_delivery(entry["id"], entry["delivery"], index_id)

    def record_pass(self, pass_id: str, status: str, attempts: int = 1, recovery: str | None = None) -> None:
        if status not in ("completed", "recovered", "failed", "not_run"):
            raise ValueError(f"unknown pass status {status!r}")
        self.passes[pass_id] = {"id": pass_id, "status": status, "attempts": attempts, "recovery": recovery}

    def mark_budget_exhausted(self) -> None:
        self.budget_exhausted = True

    def set_context(self, packages: dict[str, str], required: list[str], selected_package: str) -> None:
        """Availability of every package, in the published states."""
        self.selected_available = packages.get(selected_package) == "available"
        self.context = [
            {"package_id": package_id, "availability": state, "required": package_id in required}
            for package_id, state in packages.items() if state != "available"
        ]

    def record_judgments(self, pass_id: str | None, judgments: list[dict[str, Any]],
                         findings: list[dict[str, Any]]) -> None:
        """One pass's (or one request's) structured output."""
        for judgment in judgments:
            gid = judgment.get("guideline_id")
            value = judgment.get("judgment")
            if value not in JUDGMENTS:
                self._violation("invalid_judgment", f"{gid}: {value!r} is not a published judgment", gid)
                continue
            if gid not in self.expected:
                self._violation("out_of_scope_assessment", f"{gid} is not in the requested scope", gid)
                continue
            if pass_id is not None and self.pass_of.get(gid) not in (pass_id, None):
                self._violation("out_of_pass_assessment", f"{gid} was judged in pass {pass_id}, it belongs to "
                                f"{self.pass_of.get(gid)}", gid)
                continue
            self.judgments[gid] = {"judgment": value, "pass_id": pass_id, "limitation": judgment.get("limitation")}
        for finding in findings:
            gid = finding.get("guideline_id")
            kept = {"guideline_id": gid, "pass_id": pass_id, "location": finding.get("location", ""),
                    "explanation": finding.get("explanation", "")}
            if finding.get("repair"):
                kept["repair"] = finding["repair"]
            reason = None
            if not isinstance(gid, str) or not self.catalog.is_active(gid):
                reason = "unknown_or_retired_id"
            elif gid not in self.pass_of:
                reason = "interpretation_only"
            elif gid not in self.expected:
                reason = "outside_scope"
            elif pass_id is not None and self.pass_of[gid] not in (pass_id, None):
                reason = "outside_pass"
            elif self.delivery.get(gid, "not_delivered") == "not_delivered":
                reason = "not_delivered"
            if reason:
                self.discarded.append({**kept, "discard_reason": reason})
            else:
                self.findings.append(kept)

    # Result

    def result(self) -> dict[str, Any]:
        violations = list(self.violations)

        def add(code: str, message: str, guideline_id: str | None = None) -> None:
            entry: dict[str, Any] = {"code": code, "message": message}
            if guideline_id:
                entry["guideline_id"] = guideline_id
            violations.append(entry)

        reasons: list[str] = []
        guidelines = []
        kept_by_guideline: dict[str, int] = {}
        for finding in self.findings:
            kept_by_guideline[finding["guideline_id"]] = kept_by_guideline.get(finding["guideline_id"], 0) + 1
        assessed, unassessed = [], []
        not_performed = self.selected_available is False
        for gid in self.expected:
            delivery = self.delivery.get(gid, "not_delivered")
            judgment = self.judgments.get(gid, {}).get("judgment", "not_assessed")
            count = kept_by_guideline.get(gid, 0)
            if not_performed:
                judgment = "not_assessed"
            elif judgment != "not_assessed" and delivery == "not_delivered":
                add("assessed_without_delivery",
                                f"{gid} was judged but its record was never delivered under the pinned index", gid)
                judgment = "not_assessed"
            if judgment == "finding" and count == 0:
                add("finding_without_kept_finding", f"{gid} is judged a finding but no finding was kept",
                                gid)
            if count and judgment not in ("finding", "not_assessed"):
                add("finding_contradicts_judgment", f"{gid} has a kept finding but judgment {judgment}",
                                gid)
                judgment = "finding"
            entry = {"id": gid, "pass_id": self.pass_of.get(gid), "judgment": judgment, "delivery": delivery,
                     "finding_count": count if not not_performed else 0}
            limitation = self.judgments.get(gid, {}).get("limitation")
            if limitation and judgment == "limited_assessment_on_supplied_data":
                entry["limitation"] = limitation
            guidelines.append(entry)
            (assessed if judgment != "not_assessed" else unassessed).append(gid)

        passes = [self.passes.get(pid, {"id": pid, "status": "not_run", "attempts": 0, "recovery": None})
                  for pid in self.pass_ids]
        findings = self.findings
        if not_performed:
            execution = "not_performed"
            reasons.append("the selected-element package was not available, so no review was performed")
            if self.findings or self.discarded:
                add("findings_without_review", "findings were reported although no review was possible")
            findings = []
        else:
            failed = [entry["id"] for entry in passes if entry["status"] in ("failed", "not_run")]
            if failed:
                reasons.append(f"passes not completed: {', '.join(failed)}")
            if unassessed:
                reasons.append(f"{len(unassessed)} expected guidelines not assessed")
            if self.budget_exhausted:
                reasons.append("the review tool budget was exhausted")
            if self.selected_available is None:
                reasons.append("package availability was not recorded")
            execution = "incomplete" if reasons else "completed"
        return {
            "retrieval_contract_version": RETRIEVAL_CONTRACT_VERSION,
            "review_id": self.review_id,
            "provenance": self.provenance,
            "requested_scope": {
                "type": self.scope_type,
                "profile_id": self.profile_id,
                "pass_ids": self.pass_ids,
                "guideline_ids": self.expected,
            },
            "execution": execution,
            "execution_reasons": reasons,
            "expected_guideline_ids": self.expected,
            "assessed_guideline_ids": assessed,
            "unassessed_guideline_ids": unassessed,
            "guidelines": guidelines,
            "passes": passes,
            "retrieval": {"calls": self.retrieval_calls, "statuses": dict(self.statuses),
                          "completion_calls": self.completion_calls, "fallback_used": self.fallback_used},
            "context_limitations": self.context,
            "findings": findings,
            "discarded_findings": self.discarded,
            "invariant_violations": violations,
        }
