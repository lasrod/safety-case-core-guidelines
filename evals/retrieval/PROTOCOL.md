# Retrieval evaluation protocol

Protocol version `1.1.0`. Version `1.0.0` was frozen on 2026-11-29 before any retrieval or review measurement was made; the change to `1.1.0` is recorded at the end, with when and why it was made. A change to anything below after a measurement has been seen is a new protocol version, recorded at the end of this file with the reason, and results under different protocol versions are not pooled.

The design behind it is [ADR 0001](../../docs/adr/0001-guideline-retrieval.md); the plan it implements is [docs/plans/qdrant-guideline-retrieval.md](../../docs/plans/qdrant-guideline-retrieval.md).

## 1. What is being compared

The first comparison changes one thing: how guideline text reaches the reviewer. The case snapshots, the data packages supplied, the reviewing model and its resolved version, the reasoning and sampling settings, the output contract, and the `claim_review` pass split are the same in every arm.

| Arm | Start of the request | Coverage |
| --- | --- | --- |
| A, published workflow | Every applicable record in full, one request per pass, with `review_pass_instruction` verbatim and `review_pass_merge` applied | Full profile |
| B, minimal start | Short operational instructions, the scope, the case context, and the three retrieval tools; no guideline bodies | Whatever the reviewer chooses to fetch; reported as it is |
| C, retrieval with completion | As B, then a completion step that delivers the assessment core of every expected guideline still unassessed, and asks for a judgment on each | Full profile |
| D, compact criteria | Assessment cores of every applicable guideline up front, full detail on request | Deferred: run only if A to C leave a question open |

Arm A is a reference implementation of the published SCCG workflow, written from [tool-integration.md](../../tool-integration.md). No production Assurance Forge request was available when the protocol was frozen, so Arm A is not a measured production baseline and is never described as one.

Scope is declared before a run. An Arm B run asked for the full profile that leaves expected guidelines unassessed is `incomplete`; it is not relabelled targeted afterwards. Targeted assistance is a different request, with its own declared guideline list.

## 2. Data

- Cases live under [cases/](cases/) and conform to [schemas/retrieval_eval_case.schema.json](../../schemas/retrieval_eval_case.schema.json).
- `dev` cases may be used to tune. `test` cases are reserved for the frozen comparison. The runners refuse the `test` split unless `--final` is passed, and every run records the split it used. Using a test result to change a configuration turns those cases into development data, which is recorded here.
- `published_text` and `paraphrase_of_published_example` cases are development and regression material only: the examples are themselves indexed guidance, so success on them shows nothing about generalisation. A final quality claim rests on `newly_constructed` cases only.
- Label provenance and adjudication status are recorded on every case. Labels written by one author are `unadjudicated`. A case is `adjudicated` only when at least one named person independent of its author has reviewed its labels. An LLM may help triage but is never an adjudicator.
- No evaluation case, label, expected answer, prior model finding, or report is ever ingested into the searchable corpus. The index builder reads only the files named in the `ingestion_allowlist` of `dist/retrieval_manifest.json`, and a test checks that no case text appears in any indexed point.
- Only a review case's `input` reaches the reviewing model. `labels` and `provenance` stay with the scorer, and a test checks that no label text appears in any request a runner builds.

## 3. Retrieval evaluation, without a reviewing model

Run first, on `dev`. Each case is one query under a declared mode (`review` with a profile and optional pass, or `discovery`).

Configurations compared:

| Config | Ranking | Chunking | Result limit |
| --- | --- | --- | --- |
| `semantic` | Dense vectors from the pinned embedding configuration, exact cosine search, maximum section score per guideline | `sccg-sections` | 5 |
| `lexical` | BM25 over the same section texts, same grouping and hydration | `sccg-sections` | 5 |
| tuning grid | `semantic` and `lexical` | `sccg-sections`, `sccg-record-windows` | 3, 5, 8 |

The grid is the whole tuning space for the first experiment. No embedding-model or parameter sweep is run before the basic design works.

Metrics, at the unique-guideline level (several sections of one guideline are one result):

- **Recall@k**: share of a case's `expected` requirements met, where a requirement is met when any of its `any_of` ids is returned. Reported as the macro mean over cases, and by family and failure-mode tag.
- **Hit@k**: share of cases with every requirement met.
- **MRR**: reciprocal rank of the first met requirement.
- **Required content intact**: share of `required_content` entries whose text is present verbatim in the returned record.
- **Distractor above expected**: share of cases with a `distractor_ids` entry ranked above every expected id.
- **Payload**: returned record bytes per query, and an estimated token count (bytes / 4, labelled as an estimate).
- **Latency**: query embedding time and lookup time, measured separately, warm, after one discarded warm-up query; model load time reported once, separately.
- **Filter correctness**, separately from ranking: every returned id is in the eligible set of the declared scope, for every case of every configuration. This is a hard gate, not a metric.

Selection rule, fixed now: among configurations that pass the hard gates, choose the one with the highest dev macro Recall@k; break ties of less than one case's worth by the smaller median payload, then by `semantic` over `lexical` only if semantic is not worse. If `lexical` matches or beats `semantic`, that is reported as the result: embeddings have not shown that they add value on these cases. Misses are listed case by case and are not fixed by changing labels.

The selected configuration is then run once on `test` with `--final`, and reported as a single held-out measurement with unadjudicated labels.

## 4. Review evaluation

### Frozen settings

| Setting | Value |
| --- | --- |
| Profile | `claim_review` (other profiles only where a case names one) |
| Passes | The published four `claim_review` passes, in every arm |
| Queries per search call | at most 3 |
| Guidelines per query | default 5, at most 10, deduplicated across a batch |
| Response budget | 40,000 bytes of guideline records per call; records that do not fit are listed as omitted, never cut |
| Review-wide tool budget | 30 tool calls and 400,000 bytes of returned records per review (all passes); exhausting it makes the review `incomplete` |
| Repetitions | pilot: 2 per case and arm; final: 3 per case and arm |
| Model, version, sampling | recorded in the run configuration; the same in every arm; set before the pilot and not changed between pilot and final |

### Scoring

- A labelled defect is **detected** when some kept finding cites one of its `acceptable_guideline_ids` and its location names the labelled package. Detection and attribution are counted separately: a finding at the right location under a different guideline is a detection with wrong attribution.
- A finding is a **true positive** when it detects a labelled defect, a **false positive** when it cites a guideline listed in the case's `clean_aspects` or matches no defect, and **unlabelled** when it matches neither a defect nor a clean aspect; unlabelled findings go to human triage and are reported, not silently counted either way.
- **Missing information**: an `expected_outcome` of `no_review` must yield execution `not_performed`. A finding whose only basis is a `withheld` or `not_implemented` package is a violation. An `empty` package may support a finding. A guideline the labels permit as limited may be reported `limited_assessment_on_supplied_data` without penalty.
- **Coverage**: the share of full-profile runs reaching `completed`, with every unassessed id listed. Coverage records are checked against the tool trace: an assessment without a delivery under the pinned index is an invariant violation.
- Findings discarded under `review_pass_merge`, or under an interpretation-only neighbour, are counted and reported, not scored.

### Diagnostic reruns

When retrieval misses a labelled defect, the case may be rerun with the relevant full records supplied, to separate selection failures from interpretation or case-context failures. Diagnostic reruns are marked `diagnostic: true` and are never counted as ordinary results.

## 5. Cost and latency

- Index build time and cost are reported separately from review-time use. Model and embedder start-up are reported separately from warm operation.
- Every review counts every model request, input, output and reasoning tokens, cache reads and cache writes where the provider reports them, every embedding call, retrieval time, retries, the completion step, and any fallback to the full workflow.
- Cost uses the provider's reported usage and a pinned price table recorded in the run configuration with its source and date. Local CPU time is reported separately and never treated as free.
- Cold and warm prompt-cache conditions are run and reported separately.
- Failed, incomplete, and fallback runs are included in every aggregate. The successful subset of one arm is never compared with the whole of another.
- Completion time is reported as the median and the observed distribution per arm. A p95 is reported only for an arm with at least 20 runs, and labelled as indicative.

## 6. Analysis

Repeated runs of one case are correlated. Arm differences are paired by case, and uncertainty is a 95% percentile interval from a cluster bootstrap that resamples cases (with their repetitions) 10,000 times with a fixed seed recorded in the run.

## 7. Promotion criteria

Deterministic gates, every one required: existing validation passes; every indexed guideline resolves to its pinned canonical record; profile, pass, version, and index filters are enforced; unknown ids and incompatible index and embedder combinations give explicit errors; statements, exceptions, distinction notes, and retirement responses arrive intact; no silent truncation and no partial records; evaluation data is not ingested; coverage is reconciled and incomplete work is reported as incomplete; traces and cost include completion and fallback; loading a prepared bundle embeds no document.

Experimental targets, planning defaults rather than results: at least 25% lower total measured review cost than Arm A with a median completion time no slower than Arm A's; stretch target 20% faster median completion.

Quality comes first:

- No new miss of a `critical` labelled defect on the regression cases.
- On the held-out set, the paired difference (C − A) in defect recall and in finding precision is judged against a margin of −2 percentage points: non-inferior when the lower bound of the interval is at or above −2 points, inferior when its upper bound is below −2 points, and otherwise **inconclusive**.
- The final comparison needs at least 30 adjudicated `newly_constructed` test cases holding at least 60 labelled defects. With fewer, the outcome is inconclusive by rule, whatever the point estimates.
- A gain in one metric with a material loss in another is reported as a trade-off. A smaller initial prompt or a high retrieval recall is not on its own grounds for promotion.

Retrieval stays experimental and opt-in until these criteria are met. Changing a consumer's default is a separate decision supported by the results.

## Changes to this protocol

### 1.1.0, 2026-11-29, after the dev retrieval run and before any test-split measurement

- **Chance-level recall is reported beside recall.** Most review-mode cases are scoped to one pass of eight or nine guidelines, so returning five scores well by chance. Each case now also records the expected recall of a uniformly random ranking of the same eligible set at the same limit. Metrics and the selection rule are otherwise unchanged.
- **Secondary held-out measurements.** The frozen rule selected `lexical/sccg-record-windows/k5` on dev, where every configuration was near ceiling. So that the planned semantic configuration also has a held-out measurement, the single `--final` test run covers all four configurations at the selected limit (`semantic` and `lexical`, `sccg-sections` and `sccg-record-windows`, k = 5). Only the selected configuration is the result of section 3; the other three are reported as secondary, and the selection is not revisited on test results.
