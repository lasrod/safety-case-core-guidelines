---
title: Architecture & rationale
description: Why SCCG asks for these facts and where the decisions belong.
layout: default
---

## Design principles

A report can be relevant to one claim and inadequate for another. How much of the safety case should a reviewer see to tell the difference?

SCCG starts with **one selected element**. A tool reconstructs the relationships needed to review it. A reviewer judges the argument those relationships express. The result records both what the reviewer concluded and how much of the review was possible.

Three principles guide the design.

- **Choose questions by role.** A GSN Solution and CAE Evidence can play the same role. A review profile associates that role with a set of guidelines, regardless of the labels in the editor.
- **Request bounded context.** Each data package answers a particular question about the selected element. Keeping those questions separate makes it possible to tell which facts are missing when a tool cannot supply one package.
- **Keep judgments traceable.** Record the selection, versions, assessed guidelines and limits of the review. A later reviewer needs to distinguish an inaccessible record from a record that was inspected and found inadequate.

Start with the [review walkthrough](review-approach.md) to see these principles in use. This guide explains decisions in [SCCG 0.15.0, contract 5.1.0](https://github.com/lasrod/safety-case-core-guidelines/releases/tag/0.15.0). Use the [integration guide](../tool-integration.md#data-package-fields) for field definitions and the [migration guide](assurance-forge-migration.md) for adapter changes.

## Architecture and responsibilities

| Who | Decision | Why it belongs there |
| --- | --- | --- |
| Safety case author | State the claim, its scope and which evidence supports it. | A link tells a reader which inference the author intends. It cannot establish that the inference is sound. |
| SCCG maintainer | Define the guidelines, select the questions for each role and specify the facts each review needs. | A shared catalogue lets two tools ask the same questions about equivalent GSN and CAE elements. |
| Integrating tool | Resolve links, assemble the packet, run pre-checks and account for omissions and completed passes. | The tool has the source graph and knows what it actually sent. |
| Reviewer, human or model | Decide what follows from the supplied facts, explain defects and identify blocked judgments. | A reviewer can assess relevance and adequacy even when a mechanical check can only establish that a reference exists. |

The **catalogue** is shared across reviews. A **packet** is the input for one selected element. A **result** records assessments against that selection. A profile connects the three by naming the applicable guidelines and data packages.

```text
Authored YAML ── build and validate ──→ versioned catalogue and schemas
                                                 │
                                       select a review profile
                                                 ↓
Case snapshot + selected ID ──→ tool assembles the packet and runs checks
                                    │                         │
                           supplied facts             package states
                                    ↓                         │
                          reviewer assessments                │
                                    └──────────→ tool validates and
                                                 records the result
```

The [catalogue](../dist/sccg.full.json) carries the wording and assignments. The [packet schema](../dist/data_package_payloads.schema.json) checks local shapes. The [result schema](../dist/review_result.schema.json) checks assignments and coverage. A valid result can still contain a mistaken judgment. A valid packet can still omit a link the source graph contains. That is why the project tests graph traversal separately from review quality.

## Two views of the shared report

[![GI and GO both cite E directly. GO also cites E2. Each latency claim sits below its testing strategy and both share justification J.](../assets/illustrations/shared-evidence.svg)](../assets/illustrations/shared-evidence.svg)

*E and J each appear twice, once per use. Open the figure to enlarge it. The [editable Assurance Forge case](examples/shared-evidence/shared-evidence.sacm.xmi) accompanies the [walkthrough](review-approach.md#read-the-case). Follow the links from E back to its users.*

Why stop at GI and GO? These claims specify the 80 ms bound that the report is being used to establish. Continuing past the testing strategies to TI and TO would lose that detail. Conversely, selecting GO and following its support down reveals both the report and the outdoor log.

The [conformance fixture](../conformance/cases/supported-claims-shared-report.json) tests a different arrangement. It puts the strategies **between** the latency claims and the reports. Assurance Forge requires goals under strategies in GSN, so the illustration places the strategies **above** GI and GO. The [mapping notes](examples/shared-evidence/README.md) explain the adaptation tracked in [#114](https://github.com/lasrod/safety-case-core-guidelines/issues/114).

| Question | Assurance Forge drawing | Conformance fixture |
| --- | --- | --- |
| Who directly uses E? | GI and GO | SI and SO |
| Which claims does E support first? | GI and GO directly | GI via SI and GO via SO |
| What other evidence directly supports GO? | E2 | None. SO links to E2. |
| Which evidence can GO reach? | E and E2 | E and E2 through SO |

This comparison explains the limits of an empty list. Even a complete inventory of direct evidence cannot rule out support further down the argument.

## From fixture to assessment

The remaining steps use the **conformance fixture**. Its support links run from GI through SI to E and from GO through SO to both E and E2.

1. **Select E.** The tool maps its GSN Solution type to the evidence role and selects `evidence_review`. A CAE Evidence element uses the same profile. The profile fixes which questions apply before the reviewer sees any answer.
2. **Build the packet.** The tool takes a snapshot of the case. `SELECTED_EVIDENCE` identifies E and `EVIDENCE_ITEM` gives its citation. `PARENT` returns SI and SO. `SUPPORTED_CLAIMS` returns GI via SI and GO via SO. `INHERITED_CONTEXT` is empty in this fixture. The tool records the state of each requested package, including optional ones.
3. **Run pre-checks.** The reference implementation finds a section number in E, so the citation precision check stays silent. The control check flags missing metadata. The reviewer can inspect linked controls before deciding whether EV.7 warrants a finding. Conversely, detecting just a date can silence this check while the owner remains unknown.
4. **Judge each use.** Suppose the report measured the required latency indoors. The property is relevant. Extending those results to outdoor operation still needs justification. A reviewer can identify GO as the affected use under LF.5 without disputing GI. A report that measured only power consumption would raise a different question under LF.2. The fixture establishes the routes. These judgments depend on the report and the argument.
5. **Account for the review.** This profile has a single pass covering 18 guidelines. A complete response supplies one assessment per guideline. If a necessary detail is missing, the reviewer can return `cannot_judge` with the supporting package and a reason. The tool can report a completed pass while showing that open question separately.

**Why does GO have an empty list of other direct evidence?** E2 supports SO, one step below GO. The direct list answers a narrower question than “what else supports GO anywhere in the case?” To see the combined support, select GO and inspect its `EVIDENCE_PATH`. This distinction matters even when the packet is complete.

### What a finding would look like

Suppose the author explicitly treats the indoor measurements as representative of all outdoor conditions without explaining why. The following is one illustrative assessment for E. The fixture itself makes no such assertion.

```json
{
  "guideline_id": "LF.5",
  "code": "finding",
  "findings": [
    {
      "concerns": ["GO"],
      "problem": "The outdoor argument extends the indoor measurements to all outdoor conditions without a basis for that extrapolation.",
      "why_it_matters": "The indoor measurements alone cannot establish the 80 ms bound outdoors.",
      "repair": "Narrow the claim to the conditions supported by the tests or supply evidence for the remaining outdoor conditions."
    }
  ]
}
```

The tool retains E as the subject of the review. The reviewer names GO in `concerns` so the author knows which use to revisit. There is one LF.5 assessment for E, even when several uses require separate findings. The link to E2 is visible in the full fixture and falls outside the upward trace from E. The reviewer of E has no basis for saying whether E2 exists or what it proves.

For example, if 17 assessments reach a judgment and one says `cannot_judge`, the tool received all 18 assessments. It can show **one completed pass and one blocked judgment**. If the request times out after 17 assessments, it instead records a failed pass with a reason, an incomplete review and zero guidelines credited from that pass. The retained answers can still help diagnose the failure.

## Why three views of support?

[Issue #78](https://github.com/lasrod/safety-case-core-guidelines/issues/78) and [PR #96](https://github.com/lasrod/safety-case-core-guidelines/pull/96) considered how a reviewer could judge relevance when a strategy sits between a claim and its evidence.

| Design | Consequence for E |
| --- | --- |
| Broaden `PARENT` to include remote claims | SI and GI would appear together even though only SI directly uses E. Consumers would have to reconstruct adjacency. |
| Reverse `EVIDENCE_PATH` | Walking upward without a stopping rule can reach a top-level safety claim. It would be easy to fault a latency report for failing to establish the whole safety case. |
| Keep `PARENT` immediate and add `SUPPORTED_CLAIMS` | Follow each branch to the first assertion the item helps establish. Preserve every route to that assertion through `via`. |

LF.2 asks whether the premise bears on the immediate assertion. An indoor test might measure response time precisely yet say nothing about a higher claim concerning mechanical strength. Choosing the wrong assertion would change the relevance question before the reviewer even saw it.

Stopping **on each path** matters. If GI used E directly, a search stopping at the first depth with any claim would miss GO through SO. A counterclaim or justification can also end a branch. Continuing to the assertion it challenges or qualifies would change what the reviewer thinks E is supposed to establish.

Shared steps appear once with links to their neighbours. A tool can visit each node once and keep links to previously seen nodes. This bounds traversal in cycles and avoids spelling out every path through a series of branching and rejoining arguments. Consumers must also guard against cycles when following those links.

### What reviewers could not see

[PR #109](https://github.com/lasrod/safety-case-core-guidelines/pull/109) warned reviewers about information outside the packet. The follow-up reports in [#107](https://github.com/lasrod/safety-case-core-guidelines/issues/107) and [#108](https://github.com/lasrod/safety-case-core-guidelines/issues/108) describe mistakes even when reviewers received those warnings. Two different arguments could produce identical input for the selected element. [PR #111](https://github.com/lasrod/safety-case-core-guidelines/pull/111) added two small views in contract 5.1.

- **Other direct evidence.** In [the two-claim fixture](../conformance/cases/other-evidence-shared.json), E0 is shared. G1 also cites E1 directly. G2 has only E0. IDs reveal the presence of additional support without copying whole reports or implying they are adequate. A missing inventory means unknown. A complete empty list means no other direct evidence. A cut list retains a count for that target.
- **Sibling claims.** In [the restart fixture](../conformance/cases/siblings-by-strategy.json), G4 says what happens when the controller boots again. A reviewer of G2 can recognise that G4 covers restart, even though the wording differs. A statement is needed here because an ID alone cannot convey scope. The strategy ID keeps separate decompositions apart. An uncertain division of cases belongs in the strategy review.

These examples show what the packet exposes. Measuring how often reviewers use those facts correctly requires a separate evaluation.

## Why a controlled record can still be a poor citation

Suppose an owner approves a live test page and every change triggers reassessment of the affected claims. That process can satisfy EV.7. If each edit overwrites the previous results, a reviewer still cannot reconstruct the decision made last month. EV.8 asks whether the reviewed state is retrievable. Linking to a retained snapshot answers that question. A date alone can silence a mechanical check without preserving the page. See [PR #104](https://github.com/lasrod/safety-case-core-guidelines/pull/104) and [the paired scenarios](../benchmark/README.md#supplemental-review-cases-for-ev7-and-ev8).

## Why an attached justification is a separate relationship

Return to GI and GO in the conformance fixture. Both carry justification J, which says the sensor configuration was identical in the two runs. That statement explains why the author thinks a comparison is meaningful. Counting J as a test result would turn the author's explanation into evidence for itself.

| Selected element | What the tool retrieves | What the reviewer can ask |
| --- | --- | --- |
| GI | `DIRECT_CONTEXT` includes J. The support path goes through SI to E. | Does the indoor test substantiate the indoor timing claim? |
| J | The qualified claims are GI and GO. When supplied, the optional evidence path lists E once with origins GI and GO, and E2 with origin GO. | Do the records actually support the assertion that both configurations match? |

The origins give the reviewer somewhere to look. If neither record identifies the sensor configuration, the links alone cannot settle the question. A justification may also have evidence of its own.

## Confidence in evidence has its own support

In [the gate case](../conformance/cases/supported-claims-other-elements.json), G1 says the gate stays closed while the cart moves. Interlock test Sn3 supports G1. Confidence argument CA1 uses the test rig's calibration to explain why the interlock test is trustworthy.

```text
G1  Gate claim ──────────────────→ Sn3  Interlock test
                    ↑
            CA1 qualifies this link
             │
             └──→ S1  Calibration argument ──→ Sn2  Calibration record
```

Selecting Sn2 traces up to CA1. Selecting CA1 traces down from both CA1 and the qualified claim. Sn2 carries `support_origins: ["CA1"]` and Sn3 carries `support_origins: ["G1"]`. The assertion about calibration would look unsupported if Sn2 disappeared. Using Sn3 to establish its own trustworthiness could introduce circular reasoning.

One list of origins preserves a shared record once, even when both walks reach it. Separate lists could truncate the same record differently. A single flag could not say which of several qualified elements reached it. Origins describe reachability. The reviewer decides whether the rationale needs independent evidence and whether the record supplies it. See [#97](https://github.com/lasrod/safety-case-core-guidelines/issues/97) and [PR #99](https://github.com/lasrod/safety-case-core-guidelines/pull/99).

## One identity can have several uses

In [the challenge fixture](../conformance/cases/challenge-target-scope.json), H disputes the assumption A1 that the robot reaches shelter before heavy rain. H carries it directly and inherits it through G2 and G3. Dropping either attachment would hide part of the argument. Keep the minimum distance and both contributing parents, even when the routes differ in length. Exclude the selected element from its own ancestry, including self-loops.

Each package can be withheld or cut independently. The display can show A1 once with both relationships. Repetition adds no corroboration. Conversely, two assumptions with identical text and different IDs may have different owners or scopes. See [#83](https://github.com/lasrod/safety-case-core-guidelines/issues/83) and [PR #101](https://github.com/lasrod/safety-case-core-guidelines/pull/101).

## What was available, and what was decided?

The tool knows what it supplied. Only the reviewer knows whether those facts suffice for a particular judgment. [Contract 5.0](https://github.com/lasrod/safety-case-core-guidelines/releases/tag/0.14.0) records availability once at the result root so different passes cannot give conflicting accounts of the same snapshot. For example, a tool may supply a populated evidence path. One reviewer can establish that a report is reachable while another cannot verify its contents. Both see `available`. The latter names the package and explains the missing fact in `cannot_judge` without changing the state. When the snapshot changes, start a new review. See [PR #92](https://github.com/lasrod/safety-case-core-guidelines/pull/92) for [#80](https://github.com/lasrod/safety-case-core-guidelines/issues/80), [#81](https://github.com/lasrod/safety-case-core-guidelines/issues/81) and [#87](https://github.com/lasrod/safety-case-core-guidelines/issues/87).

| Observation | What follows |
| --- | --- |
| [No path](../conformance/cases/ev1-no-evidence-path.json) from a developed claim | A completed search with no evidence raises an EV.1 candidate. A reachable but vague citation raises a separate EV.4 question. |
| [A module is unavailable](../conformance/cases/ev1-citation-not-available.json) | Preserve AG1's citation to G99 and mark the inaccessible step. The path can be available while the reviewer still cannot settle EV.1. |
| [A list was cut](../conformance/generated/scale-wide-300.json) | Report the package as partial. The tool left out 101 path elements and 200 evidence items. A missing item in this view cannot prove a gap in the case. |
| A tool skipped candidates during search | Count unchecked candidates once alongside omitted items, even if the returned list is empty. Their relevance remains unknown. |
| The selected element itself is unavailable | The tool records `not_performed` with a reason and no passes. Missing supporting data instead calls for judgment about the affected guidelines. |

The tool also distinguishes a package for which it has no source (`not_implemented`) from data deliberately kept back (`withheld`). Neither state establishes that the author omitted support. A reviewer can report defects visible in the supplied material and identify exactly which other judgments remain blocked.

See [#77](https://github.com/lasrod/safety-case-core-guidelines/issues/77) and [PR #91](https://github.com/lasrod/safety-case-core-guidelines/pull/91) for inaccessible citations. [#93](https://github.com/lasrod/safety-case-core-guidelines/issues/93) and [PR #94](https://github.com/lasrod/safety-case-core-guidelines/pull/94) extend omission accounting beyond lists with fixed limits. Limits bound item counts. A consuming tool must still measure the serialized request, allow for metadata and preserve omission counts when reducing it.

## Why split claim reviews?

The claim profile assigns 35 guidelines in this release. Four passes let a reviewer focus on wording, structure, sufficiency and reasoning. Splitting also creates a risk that two reviewers describe the same defect independently. The sufficiency pass groups RD.3, LF.5, LF.7 and SU.1 so one reviewer can distinguish a hidden exclusion, an unjustified generalization, an unanswered adverse result and a separate challenge. Reciprocal notes also reach LF.2 in reasoning. A premise can be relevant and still cover too few conditions. See [#110](https://github.com/lasrod/safety-case-core-guidelines/issues/110) and [the evaluated wording](../tests/fixtures/claim-review-wording.json).

If a pass times out, preserve distinct assessments for diagnosis. Count none of that pass's guidelines as reviewed. Allowing two outcomes for the same guideline would let display order decide the conclusion. Several defects under one guideline belong together in its findings array. The [result tests](../tests/test_review_result.py) exercise this distinction from [#82](https://github.com/lasrod/safety-case-core-guidelines/issues/82) and [PR #102](https://github.com/lasrod/safety-case-core-guidelines/pull/102).

## Keeping this guide current

Pin the catalogue and its schemas together. Content versions identify the guidance used for a judgment. Contract versions identify the data structures tools must understand. The [release history](../tool-integration.md#versioning-and-compatibility) records both. A new review question can change findings without changing a field, while a new packet field can require the tool to retrieve a fact it never stored.

When changing a decision, describe the concrete case, the alternative considered and the trade-off. Link the issue, PR, first applicable release and a fixture that distinguishes the alternatives. Keep field tables and limits in the generated reference. Check the worked routes from the repository root with the development dependencies installed.

```sh
python -m pytest -q tests/test_conformance.py tests/test_review_result.py
python scripts/release_diff.py
```

The [conformance suite](../conformance/README.md) checks packet construction and mechanical signals. Use the [benchmark](../benchmark/README.md) and reviewed cases to evaluate judgments separately. Record the catalogue revision, inputs and limitations of each comparison.
