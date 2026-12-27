---
layout: default
title: Review approach
description: Follow one test report from a safety case to a review finding.
---

## What is being reviewed?

A test report appears twice in an argument. Can the same measurements justify both uses? Start by choosing what you want to decide.

| Select | Ask |
| --- | --- |
| The report | What does it establish for each claim that cites it? |
| A claim | Does its combined support justify the statement as written? |
| A strategy | Does the division into cases cover the intended scope? |

While **authoring**, use the [guidelines](../index.md) to make the intended inference clear. State the operating conditions and point to the exact measurements. While **reviewing**, select one element and examine its use in the argument. Nearby elements supply context. Selecting another element starts another review.

## Read the case

Indoor and outdoor detection must each take at most 80 ms. Follow each branch down to its measurements. Assurance Forge draws E and J twice so you can read each branch on its own. Matching identifiers mean the same record or justification. The oval J explains why the author thinks the runs are comparable.

[![Both latency claims GI and GO cite indoor report E and share justification J. GO also cites outdoor log E2.](../assets/illustrations/shared-evidence.svg)](../assets/illustrations/shared-evidence.svg)

*Shared evidence in Goal Structuring Notation (GSN). Open the figure to enlarge it or [download the editable Assurance Forge case](examples/shared-evidence/shared-evidence.sacm.xmi).*

Start at **E**, the indoor report VR-042, section 6.3. Trace the arrow above each copy back to **GI** and **GO**. The report is one record with two uses. A problem with the outdoor inference need not undermine the indoor one.

## Review the report

1. **Identify the question.** Selecting E gives you an evidence review. Its review profile lists the applicable guidelines and the information to look for. A tool can collect those facts in a review packet. A human reviewer can follow the same links in the diagram.
2. **Check the reference.** A pre-check can spot the section number. Open the section and check that it contains the measurements. Confirm which revision was used and who controls it. The diagram alone cannot answer those questions.
3. **Compare the two uses.** Suppose section 6.3 records detection latency indoors. It measures the right property. Does matching the sensor configuration also justify extrapolating across weather and lighting conditions? Look for the basis of that inference.
4. **Check the other support.** GO also cites the outdoor log E2. Its presence tells you where to look. Select GO to assess the combined argument. If the log is inaccessible, identify what remains uncertain.

## Write a finding

Suppose the author explicitly relies on the indoor measurements alone to justify performance in all outdoor conditions. This is an extra premise for the exercise. The figure itself does not establish that the author made this inference.

> **[LF.5](../index.md#lf5) — Use of E for GO.** The argument extends indoor latency measurements to all outdoor conditions. Matching the sensor configuration leaves the effect of weather and lighting unexplained. Show which outdoor conditions the trial log covers and justify any remaining extrapolation, or narrow the claim.

The finding identifies the affected use, explains the consequence and gives the author a way to repair it. If all you have is the diagram, record what you would need to inspect before reaching this conclusion.

## Read the result

An **assessment** records the answer for one guideline. A **finding** describes a defect. An assessment can also explain why the reviewer could not decide. A **pass** groups assessments under a review question.

In SCCG 0.15.0 the evidence review has one pass with 18 guidelines. Suppose 17 assessments reach a judgment and the last explains why the report's revision could not be verified. All 18 answers arrived. The pass is complete and one judgment remains open. If the pass instead timed out after 17 answers, it contributes no completed coverage. The tool can retain those answers for investigation.

Ask which passes completed and which judgments remain open before interpreting an empty findings list.

## Continue with a claim

Selecting GO changes the question. Review its wording, structure, sufficiency and reasoning in four passes. Consider the reports together when assessing sufficiency. A sibling claim can explain who covers a particular case. Check the full division when reviewing the strategy.

See [why the chosen element changes the evidence you see](architecture.md#two-views-of-the-shared-report), [why claim reviews use several passes](architecture.md#why-split-claim-reviews) and [how tools record results](../tool-integration.md#review-results).
