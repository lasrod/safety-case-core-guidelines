"""Prepared indexes: identity, validation, bundles without re-embedding, promotion."""
from __future__ import annotations

import io
import json
import shutil
import tarfile
from pathlib import Path

import pytest

from sccg_retrieval import embedding as embedding_module
from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig
from sccg_retrieval.embedding import EmbeddingConfig, HashEmbedder, require_compatible
from sccg_retrieval.errors import IncompatibleEmbedderError, IntegrityError
from sccg_retrieval.index import (
    IndexHandle,
    build_index,
    export_bundle,
    list_indexes,
    load_bundle,
    promote,
    resolve_index,
    validate_index,
)

CONFIGS = Path(__file__).resolve().parents[1] / "configs" / "embedding"


@pytest.fixture(scope="session")
def hash_config() -> EmbeddingConfig:
    return EmbeddingConfig.load(CONFIGS / "hash-test.json")


@pytest.fixture(scope="session")
def built(tmp_path_factory: pytest.TempPathFactory, catalog: Catalog, hash_config: EmbeddingConfig) -> IndexHandle:
    home = tmp_path_factory.mktemp("home")
    return build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), home, promote_after=True)


def test_build_validates_and_covers_every_guideline(built: IndexHandle, catalog: Catalog, hash_config) -> None:
    report = validate_index(built.directory, embedder=HashEmbedder(hash_config))
    assert report["ok"], report["failures"]
    names = {check["name"] for check in report["checks"]}
    assert {"smoke_self_retrieval", "qdrant_filter_enforced", "source_fields_represented",
            "token_counts_reproduce", "embedder_compatible"} <= names
    assert built.manifest["counts"]["guidelines"] == len(catalog.active_ids)
    assert built.manifest["vector"]["quantization"] is None
    assert built.index_id.startswith(f"sccg-{catalog.sccg_version}-")


def test_identical_builds_share_an_index_id(tmp_path: Path, built: IndexHandle, catalog: Catalog, hash_config) -> None:
    again = build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), tmp_path)
    assert again.index_id == built.index_id
    assert again.manifest["build_fingerprint"] == built.manifest["build_fingerprint"]


def test_different_vectors_give_a_different_index_id(tmp_path: Path, built: IndexHandle, catalog, hash_config) -> None:
    def nudge(vectors):
        vectors[0] = list(vectors[0])
        vectors[0][0] += 1e-4
        norm = sum(v * v for v in vectors[0]) ** 0.5
        vectors[0] = [v / norm for v in vectors[0]]
        return vectors

    other = build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), tmp_path, vector_hook=nudge)
    assert other.manifest["build_fingerprint"] == built.manifest["build_fingerprint"]
    assert other.index_id != built.index_id


def test_other_chunking_changes_the_fingerprint(tmp_path: Path, built: IndexHandle, catalog, hash_config) -> None:
    other = build_index(catalog, HashEmbedder(hash_config), ChunkingConfig("sccg-record-windows"), tmp_path)
    assert other.manifest["build_fingerprint"] != built.manifest["build_fingerprint"]


def test_partial_build_is_not_an_index(tmp_path: Path, built: IndexHandle) -> None:
    partial = tmp_path / "partial"
    shutil.copytree(built.directory, partial)
    (partial / "manifest.json").unlink()
    report = validate_index(partial)
    assert not report["ok"] and report["failures"][0]["name"] == "manifest_complete"


def test_tampered_points_fail_validation(tmp_path: Path, built: IndexHandle) -> None:
    copy = tmp_path / "copy"
    shutil.copytree(built.directory, copy)
    points = copy / "points.jsonl"
    points.write_text(points.read_text(encoding="utf-8").replace("Criterion", "Kriterion", 1), encoding="utf-8")
    report = validate_index(copy)
    assert not report["ok"]
    assert report["failures"][0]["name"] == "files_match_checksums"


def test_stale_manifest_fails_identity(tmp_path: Path, built: IndexHandle) -> None:
    copy = tmp_path / "copy"
    shutil.copytree(built.directory, copy)
    manifest = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
    manifest["chunking"]["overlap_units"] = 2
    (copy / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    report = validate_index(copy)
    assert {failure["name"] for failure in report["failures"]} >= {"identity_recomputes"}


def test_bundle_round_trip_embeds_nothing(tmp_path: Path, built: IndexHandle, monkeypatch) -> None:
    archive, digest = export_bundle(built.directory, tmp_path / "bundles")
    again, digest_again = export_bundle(built.directory, tmp_path / "bundles-again")
    assert digest == digest_again and archive.read_bytes() == again.read_bytes(), "bundles are deterministic"

    def forbidden(*args, **kwargs):
        raise AssertionError("loading a bundle must not create an embedder")

    monkeypatch.setattr(embedding_module, "create_embedder", forbidden)
    monkeypatch.setattr(HashEmbedder, "__init__", forbidden)
    monkeypatch.setattr(HashEmbedder, "embed_documents", forbidden)
    home = tmp_path / "second-environment"
    handle, record = load_bundle(archive, home, promote_after=True)
    assert record["documents_embedded"] == 0 and record["archive_checksum_verified"]
    assert handle.index_id == built.index_id
    assert handle.points() == built.points()
    assert handle.catalog().records == built.catalog().records
    assert resolve_index(home) == handle.directory
    assert validate_index(handle.directory)["ok"]


def test_bundle_checksums_are_enforced(tmp_path: Path, built: IndexHandle) -> None:
    archive, _ = export_bundle(built.directory, tmp_path / "bundles")
    with pytest.raises(IntegrityError, match="expected"):
        load_bundle(archive, tmp_path / "h1", expected_sha256="0" * 64)
    (archive.parent / (archive.name + ".sha256")).unlink()
    with pytest.raises(IntegrityError, match="no checksum"):
        load_bundle(archive, tmp_path / "h2")
    handle, record = load_bundle(archive, tmp_path / "h3", allow_unverified_archive=True)
    assert record["archive_checksum_verified"] is False and handle.index_id == built.index_id


def _rewrite_bundle(archive: Path, target: Path, edit) -> Path:
    with tarfile.open(archive, "r:gz") as source:
        members = {m.name: source.extractfile(m).read() for m in source.getmembers()}
    members = edit(members)
    with tarfile.open(target, "w:gz") as out:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            out.addfile(info, io.BytesIO(data))
    return target


def test_bundle_with_foreign_member_is_refused(tmp_path: Path, built: IndexHandle) -> None:
    archive, _ = export_bundle(built.directory, tmp_path / "bundles")
    hostile = _rewrite_bundle(archive, tmp_path / "hostile.tar.gz",
                              lambda m: {**m, "../escape.txt": b"x"})
    with pytest.raises(IntegrityError, match="unexpected members"):
        load_bundle(hostile, tmp_path / "home", allow_unverified_archive=True)
    labelled = _rewrite_bundle(archive, tmp_path / "labels.tar.gz",
                               lambda m: {**m, "catalog/eval_labels.jsonl": b"{}"})
    with pytest.raises(IntegrityError, match="unexpected members"):
        load_bundle(labelled, tmp_path / "home2", allow_unverified_archive=True)


def test_bundle_with_altered_vectors_is_refused(tmp_path: Path, built: IndexHandle) -> None:
    archive, _ = export_bundle(built.directory, tmp_path / "bundles")

    def alter(members):
        lines = members["points.jsonl"].decode().splitlines()
        point = json.loads(lines[0])
        point["vector"][0] = -point["vector"][0]
        lines[0] = json.dumps(point)
        return {**members, "points.jsonl": ("\n".join(lines) + "\n").encode()}

    altered = _rewrite_bundle(archive, tmp_path / "altered.tar.gz", alter)
    with pytest.raises(IntegrityError, match="fails validation"):
        load_bundle(altered, tmp_path / "home", allow_unverified_archive=True)


def test_same_dimension_different_identity_is_incompatible(built: IndexHandle, hash_config) -> None:
    other = EmbeddingConfig.from_dict({**hash_config.data, "query_prefix": "query: "})
    assert other.dimensions == hash_config.dimensions
    with pytest.raises(IncompatibleEmbedderError):
        require_compatible(HashEmbedder(other), built.manifest["embedding"])
    report = validate_index(built.directory, embedder=HashEmbedder(other))
    assert any(f["name"] == "embedder_compatible" for f in report["failures"])


def test_promotion_keeps_the_previous_index(tmp_path: Path, catalog: Catalog, hash_config) -> None:
    first = build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), tmp_path, promote_after=True)
    second = build_index(catalog, HashEmbedder(hash_config), ChunkingConfig("sccg-record-windows"), tmp_path,
                         promote_after=True)
    pointer = json.loads((tmp_path / "current.json").read_text(encoding="utf-8"))
    assert pointer["index_id"] == second.index_id and pointer["previous_index_id"] == first.index_id
    assert first.directory.is_dir(), "the previous index is retained for reviews pinned to it"
    assert {entry["index_id"] for entry in list_indexes(tmp_path)} == {first.index_id, second.index_id}
    promote(tmp_path, first.index_id)
    assert resolve_index(tmp_path) == first.directory
    assert not list((tmp_path / "staging").glob("*"))


def test_unpromoted_home_has_no_current(tmp_path: Path) -> None:
    with pytest.raises(IntegrityError, match="no index has been promoted"):
        resolve_index(tmp_path)


def test_fastembed_config_must_pin_an_immutable_revision(hash_config) -> None:
    data = json.loads((CONFIGS / "fastembed-all-minilm-l6-v2.json").read_text(encoding="utf-8"))
    data["artifact"]["revision"] = "main"
    with pytest.raises(IntegrityError, match="immutable"):
        EmbeddingConfig.from_dict(data)
