---
title: Tool integration
description: How to build SCCG reviews, pre-checks and writing help into a tool.
---

# Tool integration

This guide follows the order in which you build an integration. If you are new to SCCG, do [Start here](docs/start-here.md) first. It gets one review working. Every profile, package and field is in the [lookup](docs/lookup.md).

## The files

| File | Use it to |
| --- | --- |
| [sccg.full.json](dist/sccg.full.json) | Load everything: guidelines, profiles, packages, pre-checks and writing help. |
| [data_package_payloads.schema.json](dist/data_package_payloads.schema.json) | Check what you send. |
| [review_result.schema.json](dist/review_result.schema.json) | Check what you store. |

The first file is called the catalogue. Names in `code` below are keys in it.

Some of its texts are written to be sent to the reviewer, such as `review_result.instruction`. Send them word for word. A paraphrase becomes your own rule and drifts from SCCG.

## Choose the profile

Map each of your element types to an entry in [`element_types`](docs/lookup.md#element-types). Map by meaning, not by wording, and keep showing users the names they know. Use `Unknown` if the source gives no type. If it gives one that has no match, use `Other` and put the original name in `source_type`.

An entry with an `element_role` can be reviewed, and exactly one profile has it in `applies_to`. So the selected element decides the profile, and the user does not have to choose. Entries without a role, such as module references, only appear around the selected element.

If your model is neither GSN nor CAE, map it to the roles. Profiles, packages and repairs all use the same ones.

### Check a claim against its evidence

One review covers one element. To check that a claim is supported by its evidence, run:

1. **A claim review.** It judges the claim's wording and scope, and whether its support is enough as a whole.
2. **An evidence review of each evidence element under the claim,** directly or through a strategy. It judges that item against the claim it supports.

No package carries the cited document itself. Someone still has to open it and check that its results say what the argument relies on.

## Collect the packages

A profile lists the packages to send in `required_data` and `optional_data`. Each [profile's picture](docs/lookup.md#profiles) shows where they come from. Only the selected element is mandatory.

Each package's `description` is the exact rule for building it. These are easy to get wrong:

- **Three packages look at support, in different ways.** `PARENT` is what the element is directly attached to, which can be a strategy. `SUPPORTED_CLAIMS` goes up from evidence, past strategies, to what it is used to establish: the first claim, challenge or justification on each branch. `EVIDENCE_PATH` goes down from a claim to all its evidence.
- **Context and challenges are not children.** `CHILDREN` holds only what is linked as support, including any strategy.
- **An argument is not a tree.** An element can have several parents, and links can form a loop. Stop when you come back to an element, but keep every route that leads to it.
- **Build direct and inherited context separately.** The same item can belong in both. `through` says which parent an inherited item comes by, because two parents can have different scopes.
- **Keep links you cannot follow.** If a citation leads to a module you do not have, send the element that cites it with `citation_unavailable`. Dropping it would make the claim look unsupported.

[Architecture & rationale](docs/architecture.md) explains these with examples. Test your packages with the [conformance cases](conformance/README.md).

Collect everything from one snapshot of the case. If the case changes during a review, start a new one.

Use ids that are unique across modules. If one id has two different texts or types, report an error before the review. Two elements with the same text are still two elements.

## Say what is missing

When you perform a review, give every package in the profile a state. Otherwise a reviewer may take "the tool cannot look" for "the case has nothing".

| State | Meaning |
| --- | --- |
| `available` | Supplied in full, with something in it. |
| `empty` | You looked, and the case has nothing there. The reviewer may rely on this. |
| `partial` | You left items out, or could not check some. |
| `not_implemented` | Your tool has no source for it. This is normal, even for a required package. |
| `withheld` | The data exists, and you chose not to share it. |

Long lists have a limit, `max_items`. Send the first items in the published order, and count the rest:

```json
{
  "package_availability": {
    "EVIDENCE_PATH": {"state": "partial", "omitted": {"path_elements": 101, "evidence_items": 200}}
  }
}
```

If the limit or a failed check leaves a list with no items, send `[]` with its count. Leave out an optional field your tool does not support: an empty list would say that you looked. Run pre-checks on the whole case, before you cut anything.

The limits are maximums. Measure the whole request, with its instructions, against what your model accepts. If it is too long, send shorter lists and count what you left out. If it still does not fit, mark the pass `failed`, which makes the review `incomplete`. Never cut the text in the middle.

A search can be limited too, for example in a glossary. Use `partial` and count the items you did not check. Use `empty` only after a complete search.

## Send the request

Send the reviewer:

1. The packages, and the state of each.
2. The profile's guidelines, with their `distinguish_from` notes. The notes say which of two similar guidelines to cite, so that two reviews cite the same one.
3. `review_result.instruction`, and the `assessment_codes` with their meanings.
4. `when_unavailable`, and `when_partial` if a package is partial.
5. The profile's `data_rationale` for the packages you send. It says what each is for. Always include it for `EVIDENCE_PATH` in a justification review and `INHERITED_CONTEXT` in a challenge review.

Send every guideline in the profile. Picking them by search or similarity drops ones the review needs.

### Passes

A profile with `review_passes` splits its guidelines by question. Only the claim profile has them, because it has the most guidelines. You can send the whole profile in one request, or one request per pass. Every pass gets the same packages, cut in the same way. With passes, similar guidelines stay together, so reviewers confuse them less. Add `review_pass_instruction` to each, with its `{question}` filled in.

When you merge the passes, follow `review_pass_merge`: drop any finding under a guideline that is not in the pass. If a pass fails, the review is incomplete.

Passes cost more, because each request repeats the packages. One vendor measured about 47% more input for a claim.

## Review results

The reviewer returns the assessments. Your tool builds the rest of the result, because only it knows what was sent.

Each guideline gets one assessment:

| Code | Meaning |
| --- | --- |
| `finding` | The guideline is not met. One or more findings say why. |
| `no_finding` | Nothing was found with the data supplied. This does not mean the element conforms. |
| `not_applicable` | The guideline does not fit this element as written. |
| `cannot_judge` | The data was not enough. Names the package and the reason. |

- **Record package states once,** in `package_availability`, from what you sent. Never copy them from the reviewer's answer.
- **Reject repeated keys in the JSON** when you parse it. Most parsers silently keep only the last one.
- **Reject a guideline assessed twice in a pass,** even if the answers agree. Put several defects under one guideline in that assessment's `findings`.
- **Mark a pass `failed`** if any of its guidelines has no assessment. Give the reason and keep what it returned, but do not count it as reviewed.
- **Mark the review** `complete` when every pass completed, and `incomplete` when one failed. A complete review can contain `cannot_judge`.
- **Use `not_performed`** when the selected element itself is not available. Do not call the reviewer. Give the reason and no passes. Only the selected package needs a state.

Check the result with the schema of the same `sccg_version`. Keep that schema for as long as you keep the result, and do not relabel an old result with a new version. The schema cannot tell whether the states and counts match what you sent, so check that in your tool. Show users the packages that were missing or partial, even if no assessment mentions them.

[Start here](docs/start-here.md#a-complete-example) has a complete result, and the code to check it.

## Pre-checks

Pre-checks find likely problems without an AI. Each of the `prechecks` is in the [lookup](docs/lookup.md#pre-checks).

- **`fires_when` is the definition.** If your check answers a different question, do not use the SCCG id for it. People would believe SCCG's check had run.
- **A hit is a candidate, not a finding.** Show its `interpretation` text with it. If you tell the reviewer that a check was clear, send the text then too: clear does not mean that the guideline is met.
- **Match words as `marker_matching` says.** It covers English and Japanese.
- **Use the published `markers` and `thresholds`.** If a guideline has none, do not make up your own. Propose one here, so that two tools do not apply different rules under one id.

A guideline's `suggested_checks` are ideas for checks you could build. Only those also in `prechecks` have a full definition.

Each guideline has a bad and a good example. They are good test cases, but a check covers only part of its guideline, so it can be silent on a bad example.

## Help while writing

A problem is cheaper to avoid than to find in a review.

| Where | Use |
| --- | --- |
| An AI's system prompt, or an MCP server's instructions | `authoring_guidance.core_rules`: short rules, chosen because they are broken most often while writing. |
| Advice for one kind of element | `authoring_guidance.element_rules`: the guidelines it will be reviewed against. |
| A single rule on request | `guidelines`, by id. |
| The result of a save or edit | A guideline's `tool.markers`, `tool.thresholds` and `tool.repair`. |

The core rules are a selection. Do not present them as the whole of SCCG.

## What your tool may say

- **Quote and cite.** Use `short_rule` or `statement` as written, with the guideline id and the `sccg_version`.
- **Say what was checked.** No findings means that nothing was found, not that the argument is sound. List the checks that ran, and the guidelines that were not judged.
- **Do not call a mechanical result SCCG conformance.** Most guidelines need a reader.
- **Offer repairs. Do not apply them.** `tool.repair` describes a repair, and the author decides.
- **Say who reviewed.** An AI that reviews its own text is not an independent reviewer.
- **Rank findings on your own basis, and say so.** SCCG gives no severity, because it depends on the place in the argument.

## Versioning and compatibility

| Version | Covers | When it changes |
| --- | --- | --- |
| `schema_version` | File names, keys and fields | A new major may need code changes. A minor only adds. |
| `sccg_version` | Guidelines, examples, profiles, checks and the texts you send | Whenever any of them changes. |

Check only the major of `schema_version`. Within a major, these stay stable: file names, top-level keys, the ids of guidelines, profiles, packages and checks, what each pre-check means, and the examples. A retired guideline keeps its id, and `retired_guidelines` says what replaced it.

If you send the catalogue's texts as they are, you get content changes without changing code. If you rebuilt one in code, such as a pre-check, read the [changelog](CHANGELOG.md) for each `sccg_version`. Update the catalogue, both schemas and any cached prompts together.

Pin a release, either by downloading its files or with a submodule at its tag. Both give the same bytes. To check that a downloaded file came from this repository:

```
gh attestation verify sccg.full.json --repo lasrod/safety-case-core-guidelines \
  --signer-workflow lasrod/safety-case-core-guidelines/.github/workflows/release.yml \
  --source-ref refs/tags/<version>
```
