# AI, Agent, and MCP Integration

AI-oriented consumers should prefer generated files in [dist/](../dist/) rather than authored YAML. The published guidance for integrators is [tool-integration.md](../tool-integration.md); this page is the short form.

## Two moments, not one

SCCG's review workflow assumes a tool asking for a judgment about an element that already exists. A tool with an AI assistant, an agent integration, or an MCP server also serves the moment where an author or a model is *writing*. A tool that carries SCCG only into review corrects at review time what it could have prevented at authoring time.

## Which file for which job

- [dist/authoring_guidance.json](../dist/authoring_guidance.json) is the authoring-time set. `core_rules` is the condensation to carry in session or system instructions — one imperative line per guideline, each with its id, every guideline family represented. `element_rules` says which review profile an element of each role will be judged under, so the guidance a tool gives while writing is drawn from the criteria the review will apply.
- [dist/ai_rule_export.jsonl](../dist/ai_rule_export.jsonl) and [dist/sccg.rules.jsonl](../dist/sccg.rules.jsonl) carry one guideline per line, for retrieval or for addressing a single rule by id.
- [dist/sccg.compact.json](../dist/sccg.compact.json) is the whole catalog without the authoring-source detail, for a client that loads the rules once.
- [dist/vectorstore_manifest.json](../dist/vectorstore_manifest.json) describes recommended files, metadata fields, and chunking.
- [dist/sccg.full.json](../dist/sccg.full.json) is the complete normalized model, including review profiles, data packages, pre-checks, and the authoring set.

Every tool-facing JSON file carries a `document` block with the title, purpose, and licence, alongside top-level `schema_version` and `sccg_version`, so a tool that loads only one registry can still say what it is quoting. The JSONL exports carry both versions on every row instead, since each row stands alone.

## Rules of the road

- Quote `short_rule` or `statement` verbatim and cite the guideline id. A paraphrase becomes the tool's rule and drifts from SCCG.
- Carry `sccg_version` into findings, so a result can be reproduced later.
- Report which checks ran. An empty finding list means the checks that ran found nothing, not that the argument conforms.
- Treat pre-checks and markers as candidate signals, and carry each pre-check's `interpretation` text through to the reader.
- Never present a mechanical result as SCCG conformance. Most of SCCG can only be judged by a reader.
- Offer the repair in `tool.repair` rather than applying it; the author decides.
- Report data package availability honestly, using the published states. A review told nothing assumes the data does not exist.
- Use published `markers` and `thresholds` rather than inventing word lists. Where a guideline has none, treat it as judgment-level.
- Record who performed a review. An agent reviewing argument it wrote itself has not produced an independent review.

For retrieval, chunk JSONL files one guideline per line, and preserve `id`, `category`, `title`, `short_rule`, `statement`, `rationale`, `review_prompts`, `references`, and `tool` metadata so results stay traceable to guideline IDs.

## Experimental sectioned retrieval

[dist/retrieval_manifest.json](../dist/retrieval_manifest.json) describes a finer-grained option: several labelled sections per guideline (criterion, rationale, review questions, an example of a defect, an example of an acceptable argument, distinction notes, tool guidance), each embedded with the guideline id and title, so a bad example is never indexed as an instruction. A section match selects a guideline; what the reviewer receives is the whole canonical record.

The optional package [integrations/retrieval/](../integrations/retrieval/) implements it with a prepared Qdrant index and a read-only MCP server of three tools: `sccg_get_review_profile`, `sccg_search_guidelines`, and `sccg_get_guidelines`. It is experimental and opt-in until its evaluation supports more; [docs/retrieval.md](retrieval.md) explains how to build, load, and use it, and what it reports.

Retrieval changes how guidelines are delivered, not what a review means. In particular:

- A guideline is assessed only when its record was delivered and the reviewer judged it. Delivered is not assessed, and not fetched yet is a retrieval state, never relabelled `empty` or `withheld`.
- A full-profile review that leaves expected guidelines unassessed is incomplete, not clean. The coverage record says which ids were expected, assessed, and not assessed.
- A neighbour fetched to read a distinction note, outside the pass or profile under review, does not authorise a finding under its id.
- The published availability rule, `when_unavailable`, `review_pass_instruction`, and `review_pass_merge` apply unchanged.
