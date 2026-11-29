"""Read-only MCP server over stdio: three tools, no ingestion.

Each tool is a thin wrapper over RetrievalService, the same implementation the
CLI and the evaluation runners use. Building, loading, promoting, and deleting
indexes are CLI commands and are not reachable from here. The server is opened
on one concrete index and serves it until it is restarted.
"""
from __future__ import annotations

from typing import Any, Literal

from .service import RetrievalService
from .versions import RETRIEVAL_CONTRACT_VERSION

TOOL_NAMES = ("sccg_get_review_profile", "sccg_search_guidelines", "sccg_get_guidelines")

INSTRUCTIONS = """\
Experimental, read-only retrieval of Safety Case Core Guidelines (SCCG). Index {index_id}, content {sccg_version}.

1. Call sccg_get_review_profile first, with the selected element or the profile id. It returns the expected guideline ids, the passes with the instruction to apply in each, the availability rules, and the index_id. Pass that index_id on every later call; a call naming another index is refused.
2. Search with sccg_search_guidelines: up to {max_queries} short queries describing what you see in the element, with profile_id and, in a split review, pass_id. Results are whole canonical guideline records. Fetch exact ids with sccg_get_guidelines.
3. Cite guideline ids and quote statement or short_rule verbatim. Scores only rank results; they are not the probability that a guideline applies.
4. Report a finding only under a guideline whose scope says eligible_for_findings. A guideline marked interpretation_only may inform your judgment through its distinction note, but its findings belong to another pass or profile.
5. A delivered guideline is not an assessed one. Say which guidelines you assessed and which you did not. Empty, unknown, retired, failed, and budget_exhausted are different outcomes; never report a review that could not finish as a clean one.
"""


def build_server(service: RetrievalService):
    from mcp.server.mcpserver import MCPServer
    from mcp.types import ToolAnnotations

    config = service.config
    server = MCPServer(
        "sccg-retrieval",
        instructions=INSTRUCTIONS.format(index_id=service.index_id, sccg_version=service.catalog.sccg_version,
                                         max_queries=config.max_queries),
        version=RETRIEVAL_CONTRACT_VERSION,
    )
    read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

    def _request(**values: Any) -> dict[str, Any]:
        return {key: value for key, value in values.items() if value is not None}

    @server.tool(name="sccg_get_review_profile", annotations=read_only)
    def sccg_get_review_profile(
        profile_id: str | None = None,
        element: str | None = None,
        element_role: str | None = None,
        sccg_version: str | None = None,
        index_id: str | None = None,
    ) -> dict[str, Any]:
        """Resolve the review profile for a selected element (such as "GSN Goal"), an element role, or a profile id.

        Returns the expected guideline ids, the review passes with the verbatim instruction for each, the data
        packages and availability rules, the retired ids, and the index_id to pin for the rest of the review.
        Guideline bodies are not included; search or fetch them.
        """
        return service.get_review_profile(_request(profile_id=profile_id, element=element, element_role=element_role,
                                                   sccg_version=sccg_version, index_id=index_id))

    @server.tool(name="sccg_search_guidelines", annotations=read_only)
    def sccg_search_guidelines(
        index_id: str,
        queries: list[str],
        profile_id: str | None = None,
        pass_id: str | None = None,
        limit: int = config.default_limit,
        review_id: str | None = None,
        sccg_version: str | None = None,
    ) -> dict[str, Any]:
        """Search SCCG guidelines with up to three short queries.

        With profile_id (and optionally pass_id) only that profile's or pass's guidelines are searched. Without a
        profile this is discovery mode, which is not a review. Each guideline appears once, as its whole canonical
        record, with its scope and any distinction-note neighbours. Records that do not fit the response budget are
        listed in budget.omitted_ids, never cut. Pass review_id to count the call against the review's tool budget.
        """
        return service.search_guidelines(_request(index_id=index_id, queries=queries, profile_id=profile_id,
                                                  pass_id=pass_id, limit=limit, review_id=review_id,
                                                  sccg_version=sccg_version))

    @server.tool(name="sccg_get_guidelines", annotations=read_only)
    def sccg_get_guidelines(
        index_id: str,
        ids: list[str],
        detail: Literal["full", "core"] = "full",
        profile_id: str | None = None,
        pass_id: str | None = None,
        review_id: str | None = None,
        sccg_version: str | None = None,
    ) -> dict[str, Any]:
        """Fetch guidelines by exact id, without ranking.

        Each id comes back found (the canonical record, or with detail="core" the published assessment-core
        fields), retired (with its note and every replacement), or unknown. Give profile_id and pass_id to learn
        whether a finding may be reported under each guideline in that scope.
        """
        return service.get_guidelines(_request(index_id=index_id, ids=ids, detail=detail, profile_id=profile_id,
                                               pass_id=pass_id, review_id=review_id, sccg_version=sccg_version))

    return server


def serve(service: RetrievalService) -> None:
    server = build_server(service)
    try:
        server.run("stdio")
    finally:
        service.close()
