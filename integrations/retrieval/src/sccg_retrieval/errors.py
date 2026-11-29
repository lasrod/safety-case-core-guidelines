"""Explicit outcomes.

A tool call that cannot be answered returns a structured error with one of the
codes published in schemas/retrieval_response.schema.json. Integrity problems
with an index or catalogue raise, because a service must not start on them.
"""
from __future__ import annotations

from typing import Any

ERROR_CODES = (
    "invalid_request",
    "index_mismatch",
    "version_mismatch",
    "unknown_profile",
    "unknown_pass",
    "unknown_element",
    "ambiguous_profile_request",
    "retrieval_failed",
    "review_budget_exhausted",
)


class RetrievalError(Exception):
    """A request the service refuses, reported to the caller as an error response."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        if code not in ERROR_CODES:
            raise ValueError(f"unknown error code {code!r}")
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def as_dict(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.details:
            error["details"] = self.details
        return error


class IntegrityError(Exception):
    """A catalogue, index, or bundle does not match its own manifest."""


class IncompatibleEmbedderError(IntegrityError):
    """The query embedder's identity differs from the one the index was built with."""


class IndexBuildError(Exception):
    """An index could not be built without breaking a guarantee, such as no truncation."""
