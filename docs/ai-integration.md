# AI, Agent, and MCP Integration

AI-oriented consumers should prefer generated files in [dist/](../dist/) rather than authored YAML. The published guidance for integrators is [tool-integration.md](../tool-integration.md); this page is the short form.

## Two moments, not one

SCCG's review workflow assumes a tool asking for a judgment about an element that already exists. A tool with an AI assistant, an agent integration, or an MCP server also serves the moment where an author or a model is *writing*. A tool that carries SCCG only into review corrects at review time what it could have prevented at authoring time.

## Which file for which job

Everything below is a section of [dist/sccg.full.json](../dist/sccg.full.json), the one published catalogue.

- `authoring_guidance` is the authoring-time set. `core_rules` is the condensation to carry in session or system instructions — one imperative line per guideline, each with its id, every guideline family represented. `element_rules` says which review profile an element of each role will be judged under, so the guidance a tool gives while writing is drawn from the criteria the review will apply.
- `guidelines` has one entry per guideline, addressed by its `id`, for a client that re-reads a single rule.
- `review_profiles`, `data_packages` and `prechecks` are the review workflow model.

The catalogue carries a `document` block with the title, purpose, and licence, alongside top-level `schema_version` and `sccg_version`, so a tool can say what it is quoting.

## Rules of the road

- Quote `short_rule` or `statement` verbatim and cite the guideline id. A paraphrase becomes the tool's rule and drifts from SCCG.
- Validate the assembled result against [review_result.schema.json](../dist/review_result.schema.json) for the catalogue version used. Carry `sccg_version` on the result and record package states and any omitted counts in [`package_availability`](../tool-integration.md#review-results).
- Report which checks ran. An empty finding list means the checks that ran found nothing, not that the argument conforms.
- Treat pre-checks and markers as candidate signals, and carry each pre-check's `interpretation` text through to the reader.
- Never present a mechanical result as SCCG conformance. Most of SCCG can only be judged by a reader.
- Offer the repair in `tool.repair` rather than applying it; the author decides.
- Report data package availability honestly, using the published states. A review told nothing assumes the data does not exist.
- Use published `markers` and `thresholds` rather than inventing word lists. Where a guideline has none, treat it as judgment-level.
- Record who performed a review. An agent reviewing argument it wrote itself has not produced an independent review.
- Give a review every guideline of its profile. Selecting guidelines by similarity or keyword search drops ones the review needs.
