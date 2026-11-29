# ADR 0001: Retrieving guidelines by similarity for review is rejected

- Status: rejected, 2026-11-29
- Experiment: [#23](https://github.com/lasrod/safety-case-core-guidelines/pull/23), closed without merging; the branch `guideline-retrieval` keeps the implementation and its evaluation

## Question

A review currently delivers every guideline its review pass carries. In a
`claim_review` that is 33 guidelines over four passes. The idea was that a
reviewing model could instead start from short instructions and the case, and
search a prepared index for the guidelines it needs. That might reduce review
cost and time without losing quality.

## What was tried

[#23](https://github.com/lasrod/safety-case-core-guidelines/pull/23) built the whole stack, so the question could be measured rather than argued:

- a generated retrieval manifest;
- Qdrant indexes with a pinned embedding model, and a BM25 ranker beside it;
- three read-only MCP tools that kept pass scope and always returned whole
  canonical records;
- a review coverage record;
- retrieval and review evaluation runners.

## What was measured

**Retrieval delivered too few of the right guidelines.** A pre-registered,
held-out check used 45 rule probes, kept in a private evaluation repository.
Each probe is an argument fragment written to break one guideline. For each, the
reviewed element's text was searched within the pass that owns that guideline.

| Ranking, five results | Target returned | Chance |
| --- | --- | --- |
| BM25, the selected candidate | 29 of 45 | 0.571 |
| `all-MiniLM-L6-v2` semantic search | 35 of 45 | 0.571 |

The threshold set before the run was 0.75. Most misses were guidelines that a
review finds on every run when the whole pass is sent.

BM25 had scored 1.000 on this repository's development cases. Those cases were
written as reviewer queries, in the guidelines' own vocabulary. An element is
written in its domain's vocabulary, and that is what a review starts from.

**There was little to save.** Recorded reviews of the same probes, delivered by
pass, give this breakdown:

- output, including reasoning, was over 80 % of the cost;
- 93 % of the input was read from the prompt cache.

Retrieval only shrinks the guidelines, which are cached input, and it adds
tool-call round trips. Even with perfect recall, it could save a few percent at
most.

**Passes already do what retrieval was meant to do.** A pass holds eight or nine
guidelines. Retrieving eight finds nearly every target, but eight is nearly the
whole pass.

## Decision

Deliver a review by pass, as [dist/review_profiles.json](../../dist/review_profiles.json) publishes it. SCCG does not recommend retrieving guidelines by similarity for review.

- [dist/vectorstore_manifest.json](../../dist/vectorstore_manifest.json) is deprecated. It stays published, unchanged, until the next `schema_version` major, so that no consumer breaks.
- The JSONL exports stay, for loading the rules and for addressing one guideline by id.
- Nothing from #23 enters the published contract.

## Consequences

- For a tool that wants a review to cost less or finish sooner, the levers are
  on the output side:
  - reasoning effort per pass;
  - the size of the response;
  - not citing one defect under two guidelines;
  - not reviewing an unchanged element again;
  - running the passes in parallel.
- Two ideas from the experiment remain useful to tools, independent of
  retrieval:
  - a review record that keeps delivered, assessed, and completed apart, so an
    incomplete review is never shown as clean;
  - a guideline read from outside the current pass serves only to interpret,
    and cannot carry a finding.

## When to reconsider

Revisit this only if the conditions behind it change:

- passes grow far beyond eight or nine guidelines;
- guideline input becomes a large share of review cost;
- a question arises that is not about delivering guidelines at all, such as
  finding related elements in a large case.

A new attempt should be measured on element text, not on queries written in the
guidelines' vocabulary.
