"""Prepared indexes: build, validate, export, load, promote.

An index directory holds:

    manifest.json   identity, configuration, counts, and file checksums
    points.jsonl    one point per line: id, payload, precomputed vector
    catalog/        the allowlisted canonical files the index was built from
    qdrant/         Qdrant local-mode storage, populated from points.jsonl

A bundle is the same directory without qdrant/, as a deterministic tar.gz with
a separate .sha256 file. Building from source and loading a bundle both end in
populate_qdrant(points), so the two paths store the same thing; loading never
creates a document embedder.

Identity:

- build_fingerprint: hash of the source (catalogue and file hashes, versions),
  the chunking configuration, the embedding identity, and the formats.
- point id: UUIDv5 of the fingerprint, guideline id, section key, and the
  chunk text's hash. Never the index_id, which would be circular.
- index_id: from the fingerprint and the digests of the catalogue copy and the
  serialized points, so two numerically different builds of the same
  configuration get different ids. Self-referential fields are excluded.
"""
from __future__ import annotations

import gzip
import io
import json
import math
import os
import platform
import shutil
import subprocess
import tarfile
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any, Callable, Iterable

from .catalog import MANIFEST_NAME, Catalog
from .chunking import ChunkingConfig, Chunk, build_chunks, verify_coverage
from .embedding import Embedder, require_compatible
from .errors import IntegrityError
from .hashing import canonical_json, read_text_lf, sha256_file_bytes, sha256_json, sha256_text, write_text_lf
from .versions import INDEX_FORMAT_VERSION, RETRIEVAL_CONTRACT_VERSION

COLLECTION = "sccg_sections"
POINT_NAMESPACE = uuid.UUID("5d0c3c6e-8a43-5b7e-9a0e-3f1c2b7d4e10")
BUNDLE_SUFFIX = ".sccg-bundle.tar.gz"
VECTOR_TOLERANCE = 1e-5
NORM_TOLERANCE = 1e-3
DEPENDENCIES = ("qdrant-client", "fastembed", "onnxruntime", "tokenizers", "numpy", "huggingface-hub")


@dataclass(frozen=True)
class IndexHandle:
    directory: Path
    manifest: dict[str, Any]

    @property
    def index_id(self) -> str:
        return self.manifest["index_id"]

    @classmethod
    def open(cls, directory: Path) -> IndexHandle:
        manifest_path = directory / "manifest.json"
        if not manifest_path.is_file():
            raise IntegrityError(f"{directory} has no manifest.json; it is not a complete index")
        manifest = json.loads(read_text_lf(manifest_path))
        if manifest.get("status") != "complete":
            raise IntegrityError(f"{directory} is not a complete index (status {manifest.get('status')!r})")
        if manifest.get("index_format_version") != INDEX_FORMAT_VERSION:
            raise IntegrityError(
                f"index format {manifest.get('index_format_version')!r} is not {INDEX_FORMAT_VERSION!r}"
            )
        return cls(directory, manifest)

    def catalog(self) -> Catalog:
        catalog = Catalog.load(self.directory / "catalog")
        if catalog.catalog_id != self.manifest["source"]["catalog_id"]:
            raise IntegrityError("the index's catalogue copy is not the catalogue it was built from")
        return catalog

    def points(self) -> list[dict[str, Any]]:
        return read_points(self.directory / "points.jsonl")


# Small helpers


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def dependency_versions() -> dict[str, str]:
    versions = {"python": platform.python_version()}
    for name in DEPENDENCIES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = "not installed"
    return versions


def source_commit(directory: Path) -> dict[str, Any]:
    """The commit the catalogue came from, when it is a Git checkout. Not hashed."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=directory, capture_output=True, text=True,
                                timeout=10, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=directory, capture_output=True,
                               text=True, timeout=10, check=True).stdout.strip()
        return {"commit": commit, "catalog_dir_modified": bool(dirty)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "catalog_dir_modified": None}


def point_id(build_fingerprint: str, chunk: Chunk, text_hash: str) -> str:
    return str(uuid.uuid5(POINT_NAMESPACE, f"{build_fingerprint}|{chunk.guideline_id}|{chunk.section_key}|{text_hash}"))


def points_text(points: Iterable[dict[str, Any]]) -> str:
    return "".join(canonical_json(point) + "\n" for point in points)


def read_points(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in read_text_lf(path).splitlines() if line.strip()]


def _file_entries(directory: Path) -> dict[str, dict[str, Any]]:
    names = ["points.jsonl"] + sorted(f"catalog/{path.name}" for path in (directory / "catalog").iterdir())
    return {
        name: {"sha256": sha256_file_text(directory / name), "bytes": (directory / name).stat().st_size}
        for name in names
    }


def sha256_file_text(path: Path) -> str:
    return sha256_text(read_text_lf(path))


def _catalog_digest(files: dict[str, dict[str, Any]]) -> str:
    return sha256_json({name: entry["sha256"] for name, entry in sorted(files.items()) if name.startswith("catalog/")})


def compute_identity(manifest: dict[str, Any]) -> dict[str, str]:
    """Recompute build_fingerprint, digests, and index_id from a manifest's own content."""
    fingerprint = sha256_json({
        "index_format_version": manifest["index_format_version"],
        "retrieval_contract_version": manifest["contract"]["retrieval_contract_version"],
        "source": {key: manifest["source"][key] for key in
                   ("sccg_version", "schema_version", "catalog_id", "retrieval_format_version", "file_sha256")},
        "chunking": manifest["chunking"],
        "embedding_identity": manifest["embedding"]["identity"],
        "vector": manifest["vector"],
    })
    catalog_digest = _catalog_digest(manifest["files"])
    points_digest = manifest["files"]["points.jsonl"]["sha256"]
    index_digest = sha256_json({"build_fingerprint": fingerprint, "catalog_digest": catalog_digest,
                                "points_digest": points_digest})
    return {
        "build_fingerprint": fingerprint,
        "catalog_digest": catalog_digest,
        "points_digest": points_digest,
        "index_digest": index_digest,
        "index_id": f"sccg-{manifest['source']['sccg_version']}-{index_digest[:16]}",
    }


# Building


def _manifest_base(catalog: Catalog, embedder: Embedder, chunking: ChunkingConfig) -> dict[str, Any]:
    config = embedder.config
    return {
        "index_format_version": INDEX_FORMAT_VERSION,
        "contract": {"retrieval_contract_version": RETRIEVAL_CONTRACT_VERSION},
        "source": {
            "sccg_version": catalog.sccg_version,
            "schema_version": catalog.schema_version,
            "catalog_id": catalog.catalog_id,
            "retrieval_format_version": catalog.retrieval["format_version"],
            "file_sha256": {name: sha256_text(catalog.texts[name]) for name in catalog.source_names()},
        },
        "chunking": chunking.as_dict(config.max_input_tokens),
        "embedding": config.summary(),
        "vector": {
            "dimensions": config.dimensions,
            "distance": "Cosine",
            "normalized": bool(config.data["normalized"]),
            "datatype": "float32",
            "quantization": None,
            # Qdrant local mode always searches by brute force, which is exact.
            "search": "exact",
        },
    }


def _payload(catalog: Catalog, chunk: Chunk, text_hash: str, fingerprint: str,
             chunking: ChunkingConfig, embedding_identity: str) -> dict[str, Any]:
    record = catalog.record(chunk.guideline_id)
    profile_ids = [pid for pid, profile in catalog.profiles.items() if chunk.guideline_id in profile["guideline_ids"]]
    pass_keys = [f"{pid}/{entry['id']}" for pid in profile_ids for entry in catalog.passes(pid)
                 if chunk.guideline_id in entry["guideline_ids"]]
    return {
        "guideline_id": chunk.guideline_id,
        "category": record["category"],
        "title": record["title"],
        "section_id": chunk.section_id,
        "section_kind": chunk.section_kind,
        "chunk_index": chunk.chunk_index,
        "chunk_count": chunk.chunk_count,
        "text": chunk.text,
        "text_sha256": text_hash,
        "token_count": chunk.token_count,
        "record_sha256": catalog.record_sha256(chunk.guideline_id),
        "review_profile_ids": profile_ids,
        "pass_keys": pass_keys,
        "sccg_version": catalog.sccg_version,
        "schema_version": catalog.schema_version,
        "catalog_id": catalog.catalog_id,
        "chunking_policy": chunking.label,
        "embedding_identity": embedding_identity,
        "build_fingerprint": fingerprint,
        "citation_url": catalog.citation_url(chunk.guideline_id),
    }


def build_index(
    catalog: Catalog,
    embedder: Embedder,
    chunking: ChunkingConfig,
    home: Path,
    *,
    promote_after: bool = False,
    vector_hook: Callable[[list[list[float]]], list[list[float]]] | None = None,
) -> IndexHandle:
    """Build into a staging directory, validate, then move into place.

    vector_hook exists for tests that need two numerically different builds of
    one configuration.
    """
    timings: dict[str, float] = {}
    started = time.perf_counter()
    count = lambda text: embedder.count_tokens(embedder.document_input(text))  # noqa: E731
    chunks = build_chunks(catalog, chunking, count, embedder.config.max_input_tokens)
    timings["chunking_seconds"] = round(time.perf_counter() - started, 3)

    manifest = _manifest_base(catalog, embedder, chunking)
    fingerprint = compute_identity({**manifest, "files": {"points.jsonl": {"sha256": ""}}})["build_fingerprint"]

    started = time.perf_counter()
    vectors = embedder.embed_documents([chunk.text for chunk in chunks])
    timings["embedding_seconds"] = round(time.perf_counter() - started, 3)
    if vector_hook is not None:
        vectors = vector_hook(vectors)

    points = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        text_hash = sha256_text(chunk.text)
        points.append({
            "id": point_id(fingerprint, chunk, text_hash),
            "payload": _payload(catalog, chunk, text_hash, fingerprint, chunking, embedder.identity),
            "vector": [float(value) for value in vector],
        })

    staging = home / "staging" / f"build-{fingerprint[:12]}-{uuid.uuid4().hex[:8]}"
    staging.mkdir(parents=True)
    try:
        for name in catalog.source_names():
            write_text_lf(staging / "catalog" / name, catalog.texts[name])
        write_text_lf(staging / "points.jsonl", points_text(points))
        manifest["files"] = _file_entries(staging)
        identity = compute_identity(manifest)
        assert identity["build_fingerprint"] == fingerprint
        guideline_ids = {point["payload"]["guideline_id"] for point in points}
        manifest.update({
            "index_id": identity["index_id"],
            "build_fingerprint": fingerprint,
            "digests": {key: identity[key] for key in ("catalog_digest", "points_digest", "index_digest")},
            "counts": {
                "points": len(points),
                "guidelines": len(guideline_ids),
                "sections": len({(p["payload"]["guideline_id"], p["payload"]["section_id"]) for p in points}),
                "max_input_tokens_observed": max(point["payload"]["token_count"] for point in points),
            },
            "qdrant": {"mode": "local", "collection": COLLECTION},
            "dependencies": dependency_versions(),
            "provenance": {"built_at": _now(), "source_commit": source_commit(catalog.directory),
                           "built_from": "source", "timings": timings},
            "status": "complete",
        })
        write_text_lf(staging / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        populate_qdrant(staging, manifest, points)
        report = validate_index(staging, embedder=embedder)
        if not report["ok"]:
            raise IntegrityError("the new index failed validation: " + json.dumps(report["failures"]))
        return _install(staging, home, manifest, promote_after)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _install(staging: Path, home: Path, manifest: dict[str, Any], promote_after: bool) -> IndexHandle:
    target = home / "indexes" / manifest["index_id"]
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        existing = IndexHandle.open(target)
        if existing.manifest["digests"] != manifest["digests"]:
            raise IntegrityError(f"{target} exists with different content under the same index_id")
        shutil.rmtree(staging, ignore_errors=True)
    else:
        os.replace(staging, target)
    if promote_after:
        promote(home, manifest["index_id"])
    return IndexHandle.open(target)


def populate_qdrant(directory: Path, manifest: dict[str, Any], points: list[dict[str, Any]]) -> None:
    """Store precomputed vectors and payloads. Never embeds anything."""
    from qdrant_client import QdrantClient, models

    storage = directory / "qdrant"
    if storage.exists():
        shutil.rmtree(storage)
    client = QdrantClient(path=str(storage))
    try:
        client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(size=manifest["vector"]["dimensions"], distance=models.Distance.COSINE),
        )
        for start in range(0, len(points), 256):
            batch = points[start:start + 256]
            client.upsert(
                COLLECTION,
                points=[models.PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"]) for p in batch],
                wait=True,
            )
    finally:
        client.close()


def open_client(directory: Path):
    from qdrant_client import QdrantClient

    return QdrantClient(path=str(directory / "qdrant"))


# Validation


def validate_index(directory: Path, embedder: Embedder | None = None, check_qdrant: bool = True) -> dict[str, Any]:
    """Check an index against its own manifest, catalogue, and storage.

    Returns a report; ok is False when any check failed. With an embedder, also
    checks compatibility, re-measures every input's tokens, and runs smoke
    queries; without one, nothing is embedded.
    """
    checks: list[dict[str, Any]] = []

    def check(name: str, ok: bool, detail: Any = None) -> bool:
        checks.append({"name": name, "ok": bool(ok), **({"detail": detail} if detail is not None else {})})
        return bool(ok)

    def report() -> dict[str, Any]:
        failures = [entry for entry in checks if not entry["ok"]]
        return {"directory": str(directory), "index_id": manifest.get("index_id") if manifest else None,
                "ok": not failures, "checks": checks, "failures": failures}

    manifest: dict[str, Any] | None = None
    try:
        handle = IndexHandle.open(directory)
        manifest = handle.manifest
        check("manifest_complete", True)
    except IntegrityError as error:
        check("manifest_complete", False, str(error))
        return report()

    listed = manifest["files"]
    actual_names = {"points.jsonl"} | {f"catalog/{path.name}" for path in (directory / "catalog").glob("*")}
    check("no_unlisted_files", actual_names == set(listed), sorted(actual_names ^ set(listed)) or None)
    mismatched = [name for name, entry in listed.items()
                  if not (directory / name).is_file() or sha256_file_text(directory / name) != entry["sha256"]]
    if not check("files_match_checksums", not mismatched, mismatched or None):
        return report()

    identity = compute_identity(manifest)
    check("identity_recomputes", identity["index_id"] == manifest["index_id"]
          and identity["build_fingerprint"] == manifest["build_fingerprint"],
          None if identity["index_id"] == manifest["index_id"] else identity)

    try:
        catalog = handle.catalog()
        check("catalog_verifies", True)
    except IntegrityError as error:
        check("catalog_verifies", False, str(error))
        return report()
    check("catalog_matches_manifest", {name: sha256_text(catalog.texts[name]) for name in catalog.source_names()}
          == manifest["source"]["file_sha256"])

    points = handle.points()
    fingerprint = manifest["build_fingerprint"]
    dims = manifest["vector"]["dimensions"]
    problems: list[str] = []
    seen_ids: set[str] = set()
    for point in points:
        payload = point["payload"]
        gid = payload["guideline_id"]
        if point["id"] in seen_ids:
            problems.append(f"duplicate point id {point['id']}")
        seen_ids.add(point["id"])
        if sha256_text(payload["text"]) != payload["text_sha256"]:
            problems.append(f"{gid} {payload['section_id']}: text hash mismatch")
        expected_id = str(uuid.uuid5(POINT_NAMESPACE, f"{fingerprint}|{gid}|{payload['section_id']}#"
                                                      f"{payload['chunk_index']}|{payload['text_sha256']}"))
        if point["id"] != expected_id:
            problems.append(f"{gid} {payload['section_id']}: point id does not recompute")
        if not catalog.is_active(gid):
            problems.append(f"point for {gid}, which is not an active guideline")
            continue
        if payload["record_sha256"] != catalog.record_sha256(gid):
            problems.append(f"{gid}: payload record hash is not the pinned record's")
        for key, value in (("sccg_version", catalog.sccg_version), ("schema_version", catalog.schema_version),
                           ("catalog_id", catalog.catalog_id), ("build_fingerprint", fingerprint),
                           ("embedding_identity", manifest["embedding"]["identity"])):
            if payload[key] != value:
                problems.append(f"{gid}: payload {key} {payload[key]!r} != {value!r}")
        if len(point["vector"]) != dims:
            problems.append(f"{gid}: vector has {len(point['vector'])} dimensions, not {dims}")
        norm = math.sqrt(sum(value * value for value in point["vector"]))
        if manifest["vector"]["normalized"] and abs(norm - 1.0) > NORM_TOLERANCE:
            problems.append(f"{gid}: vector norm {norm:.6f}")
        if payload["token_count"] > manifest["chunking"]["max_input_tokens"]:
            problems.append(f"{gid} {payload['section_id']}: {payload['token_count']} tokens exceeds the window")
    check("points_well_formed", not problems, problems[:20] or None)
    check("point_count", len(points) == manifest["counts"]["points"], len(points))
    indexed = {point["payload"]["guideline_id"] for point in points}
    check("every_active_guideline_indexed", indexed == set(catalog.active_ids),
          sorted(set(catalog.active_ids) ^ indexed) or None)

    chunks = [Chunk(p["payload"]["guideline_id"], p["payload"]["section_id"], p["payload"]["section_kind"],
                    p["payload"]["chunk_index"], p["payload"]["chunk_count"], p["payload"]["text"],
                    p["payload"]["token_count"]) for p in points]
    coverage = verify_coverage(catalog, chunks, manifest["chunking"]["policy"])
    check("source_fields_represented", not coverage, coverage[:20] or None)

    if embedder is not None:
        try:
            require_compatible(embedder, manifest["embedding"])
            check("embedder_compatible", True)
        except IntegrityError as error:
            check("embedder_compatible", False, str(error))
            return report()
        recount = [f"{chunk.guideline_id} {chunk.section_key}" for chunk in chunks
                   if embedder.count_tokens(embedder.document_input(chunk.text)) != chunk.token_count]
        check("token_counts_reproduce", not recount, recount[:20] or None)

    if check_qdrant:
        _validate_storage(directory, manifest, catalog, points, embedder, check)
    return report()


def _validate_storage(directory: Path, manifest: dict[str, Any], catalog: Catalog, points: list[dict[str, Any]],
                      embedder: Embedder | None, check: Callable[..., bool]) -> None:
    from qdrant_client import models

    if not (directory / "qdrant").is_dir():
        check("qdrant_present", False, "no qdrant/ storage")
        return
    client = open_client(directory)
    try:
        info = client.get_collection(COLLECTION)
        params = info.config.params.vectors
        check("qdrant_vector_config", params.size == manifest["vector"]["dimensions"]
              and params.distance == models.Distance.COSINE, {"size": params.size, "distance": str(params.distance)})
        stored = client.count(COLLECTION, exact=True).count
        check("qdrant_point_count", stored == len(points), stored)
        by_id = {point["id"]: point for point in points}
        retrieved = client.retrieve(COLLECTION, ids=list(by_id), with_payload=True, with_vectors=True)
        drift = []
        for record in retrieved:
            expected = by_id[str(record.id)]
            if record.payload != expected["payload"]:
                drift.append(f"{record.id}: payload differs")
            elif max(abs(a - b) for a, b in zip(record.vector, expected["vector"])) > VECTOR_TOLERANCE:
                drift.append(f"{record.id}: vector differs beyond {VECTOR_TOLERANCE}")
        check("qdrant_matches_points", len(retrieved) == len(points) and not drift, drift[:10] or None)
        filter_problems = []
        for profile_id in catalog.profiles:
            for entry in catalog.passes(profile_id) or [{"id": None, "guideline_ids": catalog.profiles[profile_id]["guideline_ids"]}]:
                allowed = set(entry["guideline_ids"])
                found, _ = client.scroll(
                    COLLECTION,
                    scroll_filter=models.Filter(must=[models.FieldCondition(
                        key="guideline_id", match=models.MatchAny(any=sorted(allowed)))]),
                    limit=10_000, with_payload=["guideline_id"],
                )
                expected_count = sum(1 for p in points if p["payload"]["guideline_id"] in allowed)
                outside = {r.payload["guideline_id"] for r in found} - allowed
                if outside or len(found) != expected_count:
                    filter_problems.append(f"{profile_id}/{entry['id']}: {len(found)} of {expected_count}, outside {sorted(outside)}")
        check("qdrant_filter_enforced", not filter_problems, filter_problems or None)
        if embedder is not None:
            # Each criterion input, embedded again, must come back first: that
            # holds only when vectors, ids, and texts are aligned.
            misses = []
            for point in points:
                payload = point["payload"]
                if payload["section_id"] != "criterion" and payload["section_id"] != "record":
                    continue
                if payload["chunk_index"] != 0:
                    continue
                vector = embedder.embed_documents([payload["text"]])[0]
                top = client.query_points(COLLECTION, query=vector, limit=1, with_payload=["guideline_id"]).points
                if not top or top[0].payload["guideline_id"] != payload["guideline_id"]:
                    misses.append(payload["guideline_id"])
            check("smoke_self_retrieval", not misses, misses or None)
    finally:
        client.close()


# Bundles


def _tar_add(archive: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mtime = 0
    info.mode = 0o644
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    archive.addfile(info, io.BytesIO(data))


def export_bundle(directory: Path, out_dir: Path) -> tuple[Path, str]:
    """A deterministic tar.gz of manifest, points, and catalogue, and its sha256."""
    report = validate_index(directory, check_qdrant=False)
    if not report["ok"]:
        raise IntegrityError("refusing to export an index that fails validation: " + json.dumps(report["failures"]))
    handle = IndexHandle.open(directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f"{handle.index_id}{BUNDLE_SUFFIX}"
    names = ["manifest.json", "points.jsonl"] + sorted(f"catalog/{p.name}" for p in (directory / "catalog").iterdir())
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for name in names:
                _tar_add(archive, name, read_text_lf(directory / name).encode("utf-8"))
    archive_path.write_bytes(raw.getvalue())
    digest = sha256_file_bytes(archive_path)
    (out_dir / f"{archive_path.name}.sha256").write_text(f"{digest}  {archive_path.name}\n", encoding="utf-8")
    return archive_path, digest


def _bundle_members_allowed(names: list[str]) -> bool:
    allowed_catalog = {MANIFEST_NAME, "sccg.rules.jsonl", "review_profiles.json", "data_packages.json", "prechecks.json"}
    for name in names:
        if name in ("manifest.json", "points.jsonl"):
            continue
        if name.startswith("catalog/") and name.count("/") == 1 and name.split("/", 1)[1] in allowed_catalog:
            continue
        return False
    return True


def load_bundle(
    archive_path: Path,
    home: Path,
    *,
    expected_sha256: str | None = None,
    allow_unverified_archive: bool = False,
    promote_after: bool = False,
) -> tuple[IndexHandle, dict[str, Any]]:
    """Verify and install a prepared bundle without embedding any document.

    The archive checksum is taken from expected_sha256 or the .sha256 file next
    to the archive; without either, loading needs allow_unverified_archive.
    """
    started = time.perf_counter()
    digest = sha256_file_bytes(archive_path)
    sidecar = archive_path.with_name(archive_path.name + ".sha256")
    if expected_sha256 is None and sidecar.is_file():
        expected_sha256 = sidecar.read_text(encoding="utf-8").split()[0]
    if expected_sha256 is None and not allow_unverified_archive:
        raise IntegrityError(f"no checksum for {archive_path.name}; pass --sha256 or keep its .sha256 file beside it")
    if expected_sha256 is not None and digest != expected_sha256:
        raise IntegrityError(f"{archive_path.name} has sha256 {digest}, expected {expected_sha256}")

    staging = home / "staging" / f"load-{uuid.uuid4().hex[:12]}"
    staging.mkdir(parents=True)
    try:
        with tarfile.open(archive_path, mode="r:gz") as archive:
            members = archive.getmembers()
            names = [member.name for member in members]
            if len(set(names)) != len(names) or not _bundle_members_allowed(names):
                raise IntegrityError(f"bundle holds unexpected members: {sorted(names)}")
            for member in members:
                if not member.isfile():
                    raise IntegrityError(f"bundle member {member.name} is not a regular file")
                data = archive.extractfile(member).read()  # type: ignore[union-attr]
                target = staging / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        file_report = validate_index(staging, check_qdrant=False)
        if not file_report["ok"]:
            raise IntegrityError("bundle fails validation: " + json.dumps(file_report["failures"]))
        handle = IndexHandle.open(staging)
        populate_qdrant(staging, handle.manifest, handle.points())
        report = validate_index(staging)
        if not report["ok"]:
            raise IntegrityError("loaded bundle fails storage validation: " + json.dumps(report["failures"]))
        load_record = {
            "index_id": handle.index_id,
            "loaded_at": _now(),
            "archive": archive_path.name,
            "archive_sha256": digest,
            "archive_checksum_verified": expected_sha256 is not None,
            "documents_embedded": 0,
            "load_seconds": round(time.perf_counter() - started, 3),
            "dependencies": dependency_versions(),
        }
        write_text_lf(staging / "load.json", json.dumps(load_record, indent=2, sort_keys=True) + "\n")
        installed = _install(staging, home, handle.manifest, promote_after)
        return installed, load_record
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


# Promotion and resolution


def pointer_path(home: Path) -> Path:
    return home / "current.json"


def promote(home: Path, index_id: str) -> dict[str, Any]:
    """Point current.json at a validated index, atomically. The previous index is kept."""
    directory = home / "indexes" / index_id
    report = validate_index(directory, check_qdrant=True)
    if not report["ok"]:
        raise IntegrityError(f"refusing to promote {index_id}: " + json.dumps(report["failures"]))
    previous = None
    if pointer_path(home).is_file():
        previous = json.loads(pointer_path(home).read_text(encoding="utf-8")).get("index_id")
    pointer = {"index_id": index_id, "promoted_at": _now(), "previous_index_id": previous}
    temporary = home / f"current.json.{uuid.uuid4().hex[:8]}.tmp"
    temporary.write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, pointer_path(home))
    return pointer


def resolve_index(home: Path, ref: str = "current") -> Path:
    """An index directory from 'current', an index_id, or a directory path."""
    if ref == "current":
        if not pointer_path(home).is_file():
            raise IntegrityError(f"no index has been promoted in {home}; build or load one with --promote")
        ref = json.loads(pointer_path(home).read_text(encoding="utf-8"))["index_id"]
    candidate = Path(ref)
    if (candidate / "manifest.json").is_file():
        return candidate
    directory = home / "indexes" / ref
    if not (directory / "manifest.json").is_file():
        raise IntegrityError(f"index {ref!r} is not installed in {home}")
    return directory


def list_indexes(home: Path) -> list[dict[str, Any]]:
    current = None
    if pointer_path(home).is_file():
        current = json.loads(pointer_path(home).read_text(encoding="utf-8")).get("index_id")
    result = []
    for directory in sorted((home / "indexes").glob("*")) if (home / "indexes").is_dir() else []:
        try:
            manifest = IndexHandle.open(directory).manifest
        except IntegrityError:
            continue
        result.append({
            "index_id": manifest["index_id"],
            "current": manifest["index_id"] == current,
            "sccg_version": manifest["source"]["sccg_version"],
            "model_name": manifest["embedding"]["model_name"],
            "chunking": manifest["chunking"]["policy"],
            "points": manifest["counts"]["points"],
            "installed_from": "bundle" if (directory / "load.json").is_file() else "source build",
        })
    return result
