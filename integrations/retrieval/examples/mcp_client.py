"""Minimal stdio MCP client for the experimental SCCG retrieval server.

Starts `sccg-retrieval serve`, resolves the profile for a GSN Goal, pins the
index_id it returns, searches one pass, and fetches an exact id. Run from
integrations/retrieval after building or loading an index:

    uv run --extra mcp python examples/mcp_client.py
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    # MCP launches servers with a minimal environment; pass the work directory explicitly.
    env = {key: os.environ[key] for key in ("SCCG_RETRIEVAL_HOME", "SCCG_MODEL_CACHE") if key in os.environ}
    server = StdioServerParameters(command=sys.executable, args=["-m", "sccg_retrieval.cli", "serve"], env=env)
    async with stdio_client(server) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            profile = (await session.call_tool("sccg_get_review_profile", {"element": "GSN Goal"})).structured_content
            index_id = profile["provenance"]["index_id"]  # pin it for every later call
            print("index", index_id, "expects", len(profile["expected_guideline_ids"]), "guidelines")

            found = (await session.call_tool("sccg_search_guidelines", {
                "index_id": index_id,
                "profile_id": "claim_review",
                "pass_id": "reasoning",
                "queries": ["Safety conclusion based on the absence of reported incidents"],
                "limit": 5,
            })).structured_content
            for result in found["queries"][0]["results"]:
                print(result["rank"], result["guideline_id"], result["score"])
            for guideline in found["guidelines"][:1]:
                print(json.dumps({"id": guideline["id"], "statement": guideline["record"]["statement"],
                                  "scope": guideline["scope"]}, indent=2))

            exact = (await session.call_tool("sccg_get_guidelines", {"index_id": index_id, "ids": ["AR.3"]}))
            retirement = exact.structured_content["results"][0]
            print(retirement["outcome"], [entry["id"] for entry in retirement["retirement"]["replaced_by"]])


if __name__ == "__main__":
    asyncio.run(main())
