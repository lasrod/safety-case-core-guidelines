"""The Assurance Forge integration example: packages, opt-in, fallback, revert."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig
from sccg_retrieval.embedding import HashEmbedder
from sccg_retrieval.evaluation.providers import ScriptedProvider
from sccg_retrieval.evaluation.review_eval import load_pricing, load_settings
from sccg_retrieval.index import build_index

from conftest import open_service

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "assurance_forge"
sys.path.insert(0, str(EXAMPLE))
import af_adapter  # noqa: E402

GRAPH = json.loads((EXAMPLE / "sample_graph.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def af_service(tmp_path_factory, catalog: Catalog, hash_config):
    home = tmp_path_factory.mktemp("af-home")
    build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), home, promote_after=True)
    service = open_service(home, hash_config)
    yield service
    service.close()


class SkipInArmC(ScriptedProvider):
    """Never submits in arm C, so C is incomplete and the fallback must run."""

    def create(self, **kwargs):
        if kwargs["context"]["arm"] == "C":
            self.skip_submit_passes = {"reasoning"}
        else:
            self.skip_submit_passes = set()
        return super().create(**kwargs)


def test_packages_follow_the_published_rule(catalog: Catalog) -> None:
    profile, _ = catalog.resolve_profile(element="GSN Goal")
    packages = af_adapter.build_packages(catalog, profile, GRAPH, "G2", withheld={"CHANGE_HISTORY"})
    assert set(packages) == set(profile["required_data"] + profile["optional_data"])
    assert packages["SELECTED_CLAIM"]["availability"] == "available"
    assert packages["CHILDREN"]["availability"] == "available"
    assert packages["DIRECT_CONTEXT"]["availability"] == "empty", "a source with nothing in it is a fact"
    assert packages["INHERITED_CONTEXT"]["availability"] == "available"
    assert packages["EVIDENCE_ITEM"] == {"availability": "not_implemented"}
    assert packages["CHANGE_HISTORY"] == {"availability": "withheld"}
    top = af_adapter.build_packages(catalog, profile, GRAPH, "G1")
    assert top["PARENT"]["availability"] == "empty"
    for package_id, supply in packages.items():
        fields = set(catalog.data_packages[package_id]["required_fields"] + catalog.data_packages[package_id]["optional_fields"])
        assert set(supply.get("data", {})) <= fields, package_id


def test_flag_off_runs_the_published_workflow(af_service, catalog, monkeypatch) -> None:
    monkeypatch.delenv(af_adapter.FEATURE_FLAG, raising=False)
    result = af_adapter.review_element(GRAPH, "G2", af_service, ScriptedProvider(), load_settings(), load_pricing(),
                                       catalog)
    assert result["arm"] == "A" and result["totals"]["tool_calls"] == 0 and result["execution"] == "completed"


def test_flag_on_uses_retrieval_and_needs_no_fallback(af_service, catalog, monkeypatch) -> None:
    monkeypatch.setenv(af_adapter.FEATURE_FLAG, "1")
    result = af_adapter.review_element(GRAPH, "G2", af_service, ScriptedProvider(), load_settings(), load_pricing(),
                                       catalog)
    assert result["arm"] == "C+fallback" and result["fallback"] is None
    assert result["execution"] == "completed" and result["totals"]["tool_calls"] > 0
    assert result["coverage"]["provenance"]["index_id"] == af_service.index_id


def test_incomplete_retrieval_falls_back_and_counts_both(af_service, catalog, monkeypatch) -> None:
    monkeypatch.setenv(af_adapter.FEATURE_FLAG, "1")
    result = af_adapter.review_element(GRAPH, "G2", af_service, SkipInArmC(), load_settings(), load_pricing(), catalog)
    assert result["fallback"] and result["coverage"]["retrieval"]["fallback_used"] is True
    assert result["execution"] == "completed", "the published workflow completed the review"
    arms = {request["pass_id"] for request in result["trace"]["requests"]}
    assert "reasoning" in arms
    assert result["totals"]["tool_calls"] > 0 and result["totals"]["model_requests"] > 4
    assert result["totals"]["pass_retries"] >= 1, "the failed retrieval attempt's retry is still counted"
