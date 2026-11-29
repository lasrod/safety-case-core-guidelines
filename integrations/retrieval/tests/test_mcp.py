"""The MCP server over stdio: three read-only tools, equivalent to the library."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any

import pytest

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig
from sccg_retrieval.embedding import HashEmbedder
from sccg_retrieval.index import build_index, resolve_index, validate_index

from conftest import open_service

pytest.importorskip("mcp")

REQUESTS = [
    ("sccg_get_review_profile", {"element": "GSN Goal"}),
    ("sccg_search_guidelines", {"queries": ["the claim relies on nothing having gone wrong", "selective evidence"],
                                "profile_id": "claim_review", "pass_id": "reasoning", "limit": 4}),
    ("sccg_search_guidelines", {"queries": ["how to phrase an assumption"]}),
    ("sccg_get_guidelines", {"ids": ["LF.5", "AR.3", "NO.1"], "profile_id": "claim_review", "pass_id": "reasoning"}),
    ("sccg_search_guidelines", {"queries": ["claim"], "index_id": "sccg-0.10.0-0000000000000000"}),
]


@pytest.fixture(scope="module")
def mcp_home(tmp_path_factory: pytest.TempPathFactory, catalog: Catalog, hash_config) -> Path:
    home = tmp_path_factory.mktemp("mcp-home")
    build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), home, promote_after=True)
    return home


async def _session(home: Path) -> tuple[list[Any], list[dict[str, Any]], str]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command=sys.executable,
                                   args=["-m", "sccg_retrieval.cli", "serve", "--home", str(home)])
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            init = await session.initialize()
            tools = (await session.list_tools()).tools
            index_id = None
            outputs = []
            for tool, arguments in REQUESTS:
                arguments = dict(arguments)
                if tool != "sccg_get_review_profile":
                    arguments.setdefault("index_id", index_id)
                result = await session.call_tool(tool, arguments)
                assert not result.is_error, result.content
                outputs.append(result.structured_content)
                if tool == "sccg_get_review_profile":
                    index_id = result.structured_content["provenance"]["index_id"]
            return tools, outputs, init.instructions or ""


def _identities(response: dict[str, Any]) -> Any:
    """What must agree between MCP and the library: ids, ranks, scores, outcomes, provenance."""
    if response["status"] != "ok":
        return response["status"], response["error"]["code"], response["provenance"]
    if response["tool"] == "sccg_search_guidelines":
        return ([[(r["rank"], r["guideline_id"], r["score"]) for r in q["results"]] for q in response["queries"]],
                [(g["id"], g["record_sha256"], g["scope"]["role"]) for g in response["guidelines"]],
                response["provenance"])
    if response["tool"] == "sccg_get_guidelines":
        return [(r["requested_id"], r["outcome"]) for r in response["results"]], response["provenance"]
    return response["expected_guideline_ids"], response["passes"], response["provenance"]


def test_mcp_matches_the_library_and_is_read_only(mcp_home: Path, hash_config) -> None:
    before = validate_index(resolve_index(mcp_home), check_qdrant=False)
    tools, outputs, instructions = asyncio.run(_session(mcp_home))

    assert sorted(tool.name for tool in tools) == sorted(
        ["sccg_get_review_profile", "sccg_search_guidelines", "sccg_get_guidelines"])
    for tool in tools:
        assert tool.annotations.read_only_hint is True and tool.annotations.destructive_hint is False
    assert "index_id" in instructions and "interpretation_only" in instructions

    service = open_service(mcp_home, hash_config)
    try:
        index_id = service.index_id
        for (tool, arguments), output in zip(REQUESTS, outputs):
            arguments = dict(arguments)
            if tool != "sccg_get_review_profile":
                arguments.setdefault("index_id", index_id)
            assert _identities(output) == _identities(service.call(tool, arguments))
    finally:
        service.close()
    assert outputs[-1]["error"]["code"] == "index_mismatch"
    after = validate_index(resolve_index(mcp_home), check_qdrant=True)
    assert before["ok"] and after["ok"], "a review session leaves the index unchanged"
