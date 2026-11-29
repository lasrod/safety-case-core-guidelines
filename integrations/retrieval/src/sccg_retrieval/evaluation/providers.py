"""Model providers for the review runner.

AnthropicProvider calls the Messages API with the frozen experiment settings.
ScriptedProvider is a deterministic offline stand-in that exercises the runner,
the tools, the ledger, and the accounting without any model; its output is a
plumbing check and never a measurement, and every run it produces says so.

Both return a ProviderResponse with the provider's own usage figures. Cost is
computed from a pinned price table, never estimated by the provider.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

TAG = re.compile(r"<(guidelines|case)>\n(.*?)\n</\1>", re.DOTALL)


@dataclass
class ProviderResponse:
    content: list[Any]               # blocks to send back unchanged in the next request
    blocks: list[dict[str, Any]]     # the same blocks as plain dicts, for the runner and the trace
    stop_reason: str
    usage: dict[str, int]
    latency_ms: float
    request_id: str | None = None
    model: str | None = None
    usage_is_estimate: bool = False


class Provider(Protocol):
    name: str
    measures: bool

    def describe(self) -> dict[str, Any]: ...

    def create(self, *, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
               context: dict[str, Any]) -> ProviderResponse: ...


class ProviderUnavailable(Exception):
    """Credentials, the SDK, or an authorised spend cap is missing."""


def anthropic_credentials_present() -> bool:
    """Whether the SDK can resolve a credential without asking anyone."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    federation = ("ANTHROPIC_FEDERATION_RULE_ID", "ANTHROPIC_ORGANIZATION_ID")
    if all(os.environ.get(name) for name in federation) and (
            os.environ.get("ANTHROPIC_IDENTITY_TOKEN") or os.environ.get("ANTHROPIC_IDENTITY_TOKEN_FILE")):
        return True
    profile_dir = Path.home() / ".config" / "anthropic"
    return profile_dir.is_dir() and any(profile_dir.rglob("*"))


class AnthropicProvider:
    name = "anthropic"
    measures = True

    def __init__(self, config: dict[str, Any]) -> None:
        try:
            import anthropic
        except ImportError as error:
            raise ProviderUnavailable("the anthropic SDK is not installed; uv sync --extra eval") from error
        if not anthropic_credentials_present():
            raise ProviderUnavailable("no Anthropic credential: set ANTHROPIC_API_KEY or log in with `ant auth login`")
        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.config = config

    def describe(self) -> dict[str, Any]:
        keys = ("model", "effort", "thinking", "max_tokens", "fallbacks", "prompt_cache")
        return {"provider": self.name, **{key: self.config[key] for key in keys},
                "sdk": f"anthropic {self._anthropic.__version__}"}

    def create(self, *, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
               context: dict[str, Any]) -> ProviderResponse:
        params: dict[str, Any] = {
            "model": self.config["model"],
            "max_tokens": self.config["max_tokens"],
            "system": system,
            "messages": messages,
            "tools": tools,
            "thinking": self.config["thinking"],
            "output_config": {"effort": self.config["effort"]},
        }
        if self.config.get("prompt_cache") == "on":
            params["cache_control"] = {"type": "ephemeral"}
        started = time.perf_counter()
        with self.client.messages.stream(**params) as stream:
            message = stream.get_final_message()
        latency = (time.perf_counter() - started) * 1000
        usage = message.usage
        return ProviderResponse(
            content=list(message.content),
            blocks=[block.model_dump(mode="json") for block in message.content],
            stop_reason=message.stop_reason or "unknown",
            usage={
                "input_tokens": usage.input_tokens or 0,
                "output_tokens": usage.output_tokens or 0,
                "cache_read_input_tokens": usage.cache_read_input_tokens or 0,
                "cache_creation_input_tokens": usage.cache_creation_input_tokens or 0,
            },
            latency_ms=round(latency, 1),
            request_id=getattr(message, "_request_id", None),
            model=message.model,
        )


@dataclass
class ScriptedProvider:
    """Offline stand-in. Searches once per pass, then judges what it was shown.

    A guideline whose published candidate markers occur in the selected element
    text gets a finding; every other guideline it saw gets
    no_finding_on_supplied_data. It never sees labels: it reads only the
    requests the runner builds.
    """

    name: str = "scripted-offline"
    measures: bool = False
    requests: list[dict[str, Any]] = field(default_factory=list)
    skip_submit_passes: set[str] = field(default_factory=set)

    def describe(self) -> dict[str, Any]:
        return {"provider": self.name, "model": None,
                "note": "Deterministic offline plumbing check. Not a model and not a measurement."}

    def _visible(self, messages: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], str]:
        records: dict[str, dict[str, Any]] = {}
        element_text = ""
        for message in messages:
            content = message["content"]
            parts = [content] if isinstance(content, str) else content
            for part in parts:
                text = part if isinstance(part, str) else part.get("text") or part.get("content") or ""
                if not isinstance(text, str):
                    continue
                for tag, body in TAG.findall(text):
                    data = json.loads(body)
                    if tag == "guidelines":
                        records.update({record["id"]: record for record in data})
                    else:
                        selected = next((supply for pid, supply in data["packages"].items()
                                         if pid.startswith("SELECTED_")), {})
                        element_text = json.dumps(selected.get("data", {}))
                if isinstance(part, dict) and part.get("type") == "tool_result":
                    try:
                        response = json.loads(part["content"])
                    except (TypeError, ValueError):
                        continue
                    for entry in response.get("guidelines", []):
                        if entry["scope"]["eligible_for_findings"]:
                            records[entry["id"]] = entry["record"]
                    for result in response.get("results", []):
                        guideline = result.get("guideline")
                        if guideline and guideline["scope"]["eligible_for_findings"]:
                            records[guideline["id"]] = guideline["record"]
        return records, element_text

    def create(self, *, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
               context: dict[str, Any]) -> ProviderResponse:
        self.requests.append({"system": system, "messages": json.loads(json.dumps(messages, default=str)),
                              "tools": [tool["name"] for tool in tools], "context": context})
        tool_names = {tool["name"] for tool in tools}
        searched = any(isinstance(m["content"], list) and any(
            isinstance(p, dict) and p.get("type") == "tool_result" for p in m["content"]) for m in messages)
        records, element_text = self._visible(messages)
        blocks: list[dict[str, Any]]
        if "sccg_search_guidelines" in tool_names and not searched:
            query = (element_text[:300] or "claim") if element_text else "claim"
            arguments = {"index_id": context["index_id"], "queries": [query], "limit": 5}
            if context.get("profile_id"):
                arguments["profile_id"] = context["profile_id"]
            if context.get("pass_id"):
                arguments["pass_id"] = context["pass_id"]
            blocks = [{"type": "tool_use", "id": f"toolu_s{len(self.requests)}", "name": "sccg_search_guidelines",
                       "input": arguments}]
            stop = "tool_use"
        elif context.get("pass_id") in self.skip_submit_passes:
            blocks = [{"type": "text", "text": "I have reviewed the element."}]
            stop = "end_turn"
        else:
            judgments, findings = [], []
            lowered = element_text.lower()
            for gid in sorted(records):
                terms = [term for marker in records[gid].get("tool", {}).get("markers", [])
                         if marker.get("effect") == "candidate" for term in marker["terms"]]
                hit = next((term for term in terms if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", lowered)), None)
                judgments.append({"guideline_id": gid, "judgment": "finding" if hit else "no_finding_on_supplied_data"})
                if hit:
                    findings.append({"guideline_id": gid, "location": context.get("selected_location", ""),
                                     "explanation": f"The element uses the candidate marker '{hit}'."})
            blocks = [{"type": "tool_use", "id": f"toolu_r{len(self.requests)}", "name": "submit_review",
                       "input": {"judgments": judgments, "findings": findings}}]
            stop = "tool_use"
        characters = len(system) + len(json.dumps(messages, default=str))
        return ProviderResponse(
            content=blocks, blocks=blocks, stop_reason=stop,
            usage={"input_tokens": characters // 4, "output_tokens": len(json.dumps(blocks)) // 4,
                   "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0},
            latency_ms=0.0, model=None, usage_is_estimate=True,
        )


def request_cost(usage: dict[str, int], model: str | None, pricing: dict[str, Any]) -> float | None:
    """Cost from the provider's own usage and the pinned price table."""
    prices = pricing["models"].get(model or "")
    if prices is None:
        return None
    return round(
        usage["input_tokens"] / 1e6 * prices["input_per_mtok"]
        + usage["output_tokens"] / 1e6 * prices["output_per_mtok"]
        + usage["cache_read_input_tokens"] / 1e6 * prices["cache_read_per_mtok"]
        + usage["cache_creation_input_tokens"] / 1e6 * prices["cache_write_per_mtok"],
        6,
    )


def worst_case_cost(input_characters: int, max_tokens: int, model: str | None, pricing: dict[str, Any]) -> float:
    """An upper bound for the next request, used to stop before a spend cap is crossed."""
    prices = pricing["models"].get(model or "")
    if prices is None:
        return 0.0
    # Roughly one token per three characters is generous for English JSON.
    return input_characters / 3 / 1e6 * prices["cache_write_per_mtok"] + max_tokens / 1e6 * prices["output_per_mtok"]
