"""Embedding configuration, identity, and embedders.

An embedding configuration names the provider, model, immutable artifact
revision and file checksums, dimensions, distance, normalisation, prefixes, and
input window. Its identity is the hash of that whole configuration. An index
records the identity it was built with, and a query embedder with any other
identity is incompatible, even at the same dimension.

Model files are fetched only by fetch_model(), an explicit step; creating an
embedder never downloads anything.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, Sequence

from .errors import IncompatibleEmbedderError, IntegrityError
from .hashing import sha256_file_bytes, sha256_json

CONFIG_VERSION = "1.0.0"


@dataclass(frozen=True)
class EmbeddingConfig:
    data: dict[str, Any]

    @classmethod
    def load(cls, path: Path | str) -> EmbeddingConfig:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EmbeddingConfig:
        required = ["config_version", "provider", "model_name", "dimensions", "distance", "normalized",
                    "max_input_tokens", "token_counter", "query_prefix", "document_prefix"]
        missing = [key for key in required if key not in data]
        if missing:
            raise IntegrityError(f"embedding configuration lacks {missing!r}")
        if data["config_version"] != CONFIG_VERSION:
            raise IntegrityError(f"embedding config_version {data['config_version']!r} is not {CONFIG_VERSION!r}")
        if data["distance"] != "cosine":
            raise IntegrityError("only cosine distance is supported in the first experiment")
        if data["provider"] == "fastembed":
            artifact = data.get("artifact") or {}
            if not artifact.get("revision") or not artifact.get("files"):
                raise IntegrityError("a fastembed configuration must pin an artifact revision and file checksums")
            if re.fullmatch(r"[0-9a-f]{40}", artifact["revision"]) is None:
                raise IntegrityError("the artifact revision must be an immutable 40-character commit id, not a branch")
        return cls(data)

    @property
    def identity(self) -> str:
        """Hash of the whole configuration; the note is documentation and not part of it."""
        return sha256_json({key: value for key, value in self.data.items() if key != "note"})

    @property
    def provider(self) -> str:
        return self.data["provider"]

    @property
    def dimensions(self) -> int:
        return int(self.data["dimensions"])

    @property
    def max_input_tokens(self) -> int:
        return int(self.data["max_input_tokens"])

    def summary(self) -> dict[str, Any]:
        return {**self.data, "identity": self.identity}


class Embedder(Protocol):
    config: EmbeddingConfig

    @property
    def identity(self) -> str: ...

    def count_tokens(self, text: str) -> int:
        """Tokens of the exact model input, prefixes and special tokens included, untruncated."""

    def document_input(self, text: str) -> str: ...

    def query_input(self, text: str) -> str: ...

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def _check_vector(vector: Sequence[float], config: EmbeddingConfig) -> list[float]:
    values = [float(value) for value in vector]
    if len(values) != config.dimensions:
        raise IntegrityError(f"embedder returned {len(values)} dimensions, the configuration says {config.dimensions}")
    norm = math.sqrt(sum(value * value for value in values))
    if config.data["normalized"] and abs(norm - 1.0) > 1e-3:
        raise IntegrityError(f"embedder returned a vector of norm {norm:.6f}; the configuration says normalised")
    return values


class HashEmbedder:
    """Deterministic feature hashing, for tests. Shares words, so it ranks a little."""

    def __init__(self, config: EmbeddingConfig) -> None:
        if config.provider != "hash":
            raise IntegrityError("HashEmbedder needs a hash configuration")
        self.config = config

    @property
    def identity(self) -> str:
        return self.config.identity

    def count_tokens(self, text: str) -> int:
        return len(text.split()) + 2

    def document_input(self, text: str) -> str:
        return self.config.data["document_prefix"] + text

    def query_input(self, text: str) -> str:
        return self.config.data["query_prefix"] + text

    def _vector(self, text: str) -> list[float]:
        dims = self.config.dimensions
        values = [0.0] * dims
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % dims
            values[index] += 1.0 if digest[4] % 2 else -1.0
        norm = math.sqrt(sum(value * value for value in values))
        if norm == 0.0:
            values[0], norm = 1.0, 1.0
        return [value / norm for value in values]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [_check_vector(self._vector(self.document_input(text)), self.config) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return _check_vector(self._vector(self.query_input(text)), self.config)


def model_cache_dir(home: Path) -> Path:
    """<home>/models/hf, or SCCG_MODEL_CACHE when several work directories share one verified cache."""
    override = os.environ.get("SCCG_MODEL_CACHE")
    return Path(override) if override else home / "models" / "hf"


def fetch_model(config: EmbeddingConfig, home: Path) -> Path:
    """Download the pinned artifact revision and verify every file. The only network step."""
    if config.provider != "fastembed":
        raise IntegrityError(f"provider {config.provider!r} has nothing to fetch")
    from huggingface_hub import snapshot_download

    artifact = config.data["artifact"]
    directory = Path(
        snapshot_download(
            artifact["repo_id"],
            revision=artifact["revision"],
            cache_dir=str(model_cache_dir(home)),
            allow_patterns=sorted(artifact["files"]),
        )
    )
    verify_model_files(config, directory)
    return directory


def local_model_dir(config: EmbeddingConfig, home: Path) -> Path:
    """The verified local snapshot of the pinned revision, without any download."""
    artifact = config.data["artifact"]
    repo_dir = model_cache_dir(home) / ("models--" + artifact["repo_id"].replace("/", "--"))
    directory = repo_dir / "snapshots" / artifact["revision"]
    if not directory.is_dir():
        raise IntegrityError(
            f"the pinned model revision is not in {model_cache_dir(home)}; run "
            "`sccg-retrieval fetch-model` first (model downloads are always explicit)"
        )
    verify_model_files(config, directory)
    return directory


def verify_model_files(config: EmbeddingConfig, directory: Path) -> None:
    for name, expected in sorted(config.data["artifact"]["files"].items()):
        path = directory / name
        if not path.is_file():
            raise IntegrityError(f"pinned model file {name} is missing from {directory}")
        actual = sha256_file_bytes(path)
        if actual != expected:
            raise IntegrityError(f"model file {name} has sha256 {actual}, the configuration pins {expected}")


class FastEmbedEmbedder:
    """FastEmbed over the verified local snapshot of the pinned revision."""

    def __init__(self, config: EmbeddingConfig, home: Path) -> None:
        if config.provider != "fastembed":
            raise IntegrityError("FastEmbedEmbedder needs a fastembed configuration")
        from fastembed import TextEmbedding
        from tokenizers import Tokenizer

        self.config = config
        self.model_dir = local_model_dir(config, home)
        self._model = TextEmbedding(
            model_name=config.data["model_name"],
            specific_model_path=str(self.model_dir),
            cache_dir=str(model_cache_dir(home) / ".fastembed"),
        )
        runtime_tokenizer = self._model.model.tokenizer
        truncation = runtime_tokenizer.truncation or {}
        if truncation.get("max_length") != config.max_input_tokens:
            raise IntegrityError(
                f"the model truncates at {truncation.get('max_length')} tokens; the configuration says "
                f"{config.max_input_tokens}"
            )
        # A copy that never truncates or pads, so a too-long input is measured
        # at its real length instead of silently cut.
        self._counter = Tokenizer.from_str(runtime_tokenizer.to_str())
        self._counter.no_truncation()
        self._counter.no_padding()
        self._lock = threading.Lock()

    @property
    def identity(self) -> str:
        return self.config.identity

    def count_tokens(self, text: str) -> int:
        return len(self._counter.encode(text).ids)

    def document_input(self, text: str) -> str:
        return self.config.data["document_prefix"] + text

    def query_input(self, text: str) -> str:
        return self.config.data["query_prefix"] + text

    def _embed(self, inputs: Sequence[str]) -> list[list[float]]:
        for text in inputs:
            if self.count_tokens(text) > self.config.max_input_tokens:
                raise IntegrityError("an embedding input exceeds the model window and would be truncated")
        with self._lock:
            vectors = list(self._model.embed(list(inputs), batch_size=32))
        return [_check_vector(vector.tolist(), self.config) for vector in vectors]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embed([self.document_input(text) for text in texts])

    def embed_query(self, text: str) -> list[float]:
        return self._embed([self.query_input(text)])[0]


def create_embedder(config: EmbeddingConfig, home: Path) -> Embedder:
    if config.provider == "hash":
        return HashEmbedder(config)
    if config.provider == "fastembed":
        return FastEmbedEmbedder(config, home)
    raise IntegrityError(f"unknown embedding provider {config.provider!r}")


def require_compatible(embedder: Embedder, index_embedding: dict[str, Any]) -> None:
    """Refuse a query embedder whose identity differs from the index's.

    Same dimension is not enough: a different model or prefix maps text to a
    different space.
    """
    if embedder.identity != index_embedding["identity"]:
        raise IncompatibleEmbedderError(
            f"query embedder identity {embedder.identity} does not match the index's "
            f"{index_embedding['identity']} (model {index_embedding.get('model_name')!r}); "
            "a prepared index is never reinterpreted with another embedding configuration"
        )
