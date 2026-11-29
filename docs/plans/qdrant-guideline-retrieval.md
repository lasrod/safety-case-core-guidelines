# Plan: Qdrant guideline retrieval

This is the repository copy of the implementation plan for optional, experimental guideline retrieval, as it stood at the planning baseline (27 November 2026, commit `97bd90b`, SCCG content `0.10.0`, contract `3.1.0`). It is kept unchanged as the record of what was planned. Where the implementation departs from it, the departure and its reason are recorded in [ADR 0001](../adr/0001-guideline-retrieval.md); how to build, load, and use the result is in [docs/retrieval.md](../retrieval.md).

Counts quoted below are baseline facts. The implementation derives every count from the catalogue.

## Objective
Develop an optional retrieval interface for SCCG that lets an AI reviewer begin with short instructions, case context, and search tools. Prepare the guideline embeddings in advance, retrieve relevant guidance through Qdrant, and return authoritative SCCG text with stable identifiers and versions.

The implementation belongs in `lasrod/safety-case-core-guidelines`. It will produce generated retrieval metadata, a small Python reference implementation, a read-only MCP interface, a loadable vector bundle, and an evaluation suite. Assurance Forge will remain responsible for case data, review presentation, and integration into the application.

The objective is to reduce the complete cost and time of a review while preserving useful defect detection, correct attribution, and honest coverage. Retrieval remains experimental until the evaluation supports adopting it.

Planning baseline: 27 November 2026; repository commit [97bd90b](https://github.com/lasrod/safety-case-core-guidelines/tree/97bd90be5c209f3e0512736e9d756ca4406b4e9a). Verify these assumptions against the current checkout before implementation.

## Scope and initial decisions

The first implementation will use Qdrant local mode and FastEmbed, with an explicitly configured embedding model and locked dependencies. Start with `sentence-transformers/all-MiniLM-L6-v2` as the course-aligned evaluation configuration; select the model artifact revision and checksum during implementation. This is an initial candidate, not a quality claim. Query and document embedding must use the same recorded configuration.

Keep the existing SCCG source, guideline IDs, examples, review profiles, data packages, pre-checks, and availability meanings authoritative. Generate retrieval inputs from published exports. The first experiment changes guideline delivery while retaining the existing case context, model settings, and claim-review pass split.

| SCCG repository responsibilities | Consumer responsibilities |
| --- | --- |
| Generate retrieval metadata from canonical content | Map the application's elements to SCCG roles and profiles |
| Build and load a versioned Qdrant index | Supply selected elements, argument context, and evidence data |
| Search guidelines and fetch exact IDs | Manage case revisions and access to project information |
| Publish the MCP contract and reference implementation | Display findings, limitations, and proposed repairs |
| Provide retrieval fixtures and a reference review experiment | Persist review results and integrate with the editor |
| Publish prepared vector bundles and evaluation results | Choose when to enable the experimental workflow |

The first release will support local execution over stdio. Remote deployment can follow after the interface and measurements stabilize. It will not require a hosted Qdrant account, a new web interface, or model calls during ordinary SCCG generation.

Case-context retrieval, a new review-pass structure, different reviewing models, automatic repairs, and production hosting are later experiments. Keep those changes separate so the first comparison can explain what retrieval itself changes.

## Repository baseline and conventions

The baseline publishes SCCG 0.10.0 and schema 3.1.0, with 45 active guidelines, seven review profiles, 19 data packages, and five pre-checks. Claim review has 33 guidelines divided into four passes. These counts are baseline facts; implementation must derive counts from the catalogue rather than hard-code them. [Sources: research metadata](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/dist/research_metadata.json), [review profiles](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/docs/review-profiles.md).

Reuse the existing distribution:

| Existing asset | Use |
| --- | --- |
| `dist/sccg.rules.jsonl` | Full guideline records used for indexing and exact retrieval |
| `dist/review_profiles.json` | Profile membership, passes, instructions, and retired IDs |
| `dist/data_packages.json` | Package definitions and published availability semantics |
| `dist/prechecks.json` | Deterministic candidate-check metadata |
| `dist/vectorstore_manifest.json` | Existing ingestion guidance to extend |
| `dist/sccg.full.json` | Complete model for consumers using a single file |

The contribution rules require changes to authored content and generators, followed by regeneration. Generated files must not be edited by hand. New additive distribution files or fields require a schema minor release; changing an existing field's shape requires a major release. Every schema constant and authored schema version must be updated together. The complete JSON export must continue to contain the keys published by per-concern JSON registries. [Source: contributing rules](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/CONTRIBUTING.md).

The planning proposal is schema 3.2.0 for the additive retrieval exports, provided implementation preserves all existing shapes. If the current repository has moved beyond schema 3.1.0, apply its versioning policy to the current version instead. Keep the SCCG content version unchanged when guideline and review meanings are unchanged; apply the repository's content-version policy if authored guidance or semantics change. Give the retrieval API, chunking policy, and index format their own explicit versions.

## Architecture

```mermaid
flowchart TD
    A["Authored SCCG content"] --> B["Validated distribution"]
    B --> C["Embedding and index builder"]
    C --> D["Versioned Qdrant index"]
    B --> E["Canonical guideline lookup"]
    F["Agent or review runner"] --> G["Read only MCP service"]
    G --> D
    G --> E
```

The index builder and the review service are separate entry points. Ingestion is an explicit command. Review tools cannot add or modify guidelines.

Qdrant selects candidate guidelines. Exact text comes from the same pinned canonical catalogue used to build the index. Search results contain original guideline content and provenance, rather than an independently maintained summary.

Keep the retrieval package optional under `integrations/retrieval/`. The normal site build should retain its current lightweight dependencies. Qdrant, embedding, MCP, and experiment dependencies belong in the optional package, with a lockfile.

Use a small SCCG-specific MCP service over the retrieval library. The official Qdrant MCP server is a useful reference and smoke-test option, but its generic tools do not by themselves define SCCG profile ownership, retired-ID responses, version pinning, or coverage semantics. [Source: official Qdrant MCP server](https://github.com/qdrant/mcp-server-qdrant).

## Canonical records and generated metadata

Reuse the existing full JSONL records instead of creating a second near-identical authoritative catalogue. Add `dist/retrieval_manifest.json`, generated by `scripts/build_dist.py`, with the ordinary document and version envelope plus a namespaced `retrieval` object.

That object should identify the canonical source paths, hashes, active guideline count, retrieval format version, supported record sections, and profile registry identity. Mirror the same `retrieval` object in `sccg.full.json` so the complete-file guarantee remains true. Extend the existing vectorstore manifest and research metadata to identify the new output.

Compute hashes from already constructed source exports. Do not embed a file's own checksum in that file, or introduce a cycle where the full export and retrieval manifest hash each other. The runtime index manifest can separately record the hashes of all finished files.

Generate indexing text deterministically from authored fields. Preserve the distinction between criteria, examples of defects, examples of acceptable arguments, and repair advice. Do not ingest a bad example as an unlabelled instruction.

The ingestion allowlist should contain the canonical guideline and registry exports only. Evaluation cases, expected answers, prior model findings, temporary reports, and benchmark labels must never enter the searchable SCCG corpus. The reference runner must also use an input-field allowlist: only case/context data and intended review instructions reach the reviewing model. Gold findings, acceptable attribution sets, and scorer explanations remain in the scoring process. Test both boundaries.

The current `data_package_ids` in a rule is the union of packages from every profile containing that rule. Treat it as discovery metadata. Use the selected profile's actual package contract for reviews; do not treat the union as a per-guideline minimum-context specification. [Source: export generator](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/scripts/build_dist.py).

## Embedding and prepared index bundles

### Searchable sections and complete results

One guideline remains one logical retrieval result, but a guideline may have several vectors.

Construct semantic sections from the record, such as criterion and statement, rationale and review questions, labelled examples, distinction notes, and tool guidance. Attach the guideline ID and title to each section. If a section exceeds the selected model's effective token limit, split it at sentence or list boundaries using that model's tokenizer, with a documented small overlap where needed.

Measure the actual embedding input, including prefixes and titles. Fail indexing if any text would be silently truncated. Validate that every selected source field is represented. The need for this check is practical: the current FastEmbed guide documents a finite input window for its default model and recommends handling longer text explicitly. [Source: FastEmbed guide](https://qdrant.tech/documentation/tutorials-basics/generate-embeddings-fastembed/).

Each indexed section should carry:

- Stable guideline ID and section identity.

- Exact section-text hash and parent record hash.

- Category and profile membership.

- SCCG version, schema version, and source catalogue identity.

- Chunking-policy and embedding-configuration identity.

- A stable citation URL for the guideline.

Create Qdrant point IDs deterministically as UUIDs derived from the build fingerprint, guideline ID, section identity, and chunk-text hash. Compute the final index_id only after the canonical data and vector payloads exist. Do not derive point IDs from the final index_id, which would create a hash cycle. Do not assume SCCG strings such as CL.1 are valid Qdrant point identifiers.

At search time, retrieve section hits, group them by parent guideline, and return deduplicated canonical guideline records. Start with a documented maximum-section-score aggregation. Retrieve enough section candidates to reach the requested number of unique guidelines; record when fewer are available. Multiple section hits must not crowd all other guidelines out of the results.

For this small corpus, use exact vector search where supported and avoid quantization in the first experiment. This removes approximate-neighbour recall as an unnecessary variable. Add a simple lexical baseline in the evaluation runner. Hybrid ranking is a later configuration if the development data shows it adds value. Qdrant supports exact search and filtered queries. [Source: Qdrant search](https://qdrant.tech/documentation/search/).

### Index identity

The index manifest must record the source commit when available, source-file hashes, content and contract versions, retrieval format, chunking configuration, embedding provider, model identifier, immutable model revision or artifact checksum, vector dimensions, normalization and prefix behaviour, distance metric, dependency versions, point count, and distinct guideline count.

Derive a `build_fingerprint` from the source, chunking, and embedding configuration. Derive the final immutable `index_id` from that fingerprint and the digests of the actual canonical data and vector payloads. Exclude self-referential identity fields from hashing, and publish an archive checksum separately. This distinguishes two numerically different vector builds even when their configuration is identical. A content version alone is insufficient: different models, chunking policies, or built vectors can produce different indices for the same SCCG release.

The service checks its query embedder against the index manifest before accepting requests. A same-dimension embedding model with a different identity is still incompatible. Loading a prepared index must not silently replace or reinterpret its embedding configuration.

### Build once and load for review

Provide these CLI capabilities:

- Build an index from validated distribution files and a pinned configuration.

- Validate a completed index.

- Export a portable prepared bundle.

- Load and verify a prepared bundle.

- Serve the read-only MCP interface.

Use a portable archive containing `manifest.json`, `points.jsonl` with point IDs, payloads and precomputed vectors, and a `catalog/` directory containing the canonical rule JSONL and the profile, package, and pre-check registries. Version this bundle format and include checksums for its data files in the manifest. Loading the bundle verifies these files and populates the local database without recomputing document embeddings. The matching query embedder is still needed at search time.

Keep vector bundles, model caches, database directories, and raw experiment runs out of Git. Generate them in ignored work directories and publish deliberately selected bundles as release assets. Normal SCCG generation remains deterministic and model-free. Floating-point embedding reproduction across different runtimes should be checked with suitable numerical tolerances rather than requiring every rebuild to have identical vector bytes.

The first experimental release must demonstrate both paths: build from source and load a prepared bundle. This is the concrete delivery of the pre-vectorized database approach.

### Refresh and rollback

Build into a new fingerprinted directory or collection. Validate source coverage, dimensions, hashes, filters, and retrieval smoke cases before promotion. For local mode, use an atomic manifest-pointer replacement or a controlled service restart. Let one process own an embedded database; use a Qdrant server later if concurrent services need access.

Resolve a concrete `index_id` at the start of each review and pin it for every call. Retain the prior index while reviews still reference it. A later server deployment can use atomic Qdrant alias changes, but a moving alias does not by itself keep a multi-call review on one version. [Source: Qdrant collections and aliases](https://qdrant.tech/documentation/manage-data/collections/).

## MCP contract

Expose three tools. Keep ingestion and index promotion outside the review tool surface.

| Tool | Request | Response |
| --- | --- | --- |
| `sccg_get_review_profile` | Profile ID or element role and requested content version | Resolved profile, expected IDs, pass definitions, package requirements, availability rules, and immutable source/index identity |
| `sccg_search_guidelines` | Bounded batch of queries, profile, optional pass, pinned index, result limit | Deduplicated complete guideline records, matched sections, ranking signals, scope eligibility, provenance, and omission status |
| `sccg_get_guidelines` | Batch of exact IDs and pinned source/index | Complete records or explicit unknown/retired responses; optional exact assessment-core projection for coverage completion |

The profile tool should not return the full guideline catalogue by default. The application can resolve the profile before starting the agent and retain its expected-ID set outside the prompt.

A proposed search request is:

```json
{
  "index_id": "<resolved immutable index>",
  "profile_id": "claim_review",
  "pass_id": "reasoning",
  "queries": [
    "Safety conclusion based on the absence of reported incidents"
  ],
  "limit": 5
}
```

The exact limits are configuration choices to freeze before evaluation. A reasonable first configuration allows up to three queries per batch and defaults to five distinct guidelines per query, deduplicated across the batch. Set a total response budget and a review-wide tool budget. Measure whether these limits preserve the relevant guidance rather than assuming a fixed top-k is adequate.

Enforce index, version, profile, and pass scope in application code. In review mode, search eligible rules and preserve the existing pass ownership. If distinction notes refer to a rule outside the pass, preserve the note and mark any additionally fetched neighbour as interpretation-only. Fetching that rule does not authorize a finding under it.

For open authoring questions, allow an explicit discovery mode without a review profile. Its response must not imply that a complete profile review occurred.

Search should hydrate the full canonical records directly, avoiding a mandatory second model turn for every hit. Exact lookup bypasses embedding and ranking. When the response budget is exceeded, return complete records that fit, list omitted IDs or a continuation mechanism, and set an explicit budget status. Never cut off a statement, exception, or distinction note silently.

Retired IDs return the retirement note and all replacement candidates. Preserve one-to-many relationships such as AR.3 to AR.7 and AR.6. An empty search result, unknown ID, failed lookup, and retired ID are different outcomes.

All responses should identify the index, content version, schema version, canonical record hash, stable citation URL, and retrieval contract version. Scores are ranking signals, not probabilities of applicability or correctness.

## Review workflow and coverage

The candidate workflow begins with the review intent, case data, short operational instructions, and retrieval tools. It does not preload every guideline body.

The application resolves the profile and retains the expected guideline IDs and pass ownership. The reviewer searches for guidance relevant to its review question, applies the retrieved records, and makes follow-up or exact-ID requests when necessary.

Separate retrieval delivery from assessment:

| Dimension | Proposed states |
| --- | --- |
| Overall execution | completed, incomplete, not_performed |
| Scope | full_profile, targeted |
| Per-guideline judgment | finding, no_finding_on_supplied_data, limited_assessment_on_supplied_data, not_assessed |
| Delivered guidance | core delivered, full detail delivered, or not delivered |
| Retrieval execution | succeeded, empty result, failed, or budget exhausted |

Declare the requested scope before execution. A structured result should report expected, assessed, and unassessed guideline IDs, context limitations, and provenance. An assessed guideline must belong to the requested scope and must have had its canonical core or full record delivered under the pinned index. Delivery alone does not establish assessment. A full-profile run is completed only when every expected criterion has an assessment and every required pass has finished successfully or recovered through a recorded retry or fallback. Validate these invariants against the tool trace. These records expose omissions; labelled evaluation establishes whether the judgments are correct.

For a full-profile candidate, a completion step identifies unresolved criteria. Fetch their canonical assessment cores in batches: exact statements plus relevant distinctions and conditions, with more detail available as needed. The cores must be derived from authoritative fields, not newly generated summaries. Treat the adequacy of core-only assessment as something to test, especially where rationale or examples contain essential interpretation.

Keep the initial prompt small even when later coverage completion is required. Count every completion and fallback call in performance measurements. If the reviewer ultimately needs every full record, report that as an experimental result.

Preserve these current SCCG meanings:

- Missing selected-element data produces a no-review outcome.

- Supporting data marked not_implemented or withheld does not by itself create a finding or silence a guideline. Assess what was supplied and state the judgment's limits.

- An empty package is a fact about the case under the published rules.

- Not fetched yet is a retrieval state; it must not be relabelled empty or withheld.

- An unrecovered failed pass, unresolved required assessment, or exhausted overall review budget produces an incomplete result. Successful recovery remains visible in the trace and total cost.

- Findings remain candidate review judgments, with the existing source and attribution requirements.

These semantics come from the published tool-support and review-profile contracts. [Sources: tool support](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/docs/tool-support.md), [review profiles](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/docs/review-profiles.md).

## Evaluation protocol

### Freeze the comparison

Define the fixtures, scoring rules, budgets, and promotion criteria before tuning on results. Keep model, resolved model version where available, reasoning settings, sampling, output contract, case snapshots, supplied context packages, and claim-review passes fixed for the first comparison.

If actual current Assurance Forge requests are available, use them to confirm the baseline. Otherwise describe it as a reference implementation of the published SCCG workflow. Do not label a reconstructed workflow a measured production baseline.

| Arm | Starting information and behaviour | Purpose |
| --- | --- | --- |
| A Published workflow | Full applicable records under the existing profile and pass instructions | Reference baseline |
| B Minimal start semantic retrieval | Short instructions, scope, case context, and Qdrant tools; no guideline bodies initially | Test the user's proposed approach and report actual coverage |
| C Semantic retrieval with coverage completion | Same start as B, followed by assessment of unresolved criteria | Candidate for replacing a full-profile review |
| D Compact criterion control | Exact statements and distinctions initially, with optional detailed lookup | Add only if A to C leave an important question unresolved |

Declare targeted or full-profile scope before each run. If Arm B receives a full-profile request and leaves expected criteria unassessed, its execution is incomplete; do not relabel that run as targeted afterward. Targeted assistance is a separately requested scope. Arm C remains accountable for the original full-profile scope while changing when information is delivered.

### Retrieval evaluation

Run retrieval tests without a reviewing LLM first. Each fixture records a natural-language query, profile and optional pass, corpus identity, expected relevant IDs or acceptable alternatives, required interpretive content, and failure-mode tags.

Measure relevant-guideline recall at the unique-guideline level, whether required conditions and distinctions are returned, result relevance, returned bytes and tokens, and query-embedding plus lookup latency. Separate filter correctness from semantic ranking. Duplicate chunks of one guideline count as one result.

Use a lexical search control to determine whether embeddings add value. Tune a small set of result-limit and chunking choices on development queries. Do not perform a large model-and-parameter sweep before the basic design works.

### Review evaluation

Create frozen cases with independently labelled concrete defects, locations, explanations, acceptable guideline attributions, clean aspects, and permitted judgment limits. Record label provenance and adjudication status. An LLM judge may assist triage; it should not be the sole authority for accepting the new review workflow.

Include corrected pairs and cases covering:

- CL.6's intentional higher-level-claim exception.

- Missing context, hidden assumptions, and absent evidence paths without obvious query keywords.

- AR.6 versus AR.7 versus SU.2; EV.5 versus LF.5; SU.1 versus SU.11.

- Multiple interacting defects and clean cases.

- Terminology with little overlap with guideline wording.

- Unavailable supporting data and unavailable selected-element data.

- Cross-pass distinction notes and retired IDs with multiple replacements.

- Failed lookups, exhausted budgets, mixed versions, and stale indices.

- Decisive information near the end of a long guideline record.

- Information not fetched yet being kept distinct from facts about the case.

Published examples and their paraphrases are useful development and regression fixtures, but because the examples are themselves indexed guidance they cannot serve as independent evidence of generalization. Reserve newly constructed cases that are not paraphrases of published examples for the final quality claim, and record their provenance. None of the evaluation cases are ingested.

Start with approximately 12 to 20 adjudicated cases across the relevant families and a small number of repetitions to reject weak designs. Follow with a larger held-out evaluation after choosing a candidate. Separate development and final test data; repeated tuning against a held-out set turns it into development data.

Measure defect recall, finding precision, attribution, correct handling of missing information, coverage reporting, run-to-run stability, complete review cost, and completion time. Report results by guideline family and failure type. Count defect detection separately from expected-ID citation.

If retrieval misses a labelled defect, rerun with the relevant full records supplied as a diagnostic. This can help distinguish selection failures from interpretation or case-context failures. Do not include those diagnostic reruns as ordinary successful results.

### Cost and latency accounting

Record initial index build time and cost separately from review-time use. Record model and embedder startup separately from normal warm service operation.

For every review, include all model requests, visible output and reasoning usage, cached inputs and cache writes where exposed, embedding calls, retrieval time, retries, coverage completion, and full-workflow fallback. Use actual provider usage and pinned pricing data where available. Report local CPU/time separately instead of treating it as a zero resource cost.

Compare cold and warm prompt-cache conditions. Include failed and fallback cases in the aggregate. Do not compare only the successful retrieval-only subset with the complete baseline set.

Report median completion time and the observed distribution. Report p95 cautiously until there are enough representative runs to support a useful tail estimate. Repeated runs of the same case are correlated; paired analyses and uncertainty estimates should account for case identity.

## Acceptance and promotion

Deterministic correctness gates are mandatory:

- Existing source validation and generated-output checks pass.

- Every indexed active guideline resolves to the pinned canonical record.

- Profile, pass, version, and index filters are enforced.

- Unknown IDs and incompatible index/embedder combinations return explicit errors.

- Statements, exceptions, distinction notes, and retirement responses remain intact.

- No silent input truncation or partially returned guideline records.

- Evaluation data is excluded from ingestion.

- Required coverage is reconciled, and incomplete work is reported honestly.

- Retrieval traces and cost accounting include completion and fallback.

- Loading a prepared vector bundle performs no document re-embedding.

Proposed experimental targets are a 25 percent reduction in total measured review cost with no slower median completion time, plus a stretch target of 20 percent faster median completion. These targets are planning defaults, not observed results. Freeze them before the final comparison.

Quality takes priority. Require no new misses on the agreed critical regression fixtures and no material deterioration in defect recall or finding precision on the held-out set. Define the tolerated margin and sample requirements in the protocol before the final run; two percentage points is a possible starting margin only if the dataset can support evaluating it. If the evidence cannot distinguish acceptable performance from meaningful degradation, classify the outcome as inconclusive and retain experimental status.

An efficiency improvement in one metric with a material loss in another should be reported as a tradeoff. Do not promote solely because the initial prompt is smaller or retrieval recall looks high.

## Repository changes

| Location | Planned change |
| --- | --- |
| `docs/plans/qdrant-guideline-retrieval.md` | Repository copy of the implementation plan |
| `docs/adr/0001-guideline-retrieval.md` | Architecture and scope decisions; confirm numbering before implementation |
| `docs/retrieval.md` | Build, load, use, refresh, rollback, and troubleshooting guide |
| `docs/ai-integration.md`, `docs/tool-support.md` | Explain experimental retrieval and preserved review semantics |
| `scripts/build_dist.py` | Generate retrieval manifest and the matching full-model key |
| `scripts/validate.py`, `scripts/check_coverage.py` | Validate manifests, source identity, and retrieval coverage |
| `templates/tool_integration.md.j2` | Update generated tool documentation where needed |
| `schemas/retrieval_manifest.schema.json` | Generated-source manifest contract |
| `schemas/retrieval_response.schema.json` | Tool response and provenance contract |
| `schemas/review_coverage.schema.json` | Scope, completion, assessment, and delivery states |
| `schemas/retrieval_eval_case.schema.json`, `schemas/retrieval_eval_run.schema.json` | Fixture and run contracts |
| `dist/retrieval_manifest.json` and existing generated exports | Regenerated outputs under the additive schema release |
| `integrations/retrieval/pyproject.toml` and lockfile | Optional runtime, MCP, and evaluation dependency sets |
| `integrations/retrieval/src/sccg_retrieval/` | Catalogue, chunking, embedding, indexing, search, CLI, and MCP modules |
| `integrations/retrieval/tests/` | Contract, failure, index, and tool tests |
| `integrations/retrieval/configs/` | Explicit embedding and search configurations |
| `evals/retrieval/` | Public synthetic fixtures, labels, suite manifests, configurations, and runner documentation |
| `.github/workflows/retrieval-tests.yml` | Deterministic retrieval contract tests and local integration smoke test |
| `.github/workflows/retrieval-eval.yml` | Explicitly triggered model evaluation with a spend limit |
| `.gitignore` | Local databases, model caches, prepared bundles, and raw runs |

Keep a single implementation of the retrieval library. CLI commands, MCP tools, and evaluation runners call it rather than implementing separate search logic. Run paid review experiments through a provider adapter configured to match the baseline; a second provider is unnecessary until it answers a concrete compatibility need.

## Pull request sequence

### PR 1 Establish the contract and experiment

Add the plan, ADR, tool/coverage specifications, initial fixture schemas, and experiment protocol. Define the baseline accurately and reserve final test cases before tuning. Confirm the scope of the optional integration package.

Exit condition: an implementer can identify the three tools, source of truth, expected review semantics, metrics, and deferred work without inventing a second architecture.

### PR 2 Generate the manifest and implement canonical lookup

Add the additive schema release, generated manifest, mirrored full-model key, source checksums, and catalogue adapter. Implement exact-ID lookup, retirement responses, and profile resolution. Regenerate all affected outputs.

Exit condition: source identity and profile scope validate; exact fetch returns canonical text; unknown and retired IDs have explicit outcomes; unchanged builds remain deterministic.

### PR 3 Build and load prepared Qdrant indices

Implement tokenizer-aware section construction, explicit embedding configuration, index fingerprints, Qdrant local storage, validation, export, and load. Add compatibility checks and staged promotion.

Exit condition: all active guidelines are represented; no text silently truncates; a second environment loads a prepared bundle without document embedding and returns the same canonical records.

### PR 4 Add search and the read-only MCP interface

Implement batched queries, profile/pass filtering, unique-guideline ranking, canonical hydration, exact fetch, response budgets, and explicit errors. Add stdio MCP transport and a small usage example.

Exit condition: the same queries through the library and MCP produce equivalent guideline identities and provenance; review tools cannot mutate the corpus; unrecovered failures cannot appear as complete clean reviews.

### PR 5 Establish retrieval quality

Run the retrieval-only suite with lexical and semantic controls. Inspect misses, long-record coverage, confusing neighbours, result duplication, and filter behaviour. Select one documented candidate configuration using development data.

Exit condition: hard correctness gates pass and the candidate retrieves the guidance needed for the development cases at a manageable payload size. Record deficiencies rather than tuning labels to make the retriever pass.

### PR 6 Run the controlled review experiment

Implement A, B, and C in the reference runner with the same model, case data, and existing pass structure. Add complete usage accounting and coverage completion. Run the pilot, select a candidate, and then perform the frozen evaluation.

Exit condition: publish a reproducible result with scope, configuration, quality, cost, latency, uncertainty, fallback rate, and failure analysis. Conclude proceed, revise, or inconclusive.

### PR 7 Prepare the experimental integration release

Prepare the selected bundle, manifest, usage and migration guide, and an Assurance Forge integration example. Enable explicit opt-in use. Publish through the project's authorized release workflow when the release criteria are met; otherwise leave a reproducible release candidate. Default adoption is a separate consumer change supported by the results.

Exit condition: a consumer can obtain the bundle, run the MCP service, reproduce a documented review, identify the exact source/index used, and revert to the existing workflow.

The dependency order is PR 1 through PR 4, followed by retrieval selection in PR 5, review evidence in PR 6, and release in PR 7. Fixture authoring can proceed alongside implementation after the evaluation protocol is fixed. Release preparation and documentation can proceed while an external evaluation dependency is unavailable; do not claim release qualification until the missing evidence exists.

## Verification and CI

Retain the repository's normal commands:

```bash
python scripts/build_dist.py
python scripts/build_site.py
python scripts/check_coverage.py
python scripts/validate.py
```

The existing workflow also rejects changed or untracked generated outputs after regeneration. Preserve that behaviour. [Source: validation workflow](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/.github/workflows/validate-and-sync.yml).

Ordinary pull-request CI should run schema checks, deterministic generation, exact-lookup and retirement tests, scope filters, manifest compatibility, no-truncation checks, bundle loading, and a local Qdrant integration smoke test. Most unit tests can use a deterministic fake embedder; one pinned real-model smoke test verifies the actual embedding/tokenizer integration. Arrange model availability explicitly and cache verified downloads; do not silently skip the real-model check when the cache is absent.

Model-dependent review evaluations run manually or through an explicitly triggered workflow with a configured spend cap. They should not consume paid API budget on every pull request.

Maintain focused failure tests for partial index builds, stale manifests, mismatched same-dimension embedding models, failed tool requests, unknown/retired IDs, out-of-pass findings, budgets, and the distinction between no review and no findings.

## Later improvements

After the initial evidence is available, consider role-sensitive case-context retrieval, hybrid lexical and dense search, a reranker, fewer review passes, alternative reviewing models, incremental review after edits, and hosted Qdrant. Evaluate each against the accepted baseline separately.

Retrieval hints or additional examples should be added to canonical content only when they improve the guidance itself. Do not rewrite guidelines, published examples, or labels simply to improve benchmark scores.

The first milestone is deliberately concrete: a local agent starts with a small prompt, searches a prepared SCCG index, receives exact versioned guidelines, and produces findings whose coverage, quality, cost, and time can be compared with the existing published workflow.

## Sources

- [SCCG repository baseline](https://github.com/lasrod/safety-case-core-guidelines/tree/97bd90be5c209f3e0512736e9d756ca4406b4e9a)

- [SCCG contribution and versioning rules](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/CONTRIBUTING.md)

- [SCCG AI integration guidance](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/docs/ai-integration.md)

- [SCCG tool-support contract](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/docs/tool-support.md)

- [SCCG review profiles](https://github.com/lasrod/safety-case-core-guidelines/blob/97bd90be5c209f3e0512736e9d756ca4406b4e9a/docs/review-profiles.md)

- [Qdrant MCP server](https://github.com/qdrant/mcp-server-qdrant)

- [Qdrant FastEmbed guide](https://qdrant.tech/documentation/tutorials-basics/generate-embeddings-fastembed/)

- [Qdrant search](https://qdrant.tech/documentation/search/)

- [Qdrant collection aliases](https://qdrant.tech/documentation/manage-data/collections/)

- [Ed Donner FDE course retrieval lab](https://github.com/ed-donner/undercover/blob/main/labs/week2day2.ipynb)
