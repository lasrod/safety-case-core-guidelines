---
layout: default
title: Architecture & rationale
description: How SCCG separates facts about a case from judgments about its argument.
---

Each section answers one question about why SCCG works as it does. For how to build a tool, see [Tool integration](../tool-integration.md).

## Who decides what?

Which report does the author cite? A tool can follow the link. Does that report justify the claim? That takes judgment.

| Who | Responsibility |
| --- | --- |
| Author | State the claim, its scope and the intended support. |
| SCCG | Define the guidelines and the facts needed to assess them. |
| Tool | Follow links, collect facts, run pre-checks and record coverage. |
| Reviewer | Judge each use, explain defects and identify unresolved questions. |

A tool collects the facts in a **packet** of data packages. A valid packet can still miss a link in the case, and a valid result can still hold a wrong judgment. So the [conformance cases](../conformance/README.md) test what tools send, and the [benchmark](../benchmark/README.md) tests what reviewers conclude.

GSN and CAE elements with the same role share one review profile, so the questions are the same in both notations.

## Can a packet mention something you cannot select?

Yes. G1 cites the brake module through M1. Calling M1 a goal would make it look like a sub-claim and could trigger a missing-strategy check. Dropping it would hide support.

So [one list of types](lookup.md#element-types) covers both, and only types with an `element_role` can be reviewed. M1 is sent as a GSN Module Reference, and `cites` names its target. Compare the [packet](../conformance/cases/packet-element-types.json) and [#63](https://github.com/lasrod/safety-case-core-guidelines/issues/63).

## Two views of the shared report

**Can one report support two claims equally well?** Indoor report E measures the right property for both claims. Using it outdoors still needs a reason.

[![GI and GO both cite E and share justification J. GO also cites E2.](../assets/illustrations/shared-evidence.svg)](../assets/illustrations/shared-evidence.svg)

[Open the editable case](examples/shared-evidence/shared-evidence.sacm.xmi)

The drawing repeats E and J on each branch, but each ID is one item. In the [matching fixture](../conformance/cases/supported-claims-shared-report-gsn.json), selecting E shows its two users, GI and GO. The search stops there, before the higher goals TI and TO.

Select GO instead to judge E and E2 together. [Compare the two graphs](examples/shared-evidence/README.md).

## Why three views of support?

[LF.2](../index.md#lf2) asks whether a premise bears on what it directly supports. Following E up to a system safety claim would ask the report to prove too much.

| Package | Why the others cannot replace it |
| --- | --- |
| `PARENT` | Shows which elements actually cite E. Adding remote users would hide that. |
| `EVIDENCE_PATH` | Goes down to the evidence. Reversed, it has no rule for where to stop. |
| `SUPPORTED_CLAIMS` | Goes up and stops at the nearest claim, challenge or justification **on each path**. |

Suppose GI cites E directly and GO reaches it through SO. Stopping the whole search at GI would lose GO. `via` keeps each route without copying shared steps. See [#78](https://github.com/lasrod/safety-case-core-guidelines/issues/78).

**Why list the IDs of other evidence?** They show whether E is the only direct report, without copying the others. A missing list means unknown, an empty complete list means none, and a cut list says how many were left out. A claim can also reach evidence through other steps, so an empty list does not rule out further support. See the [two-claim case](../conformance/cases/other-evidence-shared.json) and [#107](https://github.com/lasrod/safety-case-core-guidelines/issues/107).

**Why keep justification separate?** J says the sensor was configured the same way in both runs. Counting J as test evidence would let the explanation support itself. Select J to see the records behind it.

## Why flag “shall” if a claim can quote a requirement?

“The brake shall engage within 0.5 s” is an obligation. If the brake takes 0.8 s, the obligation still stands. The same measurement refutes “The brake engages within 0.5 s”.

A claim can quote a requirement and say that it was met. So the [pre-checks](lookup.md#pre-checks) ignore an [embedded quotation](../conformance/cases/cl1-requirement-quotes.json), but check a requirement quoted on its own. A reviewer decides what the sentence says. A clear result proves little: “Brake monitor safety” is [clear too](../conformance/cases/cl1-requirement-clear.json), and it is only a topic.

There is one check for claims and one for challenges, so that each candidate belongs to one selected element. See [#65](https://github.com/lasrod/safety-case-core-guidelines/issues/65).

## Who reviews a missing reasoning step?

The reviewer of the claim above it, because a missing strategy cannot be selected. A brake controller is claimed to be safe, and its only sub-claim says hazard H1 is mitigated. The [pre-check](../conformance/cases/ar2-claim-to-sub-claim.json) finds the direct link, and the reviewer decides whether the case explains the step. An existing strategy is judged in its own review.

- **Judge [branch by branch](../conformance/cases/ar2-mixed-branches.json).** A strategy on one branch can stand beside a direct sub-claim on another.
- **[Direct evidence](../conformance/cases/ar2-direct-evidence-only.json) needs no strategy.**
- **A missing strategy alone is not a finding.** A claim about two named hoists, with one sub-claim for each, already shows how it is divided.
- **[AR.1](../index.md#ar1) or [AR.2](../index.md#ar2)?** AR.1 is for reasoning in the wrong element. AR.2 is for a missing or unclear step.

See [#66](https://github.com/lasrod/safety-case-core-guidelines/issues/66) and [#123](https://github.com/lasrod/safety-case-core-guidelines/issues/123).

## Who covers restart?

[![Strategy S1 divides departure into normal departure G2, loss of lock G3 and restart G4.](../assets/illustrations/siblings.svg)](../assets/illustrations/siblings.svg)

[Open the editable case](examples/siblings/siblings.sacm.xmi)

Review **G2**. The strategy names restart, and G4 covers it in other words (“the controller boots again”). So G2 has no gap there. If the division is unclear, that is a question for the review of S1.

Parent links alone cannot show what G4 says, so `SIBLING_CLAIMS` sends the statements, grouped by strategy. Compare the [packet](../conformance/cases/siblings-by-strategy-gsn.json), the one with [several parents](../conformance/cases/siblings-by-strategy.json), and [#108](https://github.com/lasrod/safety-case-core-guidelines/issues/108).

## Confidence in evidence has its own support

[![CA1 qualifies the link from gate claim G1 to interlock test Sn3. Calibration record Sn2 supports CA1.](../assets/illustrations/confidence.svg)](../assets/illustrations/confidence.svg)

[Open the editable case](examples/confidence/confidence.sacm.xmi)

**Does a calibrated rig prove the gate stayed closed?** No. Sn2 gives trust in the test, and Sn3 says what the gate did. Using Sn3 to show that Sn3 can be trusted would be circular.

When CA1 is reviewed, the tool follows support from both CA1 and G1, and marks each item with where it came from. One shared list avoids counting a record twice. Compare [direct support](../conformance/cases/supported-claims-confidence-gsn.json), [support through a strategy](../conformance/cases/supported-claims-other-elements.json) and [#97](https://github.com/lasrod/safety-case-core-guidelines/issues/97).

**What if one item has several uses?** In the [challenge case](../conformance/cases/challenge-target-scope.json), H carries assumption A1 directly and also inherits it. Both are kept. Merging by text could remove distinct assumptions, and counting a repeated ID as extra support would inflate it. See [#83](https://github.com/lasrod/safety-case-core-guidelines/issues/83).

## What must a packet say about the case around it?

**Has anyone already raised this doubt?** In the [challenge example](../conformance/cases/challenges-by-target.json), CG1 challenges G1. Without `CHALLENGES` in G1's packet, its reviewer could report a doubt as missing that the case already records. It is a package of its own so that its state can separate "the case records none" from "the tool cannot say".

**Is the support below complete?** `EVIDENCE_PATH` follows routes to evidence, so a claim left undeveloped is not on any of them. The [undeveloped example](../conformance/cases/undeveloped-below.json) lists such claims beside the evidence. They show unfinished support, and are not defects by themselves.

See [#126](https://github.com/lasrod/safety-case-core-guidelines/issues/126).

## Where does a challenge stand?

**Does a reply answer a challenge?** Only when someone accepts it. In the [standing example](../conformance/cases/challenge-standing.json), CG1 says that braking fails on ice and CG2 replies that the vehicle never drives there. CG1 stays `open`. Otherwise any reply would settle a challenge.

**Is a challenge to a challenge's link a challenge to that challenge?** Strictly, no. SCCG lists it as one, because naming the link would need a new kind of target for a rare case. Its text carries the difference. See the [relationship example](../conformance/cases/challenge-relationships.json).

**Does a challenge to a reused claim concern the original?** It may not. In the [away example](../conformance/cases/challenge-away-copy.json), CG2 objects to using the brake claim for towing. The original lists it, because its reviewer may be the only one who can act, and `recorded_on` shows that it is about one use.

**Who reviews a challenge made through a copy?** The reviewer of the original, because a copy has no review. In the [copied challenge example](../conformance/cases/challenge-from-away-copy.json), an inspection record is only used to challenge a claim in another module. Without that target in `PARENT`, the record looks unattached.

**Does evidence take the scope of a claim it supports through a copy?** Yes. In the [copied evidence example](../conformance/cases/evidence-scope-through-copies.json), a dry-track report is cited for wet roads in another module, and only the review of the original can catch that. A claim reused through an away goal is different: the claim that reuses it is where the fit is judged. See [#135](https://github.com/lasrod/safety-case-core-guidelines/issues/135).

Some rare distinctions are left out, because each would need a new field:

| Not shown | Where to look |
| --- | --- |
| A claim that challenges its parent also supports it | `CHILDREN` of the parent |
| Two elements made one challenge together | The tool's own field |
| Which of two relationships with the same kind and ends is challenged | The case |
| Which copy made a challenge, in the original's packet | `CHALLENGES` of the target |
| Context attached to an away element itself | The case |

See [#129](https://github.com/lasrod/safety-case-core-guidelines/issues/129) and [#133](https://github.com/lasrod/safety-case-core-guidelines/issues/133).

## Who reviews counter-evidence?

It depends on what is wrong:

| In the case | Defect | Guideline | Reviewed in |
| --- | --- | --- | --- |
| Counter claim "Ice braking" | States no proposition | CL.1 | `challenge_review` |
| Counter claim "Stopping distance exceeds AC-BRK-04 on ice", never answered | Unresolved challenge | SU.11 | `challenge_review`, and `claim_review` of its target |
| Evidence under that counter claim | Does not bear on it | LF.2 | `evidence_review`, with the counter claim in `SUPPORTED_CLAIMS` |
| "Braking test report BTR-06" challenging the claim directly | Unclear what it shows against the claim | EV.6 | `evidence_review` |
| The same evidence, never answered | Unresolved challenge | SU.11 | `evidence_review` |
| Failed runs in a cited report, with no challenge raised | Adverse result left unanswered | LF.7 | `claim_review` and `evidence_review` |

Evidence that challenges keeps the evidence role. Giving it the challenge role would drop the checks on its citation and control. Its target is in `PARENT`, and `SUPPORTED_CLAIMS` is empty if it supports nothing. See the [packet](../conformance/cases/challenges-by-target.json) and [#120](https://github.com/lasrod/safety-case-core-guidelines/issues/120).

## Why do Japanese terms have their own matching rule?

English terms match as whole words. Japanese has no spaces, so なければならない would never match inside a sentence. Matching short terms anywhere fails too: 表 (table) also occurs in 代表 (representative). So terms such as 表 and 節 count only beside a number.

Every term runs on all text, which avoids guessing the language of mixed text. Only the markers that decide a pre-check have Japanese terms. See [#119](https://github.com/lasrod/safety-case-core-guidelines/issues/119).

## What was available?

[![Vehicle goal G1 relies on brake controller goal AG1, supported by test log Sn1.](../assets/illustrations/availability.svg)](../assets/illustrations/availability.svg)

[Open the editable case](examples/availability/availability.sacm.xmi)

**Can the reviewer conclude that the log is missing?** It depends on what the tool could search.

| What happened | What follows |
| --- | --- |
| Sn1 is removed, and the tool finds [no evidence path](../conformance/cases/ev1-no-evidence-path.json) for a developed claim | An EV.1 candidate |
| AG1 leads to a [module the tool cannot open](../conformance/cases/ev1-citation-not-available.json) | The citation is kept. Support beyond it is unknown |
| The reference is sent without the log's contents | The path is available, but the measurements cannot be verified |
| [A list was cut](../conformance/generated/scale-wide-300.json), or some items were not checked | The package is partial, even if its list is empty |

The tool records each state once per review. Otherwise two passes could disagree about the same packet. See [Say what is missing](../tool-integration.md#say-what-is-missing), [#77](https://github.com/lasrod/safety-case-core-guidelines/issues/77), [#80](https://github.com/lasrod/safety-case-core-guidelines/issues/80) and [#93](https://github.com/lasrod/safety-case-core-guidelines/issues/93).

## Why split claim reviews?

The four [claim review passes](lookup.md#claim-review) divide 36 guidelines by question. The sufficiency pass holds LF.5, LF.7, RD.3 and SU.1 together, so one reviewer chooses between them.

[![G1 claims 0 to 40 °C. Sn1 reports successful tests from 15 to 25 °C.](../assets/illustrations/findings.svg)](../assets/illustrations/findings.svg)

[Open the editable case](examples/findings/findings.sacm.xmi)

**What changes the finding?** Assume that Sn1 is the only support.

| What the reviewer sees | Finding |
| --- | --- |
| Only the range shown above | **LF.5:** What justifies extending the results to 0–40 °C? |
| The report excludes cold operation and the claim hides it | **RD.3:** Where can the reader see that exclusion at the claim? |
| The report records a failed cold test that the argument ignores | **LF.7:** How does the argument answer the adverse result? |
| A separate credible concern about sensor reliability | **SU.1:** Has the author addressed that challenge? |

Report each defect once. A narrow range alone is not also an SU.1 finding. See [#106](https://github.com/lasrod/safety-case-core-guidelines/issues/106) and [#110](https://github.com/lasrod/safety-case-core-guidelines/issues/110).
