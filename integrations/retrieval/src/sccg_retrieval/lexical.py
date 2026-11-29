"""BM25 over the same section texts, as a lexical control for dense retrieval.

It ranks the index's own section inputs (the text in points.jsonl) and groups
hits by guideline exactly as the dense ranker does, so a comparison isolates
the effect of embeddings. Tokens are lower-case runs of letters and digits,
minus a short English stop-word list; there is no stemming. Parameters are
the common defaults k1 = 1.2 and b = 0.75.
"""
from __future__ import annotations

import math
import re
import time
from collections import Counter
from typing import Any, Sequence

from .search import RankResult, SearchConfig, group_hits

STOP_WORDS = frozenset(
    "a an and are as at be been but by for from has have in into is it its of on or that the their them then there "
    "these this those to was were which with".split()
)
K1 = 1.2
B = 0.75


def tokenize(text: str) -> list[str]:
    return [token for token in re.findall(r"[a-z0-9]+", text.lower()) if token not in STOP_WORDS]


class LexicalRanker:
    score_kind = "bm25_max_section"

    def __init__(self, points: list[dict[str, Any]], order: dict[str, int], config: SearchConfig) -> None:
        self._order = order
        self._config = config
        self._docs = []
        frequencies: Counter[str] = Counter()
        for point in points:
            payload = point["payload"]
            tokens = tokenize(payload["text"])
            counts = Counter(tokens)
            frequencies.update(counts.keys())
            self._docs.append((payload["guideline_id"], payload["section_id"], payload["chunk_index"], counts,
                               len(tokens)))
        self._n = len(self._docs)
        self._avg = sum(doc[4] for doc in self._docs) / max(self._n, 1)
        self._idf = {term: math.log(1 + (self._n - df + 0.5) / (df + 0.5)) for term, df in frequencies.items()}

    def rank(self, query: str, eligible_ids: Sequence[str], limit: int) -> RankResult:
        started = time.perf_counter()
        eligible = set(eligible_ids)
        terms = tokenize(query)
        hits = []
        for guideline_id, section_id, chunk_index, counts, length in self._docs:
            if guideline_id not in eligible:
                continue
            score = 0.0
            for term in terms:
                tf = counts.get(term, 0)
                if tf:
                    score += self._idf[term] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * length / self._avg))
            if score > 0:
                hits.append((guideline_id, section_id, chunk_index, score))
        ranked = group_hits(hits, self._order, limit, self._config.matched_sections_reported)
        lookup_ms = (time.perf_counter() - started) * 1000
        indexed = {doc[0] for doc in self._docs}
        return RankResult(ranked, len(eligible & indexed), 0.0, lookup_ms, len(hits))
