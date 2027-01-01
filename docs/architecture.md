---
layout: default
title: Architecture & rationale
description: How SCCG separates facts about a case from judgments about its argument.
---

## Who decides what?

Which report does the author cite? A tool can follow the link. Does that report justify the claim? That takes judgment.

| Who | Responsibility |
| --- | --- |
| Author | State the claim, its scope and the intended support. |
| SCCG | Define the guidelines and the facts needed to assess them. |
| Tool | Follow links, collect facts, run pre-checks and record coverage. |
| Reviewer | Judge each use, explain defects and identify unresolved questions. |

The **catalogue** defines a review profile for each selectable element type. A GSN Solution and CAE Evidence share the same role and profile. This keeps the questions consistent across notations.

```text
Case snapshot + selection + catalogue
                 ↓
     Tool builds a review packet
                 ↓
     Reviewer returns assessments
                 ↓
     Tool validates and records coverage
```

A **packet** contains groups of facts called data packages. Each answers a specific question. A valid packet can still omit a link in the source case. A valid result can still contain a mistaken judgment. [Conformance tests](../conformance/README.md) check what tools supply. [Evaluation](../benchmark/README.md) examines what reviewers conclude.

[Follow a review](review-approach.md) or [open the editable cases](examples/index.md). These decisions apply to SCCG 0.16.0, contract 6.0.0.

## Can a packet mention something you cannot select?

G1 cites the brake module through M1. A reviewer needs to see M1 and the module it references. Calling M1 a goal would make it look like a direct sub-claim and could trigger a missing-strategy check. Dropping M1 would hide support.

Contract 6.0.0 uses [one vocabulary](../tool-integration.md#element-vocabulary) for both tasks. The type identifies M1 as a GSN Module Reference. Its `cites` field identifies the target. Only types with an `element_role` can start a review. A tool can therefore preserve the reference without inventing a review for it.

The same distinction applies to imports. If the source gives no type, use `Unknown`. If it names a type that has no mapping, use `Other` and retain the name in `source_type`. In either case, leave the review role unset. Compare the [packet](../conformance/cases/packet-element-types.json) with [traversal across a module interface](../conformance/cases/ev1-module-reference-interface.json). See [#63](https://github.com/lasrod/safety-case-core-guidelines/issues/63) and [PR #118](https://github.com/lasrod/safety-case-core-guidelines/pull/118).

## Two views of the shared report

**Can one report support two claims equally well?** Indoor report E measures the right property for both claims. Using it outdoors still needs a reason.

[![GI and GO both cite E and share justification J. GO also cites E2.](../assets/illustrations/shared-evidence.svg)](../assets/illustrations/shared-evidence.svg)

[Open the editable case](examples/shared-evidence/shared-evidence.sacm.xmi)

Assurance Forge repeats E and J on each branch. Each ID denotes one item. In the [matching fixture](../conformance/cases/supported-claims-shared-report-gsn.json), selecting E reveals two immediate users, GI and GO. The search stops there, before the higher goals TI and TO.

Select GO instead to assess the combined support from E and E2. A claim can also reach evidence through intermediate steps, so an empty list of other **direct** evidence cannot rule out further support. [Compare the two graphs](examples/shared-evidence/README.md).

## Why three views of support?

[LF.2](../index.md#lf2) asks whether a premise bears on the immediate assertion. Following E all the way to a system safety claim would ask the report to establish too much.

| Choice | Consequence |
| --- | --- |
| Broaden `PARENT` | Mixing immediate and remote users hides which elements actually cite E. |
| Reverse `EVIDENCE_PATH` | A downward search for evidence has no rule for deciding which assertion to stop at on the way up. |
| Add `SUPPORTED_CLAIMS` | Keep parents immediate. Stop at the nearest claim, challenge or justification **on each path**. |

Suppose GI cites E directly and GO reaches it through SO. Stopping the entire search when GI appears loses GO. Keep each route through `via`, reuse visited nodes and guard against cycles. This preserves shared paths without copying every branch. See [#78](https://github.com/lasrod/safety-case-core-guidelines/issues/78) and [PR #96](https://github.com/lasrod/safety-case-core-guidelines/pull/96).

**Why include other evidence IDs?** In the [two-claim case](../conformance/cases/other-evidence-shared.json), only G1 has another direct report. IDs reveal that difference without copying reports. A missing inventory means unknown, an empty complete list means none, and a cut list reports omissions. See [#107](https://github.com/lasrod/safety-case-core-guidelines/issues/107) and [PR #111](https://github.com/lasrod/safety-case-core-guidelines/pull/111).

### Why keep justification separate?

J says the sensor configuration was identical in both runs. It explains the comparison. Counting J as test evidence would let the explanation support itself.

Select J to inspect the records behind that statement. In the fixture, E appears once with origins GI and GO. E2 has origin GO. The reviewer must still check whether the records identify the configuration.

## From fixture to assessment

1. **Select E.** Its role selects [evidence review](../tool-integration.md#evidence-review). The tool supplies the citation in `EVIDENCE_ITEM`, GI and GO in `PARENT`, and the same claims in `SUPPORTED_CLAIMS` with E2 listed only for GO.
2. **Check the reference.** Section 6.3 passes the precision check. Missing control metadata triggers a candidate. A date alone can silence that check. Verify the owner separately under [EV.7](../index.md#ev7).
3. **Judge the use.** If the author extrapolates indoor results without justification, record the [LF.5 finding](review-approach.md#write-a-finding) against E with GO in `concerns`. A report measuring only power consumption would raise LF.2 instead.
4. **Account for coverage.** The tool records one assessment per guideline in a completed pass. Several findings can share that assessment. A timed-out pass contributes no coverage even if some answers survive. See [result tests](../tests/test_review_result.py), [#82](https://github.com/lasrod/safety-case-core-guidelines/issues/82) and [PR #102](https://github.com/lasrod/safety-case-core-guidelines/pull/102).

A well-controlled live report can still overwrite yesterday's results. [EV.8](../index.md#ev8) asks whether the reviewed version remains retrievable. See the [paired cases](../benchmark/README.md#supplemental-review-cases-for-ev7-and-ev8) and [PR #104](https://github.com/lasrod/safety-case-core-guidelines/pull/104).

## Why flag “shall” if a claim can quote a requirement?

“The brake shall engage within 0.5 s” states an obligation. If the brake takes 0.8 s, the obligation still stands. The same measurement refutes “The brake engages within 0.5 s”.

SCCG 0.16.0 uses one set of [CL.1](../index.md#cl1) markers and two [pre-checks](prechecks.md). Each check identifies one selected package, so a tool can attach the candidate to the claim or the challenge that contains the wording. Combining both packages in one check would leave the selection ambiguous.

A claim can quote a requirement and assert that it was met. Ignore the [embedded quotation](../conformance/cases/cl1-requirement-quotes.json), but keep checking a requirement quoted on its own. A reviewer still decides what the sentence asserts. Even “Brake monitor safety” gives a [clear result](../conformance/cases/cl1-requirement-clear.json) despite being a topic label. Since 0.18.0 the markers include Japanese terms. See [#65](https://github.com/lasrod/safety-case-core-guidelines/issues/65) and [PR #121](https://github.com/lasrod/safety-case-core-guidelines/pull/121).

## Who reviews a missing reasoning step?

A brake controller is claimed to be safe. Its only sub-claim says hazard H1 is mitigated. Why would that establish safety? The [pre-check](../conformance/cases/ar2-claim-to-sub-claim.json) detects the direct link. A reviewer decides whether the case explains the inference.

A missing strategy cannot be selected for review. In 0.15.0, only a strategy review could report [AR.2](../index.md#ar2), so the claim reviewer had no way to record that finding. Since 0.16.0 the [Structure pass](../tool-integration.md#claim-review) owns missing explanations for direct sub-claims. If a GSN strategy or CAE argument exists, assess its explanation when reviewing that element. This keeps one assessment per requested guideline without an exception to the result validator.

Apply this rule [branch by branch](../conformance/cases/ar2-mixed-branches.json). A strategy on one branch can coexist with a direct sub-claim on another. [Direct evidence alone](../conformance/cases/ar2-direct-evidence-only.json) needs no decomposition rule. Use [AR.1](../index.md#ar1) for reasoning placed in the wrong element and AR.2 for a missing or unclear inference. Since 0.17.0 a missing strategy alone is not a finding: a claim about two named hoists, supported by one sub-claim for each, already shows its rule ([#123](https://github.com/lasrod/safety-case-core-guidelines/issues/123)). See [#66](https://github.com/lasrod/safety-case-core-guidelines/issues/66) and [PR #117](https://github.com/lasrod/safety-case-core-guidelines/pull/117).

## Who covers restart?

[![Strategy S1 divides departure into normal departure G2, loss of lock G3 and restart G4.](../assets/illustrations/siblings.svg)](../assets/illustrations/siblings.svg)

[Open the editable case](examples/siblings/siblings.sacm.xmi)

Review **G2**. The strategy names restart. G4 covers the same event in other words (“the controller boots again”). Leave restart out of G2's findings. If the division is unclear, check it when reviewing S1.

Parent links alone cannot tell you what G4 says. `SIBLING_CLAIMS` supplies statements grouped by strategy so separate decompositions stay separate. Compare the [drawing’s packet](../conformance/cases/siblings-by-strategy-gsn.json) with [multiple parents](../conformance/cases/siblings-by-strategy.json).

[Earlier instructions](https://github.com/lasrod/safety-case-core-guidelines/pull/109) left the underlying facts unknown. [#108](https://github.com/lasrod/safety-case-core-guidelines/issues/108) and [PR #111](https://github.com/lasrod/safety-case-core-guidelines/pull/111) explain why the packet changed.

## Confidence in evidence has its own support

[![CA1 qualifies the link from gate claim G1 to interlock test Sn3. Calibration record Sn2 supports CA1.](../assets/illustrations/confidence.svg)](../assets/illustrations/confidence.svg)

[Open the editable case](examples/confidence/confidence.sacm.xmi)

**Does a calibrated rig prove the gate stayed closed?** Sn2 helps establish trust in the test. Sn3 reports what happened to the gate. Using Sn3 to establish its own credibility risks circular reasoning.

Trace Sn2 up to CA1. When reviewing CA1, follow support from both CA1 and G1. Record each origin on the evidence it reaches. A single shared list avoids counting or truncating the same record twice.

Compare [direct support](../conformance/cases/supported-claims-confidence-gsn.json) with [support through a strategy](../conformance/cases/supported-claims-other-elements.json). See [#97](https://github.com/lasrod/safety-case-core-guidelines/issues/97) and [PR #99](https://github.com/lasrod/safety-case-core-guidelines/pull/99).

### One identity can have several uses

In the [challenge case](../conformance/cases/challenge-target-scope.json), H carries assumption A1 directly and inherits it through G2 and G3. Preserve both relationships, contributing parents and minimum distance. Merging by text could erase distinct assumptions. Counting repeated IDs as corroboration would inflate support. See [#83](https://github.com/lasrod/safety-case-core-guidelines/issues/83) and [PR #101](https://github.com/lasrod/safety-case-core-guidelines/pull/101).

## What must a packet say about the case around it?

**Has anyone already raised this doubt?** In the [challenge example](../conformance/cases/challenges-by-target.json), CG1 names G1 as its parent. Before contract 6.1, nothing in G1's packet named CG1. A reviewer of G1 could report as missing a doubt that the case already records.

`CHALLENGES` is a package of its own, not a field of the selected element. Its availability state then separates "the case records none" (`empty`) from "the tool cannot say" (`not_implemented`), and a cut list can count what it left out.

**Is the support below complete?** `EVIDENCE_PATH` follows routes to evidence, so a claim left undeveloped disappeared from it. The [undeveloped example](../conformance/cases/undeveloped-below.json) lists such claims beside the evidence. They say where support is unfinished and are not defects by themselves.

See [#126](https://github.com/lasrod/safety-case-core-guidelines/issues/126).

## Where does a challenge stand?

**Does a reply answer a challenge?** Only when someone accepts it. In the [standing example](../conformance/cases/challenge-standing.json), CG1 says that braking fails on ice and CG2 replies that the vehicle never drives there. Calling CG1 `answered` would let any reply settle a challenge. It stays `open`, and its own review shows CG2.

**Is a challenge to a challenge's link the same as a challenge to that challenge?** Strictly, no. In the [relationship example](../conformance/cases/challenge-relationships.json), CG3 accepts that the test cart was unloaded and disputes that this matters. SCCG still lists it as a challenge to CG2. Naming the link would need a target that is not an element, for a rare case. The text of CG3 carries the difference.

**Does a challenge to a reused claim concern the original?** It may not. In the [away example](../conformance/cases/challenge-away-copy.json), CG2 objects to using the brake claim for towing. The original lists it, because its reviewer may be the only one who can act. `recorded_on` shows that the objection is to one use.

**Who reviews a challenge made through a copy?** The review of the original, because a copy has none. In the [copied challenge example](../conformance/cases/challenge-from-away-copy.json), a pad inspection record is used only to challenge a claim in another module. Without that target in `PARENT`, the record looks unattached and SU.11 looks not applicable.

**Does evidence take the scope of a claim it supports through a copy?** Yes. In the [copied evidence example](../conformance/cases/evidence-scope-through-copies.json), a report on dry-track runs is cited in another module for wet roads. Only the review of the original can catch that, so the wet-road claim is in its `PARENT` and its scope in `INHERITED_CONTEXT`. A claim reused through an away goal is different. It is developed for its own module, and the review of the claim that reuses it judges whether it fits there. See [#135](https://github.com/lasrod/safety-case-core-guidelines/issues/135).

Some distinctions are left out, because each would need a new field for a rare case:

| Not shown | Where to look |
| --- | --- |
| A claim that challenges its parent also supports it | `CHILDREN` of the parent |
| Two elements made one challenge together | The tool's own field |
| Which of two relationships with the same kind and ends is challenged | The case |
| Which copy made a challenge, in the original's packet | `CHALLENGES` of the target |
| Context attached to an away element itself | The case |

See [#129](https://github.com/lasrod/safety-case-core-guidelines/issues/129) and [#133](https://github.com/lasrod/safety-case-core-guidelines/issues/133).

## Who reviews counter-evidence?

GSN v3 §1:6.4 asks that a counter goal claim a challenge, that a solution used against the argument reference evidence that challenges it, and that the crux of the challenge be clear. Three things need different reviews. The table is the audit for [#120](https://github.com/lasrod/safety-case-core-guidelines/issues/120), using a braking case.

| In the case | Defect | Guideline | Reviewed in |
| --- | --- | --- | --- |
| Counter claim "Ice braking" | States no proposition | CL.1 | `challenge_review` |
| Counter claim "Stopping distance exceeds AC-BRK-04 on ice", never answered | Unresolved challenge | SU.11 | `challenge_review`, and `claim_review` of its target |
| Evidence under that counter claim | Does not bear on it | LF.2 | `evidence_review`, with the counter claim in `SUPPORTED_CLAIMS` |
| "Braking test report BTR-06" challenging the claim directly | Unclear what it shows against the claim | EV.6 | `evidence_review` |
| The same evidence, never answered | Unresolved challenge | SU.11 | `evidence_review` since 0.18.0 |
| Failed runs in a cited report, with no challenge raised | Adverse result left unanswered | LF.7 | `claim_review` and `evidence_review` |

Before 0.18.0, no review of the evidence asked whether its own challenge was answered. Its target was also easy to miss, because `SUPPORTED_CLAIMS` is empty for it. The alternative was to give such evidence the challenge role. That would drop the checks on its citation and control, which counter-evidence needs as much as any other evidence. See [the packet case](../conformance/cases/challenges-by-target.json).

## Why publish Japanese terms with their own matching rule?

English terms are matched as whole words. Japanese has no spaces, so an added term such as なければならない would never match inside a sentence. Missing terms also failed in two directions: an obligation passed unseen, while a precise citation such as 第4節 was reported as vague.

The alternative was to match short terms anywhere. 表 (table) also occurs in 代表 (representative), and would hide vague citations. Terms such as 表 and 節 therefore count only beside a number. Running every language on all text avoids guessing the language of mixed text.

The audit for [#119](https://github.com/lasrod/safety-case-core-guidelines/issues/119) covers every marker. Only the markers of CL.1, EV.4, EV.7 and EV.8 decide a pre-check, and they have Japanese terms. The others support suggested checks and remain English only.

## What was available?

[![Vehicle goal G1 relies on brake controller goal AG1, supported by test log Sn1.](../assets/illustrations/availability.svg)](../assets/illustrations/availability.svg)

[Open the editable case](examples/availability/availability.sacm.xmi)

**Can the reviewer conclude that the log is missing?** It depends on what the tool searched. Compare these variations on the drawing.

| Observation | Conclusion |
| --- | --- |
| Remove Sn1 and confirm [no evidence path](../conformance/cases/ev1-no-evidence-path.json) for a developed claim. | The empty search raises an EV.1 candidate. |
| Follow AG1 into an [inaccessible module](../conformance/cases/ev1-citation-not-available.json). | Preserve the citation. Support beyond it remains unknown. |
| Supply the reference but withhold the log's contents. | The path can be available while the measurements remain unverifiable. |
| [Cut a list](../conformance/generated/scale-wide-300.json) or leave candidates unchecked. | Mark the package partial and count omissions, even if the returned list is empty. |

[Contract 5.0](https://github.com/lasrod/safety-case-core-guidelines/releases/tag/0.14.0) gives the tool one availability record per review. Otherwise two passes could disagree about what the same packet contained. A source the tool lacks (`not_implemented`) and information deliberately held back (`withheld`) both leave the case open to question. Neither establishes a defect.

A reviewer who needs more information records `cannot_judge` with a reason. If the selection itself is unavailable, the tool records `not_performed`.

Package limits bound item counts. Measure the serialized request too. Preserve omission counts when reducing it. See [availability and limits](../tool-integration.md#data-package-availability).

- Inaccessible citations — [#77](https://github.com/lasrod/safety-case-core-guidelines/issues/77) and [PR #91](https://github.com/lasrod/safety-case-core-guidelines/pull/91)
- One availability record — [#80](https://github.com/lasrod/safety-case-core-guidelines/issues/80), [#81](https://github.com/lasrod/safety-case-core-guidelines/issues/81), [#87](https://github.com/lasrod/safety-case-core-guidelines/issues/87) and [PR #92](https://github.com/lasrod/safety-case-core-guidelines/pull/92)
- Partial lists — [#93](https://github.com/lasrod/safety-case-core-guidelines/issues/93) and [PR #94](https://github.com/lasrod/safety-case-core-guidelines/pull/94)

## Why split claim reviews?

The four [claim review passes](../tool-integration.md#claim-review) divide 36 guidelines by question. Each guideline appears once. Grouping related coverage defects in the sufficiency pass lets one reviewer choose the right finding.

[![G1 claims 0 to 40 °C. Sn1 reports successful tests from 15 to 25 °C.](../assets/illustrations/findings.svg)](../assets/illustrations/findings.svg)

[Open the editable case](examples/findings/findings.sacm.xmi)

**What changes the finding?** Assume Sn1 is the only support. Compare the drawing with three variations.

| What the reviewer sees | Which question to ask |
| --- | --- |
| Only the range shown above | **LF.5** — What justifies extending the results to 0–40 °C? |
| The report explicitly excludes cold operation and the claim hides it | **RD.3** — Where can the reader see that exclusion at the claim? |
| The report records a failed cold test that the argument ignores | **LF.7** — How does the argument answer the adverse result? |
| A separate credible concern about sensor reliability | **SU.1** — Has the author addressed that challenge? |

A stated exclusion is different from a failed test. A narrow range alone gives no second SU.1 finding. Assess each guideline independently and assign each distinct defect once.

See [#106](https://github.com/lasrod/safety-case-core-guidelines/issues/106), [#110](https://github.com/lasrod/safety-case-core-guidelines/issues/110), [PR #111](https://github.com/lasrod/safety-case-core-guidelines/pull/111) and the [wording regression fixture](../tests/fixtures/claim-review-wording.json). The fixture checks the text supplied to reviewers. Review quality requires separate evaluation.
