"""Ranking guidelines for a query, inside a scope.

A guideline is one result however many of its sections match. Section hits are
grouped by guideline, and a guideline's score is its best section's score
(max_section_score). Candidates are fetched in growing batches until the
requested number of distinct guidelines is reached or every eligible section
has been seen, so several sections of one guideline cannot crowd the others
out. Scope is enforced twice: as a Qdrant payload filter, and again on every
hit against the pinned catalogue.

Scores are ranking signals, not probabilities that a guideline applies.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, Sequence

from .errors import IntegrityError

SCORE_KIND = "cosine_max_section"


@dataclass(frozen=True)
class SearchConfig:
    data: dict[str, Any]

    @classmethod
    def load(cls, path: Path | str) -> SearchConfig:
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def __getattr__(self, name: str) -> Any:
        try:
            return self.data[name]
        except KeyError as error:
            raise AttributeError(name) from error

    def with_overrides(self, **overrides: Any) -> SearchConfig:
        return SearchConfig({**self.data, **overrides})


@dataclass
class GuidelineHit:
    guideline_id: str
    score: float
    sections: list[tuple[str, int, float]] = field(default_factory=list)


@dataclass
class RankResult:
    hits: list[GuidelineHit]
    eligible_guideline_count: int
    embed_ms: float
    lookup_ms: float
    candidates_examined: int


class Ranker(Protocol):
    score_kind: str

    def rank(self, query: str, eligible_ids: Sequence[str], limit: int) -> RankResult: ...


def group_hits(
    section_hits: list[tuple[str, str, int, float]],
    order: dict[str, int],
    limit: int,
    sections_reported: int,
) -> list[GuidelineHit]:
    """(guideline_id, section_id, chunk_index, score) hits to distinct guidelines.

    Ties are broken by catalogue order, so results are deterministic.
    """
    grouped: dict[str, GuidelineHit] = {}
    for guideline_id, section_id, chunk_index, score in section_hits:
        hit = grouped.setdefault(guideline_id, GuidelineHit(guideline_id, score))
        hit.score = max(hit.score, score)
        hit.sections.append((section_id, chunk_index, score))
    ranked = sorted(grouped.values(), key=lambda hit: (-hit.score, order.get(hit.guideline_id, 1 << 30)))
    for hit in ranked:
        hit.sections.sort(key=lambda item: -item[2])
        del hit.sections[sections_reported:]
    return ranked[:limit]


class DenseRanker:
    """Exact cosine search over the index's section vectors."""

    score_kind = SCORE_KIND

    def __init__(self, client: Any, collection: str, embedder: Any, points: list[dict[str, Any]],
                 order: dict[str, int], config: SearchConfig) -> None:
        self._client = client
        self._collection = collection
        self._embedder = embedder
        self._order = order
        self._config = config
        self._points_per_guideline: dict[str, int] = {}
        for point in points:
            gid = point["payload"]["guideline_id"]
            self._points_per_guideline[gid] = self._points_per_guideline.get(gid, 0) + 1

    def rank(self, query: str, eligible_ids: Sequence[str], limit: int) -> RankResult:
        from qdrant_client import models

        eligible = set(eligible_ids)
        started = time.perf_counter()
        vector = self._embedder.embed_query(query)
        embed_ms = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        total = sum(self._points_per_guideline.get(gid, 0) for gid in eligible)
        if total == 0:
            return RankResult([], 0, embed_ms, 0.0, 0)
        query_filter = models.Filter(must=[models.FieldCondition(
            key="guideline_id", match=models.MatchAny(any=sorted(eligible)))])
        fetch = min(total, max(limit, limit * self._config.initial_section_factor))
        while True:
            points = self._client.query_points(
                self._collection, query=vector, query_filter=query_filter, limit=fetch,
                with_payload=["guideline_id", "section_id", "chunk_index"],
            ).points
            hits = []
            for point in points:
                gid = point.payload["guideline_id"]
                if gid not in eligible:
                    raise IntegrityError(f"the index returned {gid}, outside the requested scope")
                hits.append((gid, point.payload["section_id"], point.payload["chunk_index"], float(point.score)))
            distinct = {hit[0] for hit in hits}
            if len(distinct) >= limit or fetch >= total:
                break
            fetch = min(total, fetch * 2)
        lookup_ms = (time.perf_counter() - started) * 1000
        ranked = group_hits(hits, self._order, limit, self._config.matched_sections_reported)
        return RankResult(ranked, len(eligible & set(self._points_per_guideline)), embed_ms, lookup_ms, len(hits))
