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
