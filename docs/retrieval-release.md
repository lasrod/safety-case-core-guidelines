# Experimental retrieval: release candidate 0.1.0rc1

**Status: release candidate, not published.** Nothing here is a GitHub release, and no consumer default changes. The deterministic release gates are met; the review evaluation that would justify more than opt-in use has not been run (see [Release criteria](#release-criteria)). The repository has no release workflow or tag convention yet, so publishing would also need the maintainer to authorise one.

How to build, load, and serve is in [docs/retrieval.md](retrieval.md); the design is [ADR 0001](adr/0001-guideline-retrieval.md).

## What the candidate is

| | |
| --- | --- |
| Package | `sccg-retrieval` `0.1.0rc1` in [integrations/retrieval/](../integrations/retrieval/), locked by `uv.lock` |
| Content and contract | SCCG `0.10.0`, contract `3.2.0`, `catalog_id` `8927c51cbd21653c2bdb68541ef250df8b894377bfae7f35e60721c44d73589a` |
| Retrieval contract | `0.1.0`; retrieval format `1.0.0`; index format `1.0.0` |
| Embedding | `sentence-transformers/all-MiniLM-L6-v2` via FastEmbed, artifact `Qdrant/all-MiniLM-L6-v2-onnx` at `d13954661f83248295ba75c1ed411eef3b7b936e`, identity `edb2df07691e2b49e80b5996035caa447799e2b15284ef6c6ee52664106611c4` |
| Built from | commit `7819f69404e5f522180dd66a562c8f5a2a122e19`, with `dist/` unmodified |

Two prepared bundles:

| Bundle | Role | Chunking | Points | Search config | Archive sha256 |
| --- | --- | --- | --- | --- | --- |
| `sccg-0.10.0-14c560a97d614c04.sccg-bundle.tar.gz` (548 KB) | Candidate selected on dev | `sccg-record-windows@1.0.0` | 126 | [lexical.json](../integrations/retrieval/configs/search/lexical.json) | `8d7dd7202c7e53d3635b8ee43f5ef81e2237d9852888f020550017fedf459a73` |
| `sccg-0.10.0-b02858157ead24f2.sccg-bundle.tar.gz` (1.2 MB) | Planned semantic configuration, secondary | `sccg-sections@1.0.0` | 294 | [default.json](../integrations/retrieval/configs/search/default.json) | `e018ff46272d180fc87507aad48c4fc8ff61c238cd1d93565a69d7001747662d` |

The `index_id` is the identity to compare: it reproduces exactly when the same catalogue, configuration, and vectors are rebuilt (it did, three times, on this machine). The archive checksum identifies one exported file; it also covers the manifest's build time and source commit, so a rebuilt archive has a new checksum but the same `index_id`.

## Reproducing the candidate

```bash
cd integrations/retrieval
uv sync --locked --all-extras
export SCCG_RETRIEVAL_HOME="$PWD/.work/release-0.1.0rc1"
uv run sccg-retrieval fetch-model
uv run sccg-retrieval build --chunking sccg-record-windows        # sccg-0.10.0-14c560a97d614c04
uv run sccg-retrieval build --chunking sccg-sections              # sccg-0.10.0-b02858157ead24f2
uv run sccg-retrieval validate --index sccg-0.10.0-14c560a97d614c04 --with-embedder
uv run sccg-retrieval export --index sccg-0.10.0-14c560a97d614c04 --out bundles
uv run sccg-retrieval export --index sccg-0.10.0-b02858157ead24f2 --out bundles
```

On another platform or runtime, vectors may differ in the last floating-point digits; the index then gets another `index_id`, and its vectors should agree with these within the 1e-5 tolerance the tests use. Use the published bundle where identical vectors matter.

## Using the candidate

```bash
uv run sccg-retrieval load sccg-0.10.0-14c560a97d614c04.sccg-bundle.tar.gz --promote   # verifies the .sha256 beside it
uv run sccg-retrieval serve --search-config lexical
```

The lexical candidate needs no embedding model at query time. The semantic bundle needs `fetch-model` before `serve`, and its index refuses any other query embedder.

## Migration guide for a consumer

1. **Nothing to change to stay as you are.** Contract `3.2.0` is additive: one new file, `dist/retrieval_manifest.json`, and one new key, `retrieval`, in `dist/sccg.full.json`. A consumer checking the `schema_version` major keeps working.
2. **Opt in per review.** Put retrieval behind a flag, as the [integration example](../integrations/retrieval/examples/assurance_forge/README.md) does with `SCCG_RETRIEVAL_EXPERIMENTAL=1`. Keep the published workflow as the path taken when the flag is off.
3. **Keep the consumer's responsibilities.** Map your element types onto SCCG element names by `element_role`, resolve the profile from the selected element, and build every package of the profile under its published field names, with availability by the published rule. Report packages you have no source for as `not_implemented` and deliberately unshared ones as `withheld`.
4. **Pin the index.** Resolve `index_id` once at the start of a review (`sccg_get_review_profile` returns it) and pass it on every call. Store it, `sccg_version`, and the `catalog_id` with the findings.
5. **Store the coverage record with the findings.** It says which guidelines were assessed and how each was delivered, which were not assessed, whether a pass failed or was retried, whether the full-workflow fallback ran, and which packages were unavailable. Present an `incomplete` or `not_performed` review as such, never as a clean one.
6. **Fall back rather than report a partial review.** `run_review_with_fallback` runs retrieval with coverage completion and, if that cannot complete, the published workflow, counting the cost of both.
7. **Revert** by turning the flag off and stopping the server. Nothing else in the consumer depends on retrieval, and retained indexes can be deleted from the work directory.

## Release criteria

| Gate (PROTOCOL.md section 7) | Status | Evidence |
| --- | --- | --- |
| Existing validation and generated-output checks | Met | `python scripts/validate.py`; regeneration leaves no diff |
| Every indexed guideline resolves to its pinned record | Met | `validate_index` checks every payload's record hash against the catalogue; `test_index.py` |
| Profile, pass, version, and index filters enforced | Met | `test_service.py`; `qdrant_filter_enforced` check; zero filter violations in every evaluation configuration |
| Explicit errors for unknown ids and incompatible embedders | Met | `test_service.py`, `test_index.py::test_same_dimension_different_identity_is_incompatible` |
| Statements, exceptions, notes, retirements intact | Met | `test_catalog.py`, `test_service.py`; required text intact whenever delivered (1.0) |
| No silent truncation, no partial records | Met | `test_chunking.py`, untruncating token counter, budget tests |
| Evaluation data excluded from ingestion | Met | `test_evaluation.py::test_no_evaluation_text_enters_the_corpus`; bundle loader refuses foreign members |
| Coverage reconciled, incomplete work reported | Met | `test_coverage.py`, `test_review_runner.py` |
| Traces and cost include completion and fallback | Met | `test_review_runner.py`, `test_af_example.py` (verified offline) |
| Loading a bundle embeds no document | Met | `test_index.py::test_bundle_round_trip_embeds_nothing`; `documents_embedded: 0` |
| No new critical misses; recall and precision non-inferior; cost and time targets | **Not evaluated** | Blocked: no credential, no authorised budget, no adjudicated cases ([results](../evals/retrieval/results/README.md)) |

Because the last gate is not evaluated, the candidate supports only explicit, experimental opt-in. It is not a basis for changing any consumer's default.

## Publishing, when it is authorised

Once a maintainer authorises a release, attach both bundles and their `.sha256` files to a pre-release named for the package version, with these notes, for example:

```bash
gh release create sccg-retrieval-v0.1.0rc1 --prerelease --title "sccg-retrieval 0.1.0rc1 (experimental)" \
  --notes-file docs/retrieval-release.md bundles/*.sccg-bundle.tar.gz bundles/*.sha256
```

This has not been run.
