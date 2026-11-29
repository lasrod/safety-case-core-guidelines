"""Illustrative Assurance Forge integration of experimental SCCG retrieval.

This is an example for a consumer, not Assurance Forge code. It shows the
parts the consumer owns and how they meet the SCCG side:

- mapping the tool's own element types onto SCCG element names (by element
  role) and resolving the review profile from the selected element;
- building every package of the profile under the published field names,
  with its availability decided by the published rule, so a review is never
  told nothing about a package;
- keeping retrieval opt-in (SCCG_RETRIEVAL_EXPERIMENTAL=1), pinning one index
  for the whole review, and falling back to the existing workflow when a
  retrieval-based review cannot complete;
- reverting: with the flag unset, the published workflow runs exactly as
  before, with no index involved.

The graph format here is a toy: {"nodes": {id: {"type", "text", ...}},
"edges": [{"from", "to", "kind"}]}, with kinds "supported_by" and
"in_context_of".
"""
from __future__ import annotations

import os
from typing import Any

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.evaluation.providers import Provider
from sccg_retrieval.evaluation.review_runner import Spend, run_review, run_review_with_fallback
from sccg_retrieval.service import RetrievalService

FEATURE_FLAG = "SCCG_RETRIEVAL_EXPERIMENTAL"

# The tool's element types, mapped onto SCCG's selectable element names.
SCCG_ELEMENT_BY_TOOL_TYPE = {
    "Goal": "GSN Goal",
    "Strategy": "GSN Strategy",
    "Solution": "GSN Solution",
    "Context": "GSN Context",
    "Assumption": "GSN Assumption",
    "Justification": "GSN Justification",
}

# Packages this example has a source for. Everything else is not_implemented,
# which the published rule says is never a finding and never silences a guideline.
IMPLEMENTED = {"SELECTED_CLAIM", "PARENT", "CHILDREN", "STRATEGY", "DIRECT_CONTEXT", "INHERITED_CONTEXT",
               "EVIDENCE_PATH"}


def _element(graph: dict[str, Any], node_id: str) -> dict[str, Any]:
    node = graph["nodes"][node_id]
    return {"element_id": node_id, "element_type": SCCG_ELEMENT_BY_TOOL_TYPE[node["type"]], "text": node["text"]}


def _targets(graph: dict[str, Any], node_id: str, kind: str) -> list[str]:
    return [edge["to"] for edge in graph["edges"] if edge["from"] == node_id and edge["kind"] == kind]


def _sources(graph: dict[str, Any], node_id: str, kind: str) -> list[str]:
    return [edge["from"] for edge in graph["edges"] if edge["to"] == node_id and edge["kind"] == kind]


def is_populated(value: Any) -> bool:
    return value not in (None, "", [], {})


def availability(package: dict[str, Any], data: dict[str, Any] | None) -> str:
    """The published rule: available when required fields are present and any field is populated."""
    if data is None:
        return "not_implemented"
    if all(field in data for field in package["required_fields"]) and any(is_populated(v) for v in data.values()):
        return "available"
    return "empty"


def build_packages(catalog: Catalog, profile: dict[str, Any], graph: dict[str, Any], node_id: str,
                   withheld: set[str] = frozenset()) -> dict[str, dict[str, Any]]:
    parent_ids = _sources(graph, node_id, "supported_by")
    children = _targets(graph, node_id, "supported_by")
    context = _targets(graph, node_id, "in_context_of")
    strategies = [c for c in children if graph["nodes"][c]["type"] == "Strategy"]

    def of_type(ids: list[str], kind: str) -> list[dict[str, Any]]:
        return [_element(graph, i) for i in ids if graph["nodes"][i]["type"] == kind]

    def ancestors(start: str) -> list[str]:
        seen, frontier = [], _sources(graph, start, "supported_by")
        while frontier:
            current = frontier.pop()
            if current not in seen:
                seen.append(current)
                frontier += _sources(graph, current, "supported_by")
        return seen

    def evidence_below(start: str) -> list[str]:
        found, frontier = [], list(_targets(graph, start, "supported_by"))
        while frontier:
            current = frontier.pop(0)
            if graph["nodes"][current]["type"] == "Solution":
                found.append(current)
            frontier += _targets(graph, current, "supported_by")
        return found

    ancestor_context = [c for a in ancestors(node_id) for c in _targets(graph, a, "in_context_of")]
    evidence = evidence_below(node_id)
    builders = {
        "SELECTED_CLAIM": lambda: {**_element(graph, node_id),
                                   "undeveloped": bool(graph["nodes"][node_id].get("undeveloped", False))},
        "PARENT": lambda: _element(graph, parent_ids[0]) if parent_ids else {"element_id": None, "element_type": None,
                                                                           "text": None},
        "CHILDREN": lambda: {"child_elements": [_element(graph, c) for c in children]},
        "STRATEGY": lambda: _element(graph, strategies[0]) if strategies else {"element_id": None,
                                                                              "element_type": None, "text": None},
        "DIRECT_CONTEXT": lambda: {"context_elements": of_type(context, "Context"),
                                   "assumptions": of_type(context, "Assumption"),
                                   "justifications": of_type(context, "Justification")},
        "INHERITED_CONTEXT": lambda: {"ancestor_context": of_type(ancestor_context, "Context"),
                                      "ancestor_assumptions": of_type(ancestor_context, "Assumption")},
        "EVIDENCE_PATH": lambda: {"path_elements": [_element(graph, c) for c in children],
                                  "evidence_items": [_element(graph, e) for e in evidence]},
    }
    packages = {}
    for package_id in profile["required_data"] + profile["optional_data"]:
        if package_id in withheld:
            packages[package_id] = {"availability": "withheld"}
            continue
        data = builders[package_id]() if package_id in builders and package_id in IMPLEMENTED else None
        state = availability(catalog.data_packages[package_id], data)
        packages[package_id] = {"availability": state, **({"data": data} if data is not None else {})}
    return packages


def review_element(graph: dict[str, Any], node_id: str, service: RetrievalService | None, provider: Provider,
                   settings: dict[str, Any], pricing: dict[str, Any], catalog: Catalog,
                   spend: Spend | None = None) -> dict[str, Any]:
    """Review one element: retrieval with fallback when opted in, the published workflow otherwise."""
    element = SCCG_ELEMENT_BY_TOOL_TYPE[graph["nodes"][node_id]["type"]]
    profile, _ = catalog.resolve_profile(element=element)
    case = {
        "id": f"af-{node_id}",
        "input": {"profile_id": profile["id"], "scope": {"type": "full_profile"}, "element": element,
                  "packages": build_packages(catalog, profile, graph, node_id)},
    }
    spend = spend or Spend(settings.get("max_spend_usd"))
    if os.environ.get(FEATURE_FLAG) == "1":
        if service is None:
            raise RuntimeError(f"{FEATURE_FLAG}=1 needs a RetrievalService opened on a pinned index")
        return run_review_with_fallback(case, 0, service, provider, settings, pricing, spend)
    if service is None:
        raise RuntimeError("this example runs the published workflow through the same runner, which needs the "
                           "catalogue of a service; a real consumer keeps its existing code path here")
    return run_review(case, "A", 0, service, provider, settings, pricing, spend)
