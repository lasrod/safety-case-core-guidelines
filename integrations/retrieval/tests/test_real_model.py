"""The one test against the pinned real model and its tokenizer.

It needs the pinned revision in the model cache (`sccg-retrieval fetch-model`).
Locally it is reported as skipped when the cache is absent; in CI,
SCCG_REQUIRE_REAL_MODEL=1 turns a missing cache into a failure, so the check
is never silently skipped there.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig
from sccg_retrieval.embedding import EmbeddingConfig, FastEmbedEmbedder, local_model_dir
from sccg_retrieval.errors import IntegrityError
from sccg_retrieval.index import build_index, export_bundle, load_bundle, validate_index
from sccg_retrieval.paths import default_home

pytestmark = pytest.mark.real_model
CONFIG = Path(__file__).resolve().parents[1] / "configs" / "embedding" / "fastembed-all-minilm-l6-v2.json"


@pytest.fixture(scope="module")
def real_embedder() -> FastEmbedEmbedder:
    config = EmbeddingConfig.load(CONFIG)
    home = default_home()
    try:
        local_model_dir(config, home)
    except IntegrityError as error:
        if os.environ.get("SCCG_REQUIRE_REAL_MODEL") == "1":
            pytest.fail(f"SCCG_REQUIRE_REAL_MODEL=1 but the pinned model is unavailable: {error}")
        pytest.skip(f"pinned model not in the local cache: {error}")
    return FastEmbedEmbedder(config, home)


def test_token_counter_matches_the_model_and_never_truncates(real_embedder: FastEmbedEmbedder) -> None:
    text = "State each claim as a sentence that can in principle be shown true or false."
    assert real_embedder.count_tokens(text) == real_embedder._model.model.tokenizer.encode(text).ids.__len__()
    long_text = " ".join(["hazard"] * 400)
    assert real_embedder.count_tokens(long_text) > real_embedder.config.max_input_tokens
    with pytest.raises(IntegrityError, match="truncated"):
        real_embedder.embed_documents([long_text])


def test_real_index_builds_validates_and_loads(tmp_path: Path, catalog: Catalog, real_embedder) -> None:
    handle = build_index(catalog, real_embedder, ChunkingConfig(), tmp_path / "build", promote_after=True)
    report = validate_index(handle.directory, embedder=real_embedder)
    assert report["ok"], report["failures"]
    assert handle.manifest["counts"]["max_input_tokens_observed"] <= 256
    archive, _ = export_bundle(handle.directory, tmp_path / "bundles")
    loaded, record = load_bundle(archive, tmp_path / "other", promote_after=True)
    assert record["documents_embedded"] == 0
    assert loaded.points() == handle.points()


def test_rebuild_reproduces_vectors_within_tolerance(tmp_path: Path, catalog: Catalog, real_embedder) -> None:
    """Floating-point reproduction is checked with a tolerance, not byte equality."""
    first = build_index(catalog, real_embedder, ChunkingConfig(), tmp_path / "a")
    second = build_index(catalog, real_embedder, ChunkingConfig(), tmp_path / "b")
    assert first.manifest["build_fingerprint"] == second.manifest["build_fingerprint"]
    worst = max(abs(x - y) for p, q in zip(first.points(), second.points()) for x, y in zip(p["vector"], q["vector"]))
    assert worst < 1e-5
