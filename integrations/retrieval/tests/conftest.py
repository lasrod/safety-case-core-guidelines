from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from sccg_retrieval.catalog import Catalog

REPO_ROOT = Path(__file__).resolve().parents[3]
DIST = REPO_ROOT / "dist"
SCHEMAS = REPO_ROOT / "schemas"
EVALS = REPO_ROOT / "evals" / "retrieval"


@pytest.fixture(scope="session")
def dist_dir() -> Path:
    assert (DIST / "retrieval_manifest.json").is_file(), "run python scripts/build_dist.py first"
    return DIST


@pytest.fixture(scope="session")
def catalog(dist_dir: Path) -> Catalog:
    return Catalog.load(dist_dir)


@pytest.fixture()
def catalog_copy(tmp_path: Path, catalog: Catalog) -> Path:
    """A writable copy of exactly the catalogue files."""
    target = tmp_path / "catalog"
    target.mkdir()
    for name in catalog.source_names():
        shutil.copyfile(catalog.directory / name, target / name)
    return target


@pytest.fixture(scope="session")
def rule_rows(dist_dir: Path) -> dict[str, dict]:
    rows = {}
    with (dist_dir / "sccg.rules.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line)
                rows[row["id"]] = row
    return rows


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


CONFIGS = Path(__file__).resolve().parents[1] / "configs"


@pytest.fixture(scope="session")
def hash_config():
    from sccg_retrieval.embedding import EmbeddingConfig

    return EmbeddingConfig.load(CONFIGS / "embedding" / "hash-test.json")


@pytest.fixture(scope="session")
def hash_home(tmp_path_factory: pytest.TempPathFactory, catalog: Catalog, hash_config) -> Path:
    """A work directory with one promoted index built with the test embedder."""
    from sccg_retrieval.chunking import ChunkingConfig
    from sccg_retrieval.embedding import HashEmbedder
    from sccg_retrieval.index import build_index

    home = tmp_path_factory.mktemp("hash-home")
    build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), home, promote_after=True)
    return home


def open_service(home: Path, hash_config, **overrides):
    from sccg_retrieval.embedding import HashEmbedder
    from sccg_retrieval.search import SearchConfig
    from sccg_retrieval.service import DEFAULT_SEARCH_CONFIG, RetrievalService

    config = SearchConfig.load(DEFAULT_SEARCH_CONFIG).with_overrides(**overrides)
    return RetrievalService.open(home, config=config, embedder=HashEmbedder(hash_config))


@pytest.fixture(scope="session")
def service(hash_home: Path, hash_config):
    svc = open_service(hash_home, hash_config)
    yield svc
    svc.close()
