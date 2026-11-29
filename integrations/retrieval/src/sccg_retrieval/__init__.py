"""Experimental, opt-in guideline retrieval for the Safety Case Core Guidelines.

Search selects candidate guidelines; the text returned is always the canonical
record from the pinned catalogue, whole. See docs/retrieval.md and
docs/adr/0001-guideline-retrieval.md in the SCCG repository.
"""
from __future__ import annotations

from .versions import (
    EVAL_FORMAT_VERSION,
    INDEX_FORMAT_VERSION,
    RETRIEVAL_CONTRACT_VERSION,
    SUPPORTED_RETRIEVAL_FORMAT_VERSIONS,
)

__all__ = [
    "EVAL_FORMAT_VERSION",
    "INDEX_FORMAT_VERSION",
    "RETRIEVAL_CONTRACT_VERSION",
    "SUPPORTED_RETRIEVAL_FORMAT_VERSIONS",
]
