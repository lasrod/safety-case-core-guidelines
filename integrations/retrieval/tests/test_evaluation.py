"""Evaluation: data boundaries, the split guard, scoring, and the retrieval runner."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

from sccg_retrieval.catalog import Catalog
from sccg_retrieval.chunking import ChunkingConfig
from sccg_retrieval.embedding import HashEmbedder
from sccg_retrieval.evaluation.cases import REVIEW_INPUT_ALLOWLIST, SplitGuardError, load_suite, review_input
from sccg_retrieval.evaluation.retrieval_eval import chance_recall, run_retrieval_eval, select_configuration
from sccg_retrieval.index import build_index
from sccg_retrieval.lexical import LexicalRanker
from sccg_retrieval.search import SearchConfig
from sccg_retrieval.service import DEFAULT_SEARCH_CONFIG

from conftest import EVALS, load_schema

SUITES = EVALS / "suites"


def all_cases() -> list[dict]:
    cases = []
    for path in sorted((EVALS / "cases").rglob("*")):
        if path.suffix == ".jsonl":
            cases += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        elif path.suffix == ".json":
            cases.append(json.loads(path.read_text(encoding="utf-8")))
    return cases


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]{6,}", text.lower()))


@pytest.fixture(scope="module")
def eval_home(tmp_path_factory, catalog: Catalog, hash_config) -> Path:
    home = tmp_path_factory.mktemp("eval-home")
    build_index(catalog, HashEmbedder(hash_config), ChunkingConfig(), home, promote_after=True)
    return home


def test_no_evaluation_text_enters_the_corpus(eval_home: Path, catalog: Catalog) -> None:
    """Each case's own vocabulary (words the catalogue never uses) is absent from every indexed input."""
    points = (eval_home / "indexes").glob("*/points.jsonl")
    indexed = words(" ".join(json.loads(line)["payload"]["text"]
                             for path in points for line in path.read_text(encoding="utf-8").splitlines()))
    def strings(value) -> list[str]:
        if isinstance(value, dict):
            return [s for item in value.values() for s in strings(item)]
        if isinstance(value, list):
            return [s for item in value for s in strings(item)]
        return [str(value)]

    decoded = []
    for name, text in catalog.texts.items():
        parts = text.splitlines() if name.endswith(".jsonl") else [text]
        decoded += [json.loads(part) for part in parts if part.strip()]
    catalog_words = words(" ".join(s for document in decoded for s in strings(document)))
    assert indexed <= catalog_words, "every indexed word comes from the allowlisted catalogue"
    checked = 0
    for case in all_cases():
        text = case.get("query", "") + json.dumps(case.get("input", {})) + json.dumps(case.get("labels", {}))
        distinctive = words(text) - catalog_words
        assert distinctive, f"{case['id']} has no vocabulary of its own to check"
        leaked = distinctive & indexed
        assert not leaked, f"{case['id']} text appears in the index: {sorted(leaked)[:5]}"
        checked += 1
    assert checked == len(all_cases()) > 0


def test_review_input_never_carries_labels() -> None:
    review_cases = [case for case in all_cases() if case["kind"] == "review"]
    assert review_cases
    for case in review_cases:
        sent = review_input(case)
        assert set(sent) <= set(REVIEW_INPUT_ALLOWLIST)
        serialised = json.dumps(sent)
        for defect in case["labels"]["defects"]:
            assert defect["description"] not in serialised
        for aspect in case["labels"]["clean_aspects"]:
            assert aspect["note"] not in serialised
        if case["labels"].get("explanation"):
            assert case["labels"]["explanation"] not in serialised
        assert "adjudication" not in serialised and "acceptable_guideline_ids" not in serialised


def test_test_split_needs_final() -> None:
    with pytest.raises(SplitGuardError):
        load_suite(SUITES / "retrieval-test.json")
    assert load_suite(SUITES / "retrieval-test.json", final=True).split == "test"
    with pytest.raises(SplitGuardError):
        load_suite(SUITES / "review-test.json")


def test_chance_recall() -> None:
    eligible = {f"X.{i}" for i in range(8)}
    case = {"expected": [{"any_of": ["X.1"]}, {"any_of": ["X.2", "X.3"]}]}
    single = 5 / 8
    pair = 1 - math.comb(6, 5) / math.comb(8, 5)
    assert chance_recall(case, eligible, 5) == pytest.approx((single + pair) / 2)
    assert chance_recall(case, eligible, 10) == 1.0


def test_lexical_ranker_scopes_and_groups(catalog: Catalog, eval_home: Path) -> None:
    from sccg_retrieval.index import IndexHandle, resolve_index

    points = IndexHandle.open(resolve_index(eval_home)).points()
    order = {gid: i for i, gid in enumerate(catalog.active_ids)}
    ranker = LexicalRanker(points, order, SearchConfig.load(DEFAULT_SEARCH_CONFIG))
    scope = catalog.scope("claim_review", "reasoning")
    result = ranker.rank("argue from absence: nothing found is not evidence", scope.eligible_ids, 5)
    ids = [hit.guideline_id for hit in result.hits]
    assert ids[0] == "LF.3" and len(ids) == len(set(ids)) <= 5
    assert set(ids) <= set(scope.eligible_ids)
    assert ranker.rank("zzzz qqqq", scope.eligible_ids, 5).hits == []


def test_selection_rule_breaks_ties_by_payload() -> None:
    base = {"filter_violations": 0, "duplicate_results": 0, "cases_scored": 10}
    aggregates = {
        "semantic/sccg-sections/k8": {**base, "macro_recall": 1.0, "median_payload_bytes": 24000},
        "lexical/sccg-sections/k5": {**base, "macro_recall": 0.95, "median_payload_bytes": 15000},
        "semantic/sccg-sections/k5": {**base, "macro_recall": 0.95, "median_payload_bytes": 15000},
        "semantic/sccg-sections/k3": {**base, "macro_recall": 0.7, "median_payload_bytes": 9000},
        "lexical/bad/k5": {**base, "macro_recall": 1.0, "median_payload_bytes": 1, "filter_violations": 1},
    }
    selection = select_configuration(aggregates)
    assert selection["selected"] == "semantic/sccg-sections/k5", "ties within one case go to smaller payload, then semantic"
    assert "lexical/bad/k5" not in selection["tied"]


def test_retrieval_run_end_to_end(eval_home: Path) -> None:
    suite = load_suite(SUITES / "retrieval-dev.json")
    run = run_retrieval_eval(suite, eval_home, ["current"], limits=(5,))
    errors = [e.message for e in Draft7Validator(load_schema("retrieval_eval_run.schema.json")).iter_errors(run)]
    assert not errors, errors[:5]
    assert run["status"] == "completed" and run["suite"]["split"] == "dev"
    for name, aggregate in run["aggregate"]["by_configuration"].items():
        assert aggregate["cases_scored"] == len(suite.cases), name
        assert aggregate["filter_violations"] == 0 and aggregate["duplicate_results"] == 0
        assert aggregate["required_content_intact_when_delivered"] in (1.0, None)
    assert run["aggregate"]["selection"]["selected"] in run["aggregate"]["by_configuration"]
