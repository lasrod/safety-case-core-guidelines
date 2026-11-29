"""Hashes shared by the catalogue, the index, and the bundle.

Text files are hashed as UTF-8 with LF line endings, which is what the SCCG
generators write and what Git stores; a Windows checkout may hold the same file
with CRLF, so raw bytes on disk are never hashed. Records are hashed as
canonical JSON.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def canonical_json(data: Any) -> str:
    """Sorted keys, no insignificant whitespace, UTF-8 without escaping."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_hex(text.replace("\r\n", "\n").encode("utf-8"))


def sha256_json(data: Any) -> str:
    return sha256_hex(canonical_json(data).encode("utf-8"))


def read_text_lf(path: Path) -> str:
    """Read a text file with universal newlines, so CRLF becomes LF."""
    with path.open("r", encoding="utf-8", newline=None) as stream:
        return stream.read()


def write_text_lf(path: Path, text: str) -> None:
    """Write text with LF line endings on every platform."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def sha256_file_text(path: Path) -> str:
    return sha256_text(read_text_lf(path))


def sha256_file_bytes(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
