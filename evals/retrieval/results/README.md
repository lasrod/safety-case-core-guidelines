# Retrieval evaluation results

Published results of evaluation runs, under the protocol version each names. Raw run records, which hold every case's response, stay in the work directory (`<home>/runs/`) and are not committed; the summaries here are generated from them by `sccg-retrieval eval-summary`, and each names the run, the suite hash, and the indexes, so a run can be reproduced and compared.

## 2026-11-29: retrieval only, protocol 1.1.0

**What this is:** a retrieval-only measurement, without a reviewing model, on cases whose labels are unadjudicated. It says how often the guideline a case's author expected is among those returned. It says nothing about review quality, cost, or time, and it supports no promotion decision.

**Setup.** Content `0.10.0`, contract `3.2.0`, catalogue `catalog_id` from [dist/retrieval_manifest.json](../../../dist/retrieval_manifest.json). Embedding: `sentence-transformers/all-MiniLM-L6-v2` via FastEmbed 0.9.1 from `Qdrant/all-MiniLM-L6-v2-onnx` at revision `d13954661f83248295ba75c1ed411eef3b7b936e`, embedding identity `edb2df07691e2b49e80b5996035caa447799e2b15284ef6c6ee52664106611c4`. Qdrant client 1.20.0 in local mode, exact search. Python 3.12.13 on Windows 11, CPU only.

| Index | Chunking | Points | Longest input (tokens of 256) | Embedding time |
| --- | --- | --- | --- | --- |
| `sccg-0.10.0-b02858157ead24f2` | `sccg-sections@1.0.0` | 294 | 230 | 6.9 s |
| `sccg-0.10.0-14c560a97d614c04` | `sccg-record-windows@1.0.0` | 126 | 256 | 3.5 s |

Index build cost is local CPU only; no paid service was used. Model load was 1.5 s and 8.4 s in the two runs (warm and cold file cache). The prepared bundle of the sections index is 1.2 MB; loading it in a fresh work directory, with no model present, took 6.7 s and embedded no document.

### Dev: 45 cases, selection

11 `published_text`, 17 `paraphrase_of_published_example`, 17 `newly_constructed`; 41 in review mode (mostly scoped to one `claim_review` pass), 4 in discovery mode. Full table: [retrieval-dev-20261129T005138Z-331698.md](retrieval-dev-20261129T005138Z-331698.md).

| Configuration | Recall@k | Chance | MRR | Median payload |
| --- | --- | --- | --- | --- |
| `semantic/sccg-sections/k5` (planned default) | 0.956 | 0.520 | 0.831 | 15.6 KB |
| `lexical/sccg-sections/k5` | 0.978 | 0.520 | 0.932 | 15.7 KB |
| `lexical/sccg-record-windows/k5` (**selected**) | 1.000 | 0.520 | 0.932 | 15.6 KB |
| `semantic/sccg-record-windows/k5` | 0.933 | 0.520 | 0.843 | 16.0 KB |
| best at k = 3 (`lexical/sccg-sections`) | 0.922 | 0.322 | 0.922 | 9.4 KB |
| best semantic at k = 8 (`sccg-sections`) | 0.978 | 0.783 | 0.835 | 24.7 KB |

The frozen selection rule chose `lexical/sccg-record-windows/k5`. Every configuration is far above chance, and BM25 reaches the ceiling, so the dev set does not discriminate well between configurations. **On these cases embeddings have not shown that they add value over the lexical control.** Semantic misses were a claim with missing context and no shared vocabulary (AR.6), a passive-voice claim (RD.5), and, in record windows, an authoring question about citing a report (EV.4/EV.7/EV.8); BM25's one sections miss was a justification-relevance case (AR.9).

### Test: 26 cases, held out, run once

All `newly_constructed`. Run once with `--final`, after the configuration was selected; per protocol 1.1.0 the three other k = 5 configurations are secondary. Full table: [retrieval-test-20261129T005235Z-64a012.md](retrieval-test-20261129T005235Z-64a012.md).

| Configuration | Recall@5 | Chance | MRR | Required text delivered | Intact when delivered | Median payload | Warm embed + lookup |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `lexical/sccg-record-windows/k5` (**selected**) | 0.885 | 0.515 | 0.702 | 3 of 3 | 1.0 | 15.8 KB | 0.1 ms |
| `lexical/sccg-sections/k5` | 0.885 | 0.515 | 0.728 | 3 of 3 | 1.0 | 15.3 KB | 0.5 ms |
| `semantic/sccg-record-windows/k5` | 0.885 | 0.515 | 0.620 | 2 of 3 | 1.0 | 15.9 KB | 11 ms |
| `semantic/sccg-sections/k5` | 0.846 | 0.515 | 0.541 | 2 of 3 | 1.0 | 16.2 KB | 15 ms |

Misses of the selected configuration: a non-falsifiable claim phrased in domain terms (CL.5/CL.4), a sufficiency case needing SU.6, and an evidence-relevance case needing SU.3. Misses of `semantic/sccg-sections/k5`: a claim with no path to evidence described without the word evidence (EV.1), missing context (AR.6), SU.3, and scope packed into claim text (AR.7/CL.3).

### What holds and what does not

- **Hard gates held in every configuration:** no returned guideline outside the declared scope, no duplicate results, and every required text intact whenever its record was returned. No record was cut; no response exceeded its budget.
- **Uncertainty is large.** With 26 held-out cases, one case is 3.8 points of recall. The difference between the semantic and lexical configurations on test is one case. No confidence interval is claimed.
- **The labels are unadjudicated.** The cases were drafted and labelled by an AI assistant from the published guidelines. An independent adjudicator may disagree with some expected ids, which would move these numbers.
- **Retrieval recall is not review quality.** A returned guideline still has to be applied correctly, and an un-returned one is still owed an assessment in a full-profile review; that is the review evaluation, which has not been run (see [docs/retrieval.md](../../../docs/retrieval.md#evaluation)).
- **Payload.** At k = 5 one query returns about 15.6 KB of whole records. Sending every `claim_review` record is 105.7 KB (25 to 31 KB per pass); their assessment cores are 28.5 KB. Whether a retrieval-based review ends up smaller in total depends on how many searches and completion fetches it makes, which is what Arm C of the review evaluation measures.

### Candidate configuration

The documented candidate for the review experiment is the selected configuration, `lexical/sccg-record-windows/k5`: index `sccg-0.10.0-14c560a97d614c04` served with [configs/search/lexical.json](../../../integrations/retrieval/configs/search/lexical.json). `semantic/sccg-sections/k5`, the plan's subject, stays available as a secondary arm through [configs/search/default.json](../../../integrations/retrieval/configs/search/default.json); the two differ only in ranking and chunking, behind the same tools. Neither is promoted, and nothing here is a reason to drop Qdrant or embeddings: the cases are few, unadjudicated, and near ceiling.

## 2026-11-29: review experiment, blocked

Not run. `sccg-retrieval eval-review --suite review-dev` recorded run `review-dev-20261129T010443Z-d2c24f` as blocked, with these reasons:

- no usable provider: no Anthropic credential (`ANTHROPIC_API_KEY` unset, no `ant` login profile);
- no spending budget has been authorised (`--max-spend-usd` not given).

The final comparison is additionally blocked by the protocol's evidence rule: it needs at least 30 adjudicated newly constructed test cases with at least 60 labelled defects, and every case here is unadjudicated (11 test review cases exist). No review quality, cost, latency, coverage, or fallback figure has been measured for any arm, and none is reported. The 25% cost and 20% time figures in the protocol are planning targets, not results.

What unblocks it, in order: an independent adjudicator reviews the review cases' labels and records themselves in each case's provenance; enough new adjudicated test cases are written to reach the protocol's minimum; a spend cap is approved; and the pilot is run on `review-dev` with `--repetitions 2`, followed, without changing the configuration, by the frozen run on `review-test --final --repetitions 3`.
