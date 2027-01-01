# Upgrade guide

Steps for a tool that already sends SCCG packets, newest version first. A new integration should begin with [Start here](start-here.md). The general rules for assembling and storing results follow the version sections.

Use the catalogue and both generated validators from one revision. SCCG 0.20.0 uses contract 6.2.0. Upgrade the element mapping and the claim passes together. Keep historical validators with their results, keyed by revision or digest for development snapshots.

## Upgrade from 0.19.0 to 0.20.0

The contract stays at 6.2.0. Six cases are settled ([#133](https://github.com/lasrod/safety-case-core-guidelines/issues/133), [#135](https://github.com/lasrod/safety-case-core-guidelines/issues/135)). Refresh the catalogue, both generated validators and the cached prompts together. The result validator accepts only its own content version. A tool that has none of the six has nothing else to change.

| Situation | Send |
| --- | --- |
| An element is attached to one parent in several ways | One `relationship_type`: `challenges` first, then supported by, in context of, and end of challenged relationship |
| Several elements make one challenge together | One row each in `CHALLENGES`, and `resolution` in the `PARENT` of each, all with the standing of the whole challenge |
| Several relationships have the same kind and ends | One row per challenging element. Omit `resolution` if the records disagree |
| An away copy of the selected element challenges something | The target in `PARENT` of the original, for every element type and for challenged relationships. Follow it in `INHERITED_CONTEXT` too |
| An away copy of the selected evidence supports something | The claim or strategy it directly supports, in `PARENT` of the original and followed in `INHERITED_CONTEXT`. The copy is not a step and is not named |
| A confidence argument also challenges something | `INHERITED_CONTEXT` from the challenged target and from what the assurance claim point marks |

If the original and its copies challenge the same target, give `resolution` only when all of those challenges have the same one. Do not add what an away goal supports to `PARENT` of the claim it repeats. Leave out context attached to a copy itself. List a strategy in `STRATEGY` only if the element supports or qualifies it.

Compare [challenge-and-support](../conformance/cases/challenge-and-support.json), [challenge-joint](../conformance/cases/challenge-joint.json), [challenge-parallel-relationships](../conformance/cases/challenge-parallel-relationships.json), [challenge-from-away-copy](../conformance/cases/challenge-from-away-copy.json), [evidence-scope-through-copies](../conformance/cases/evidence-scope-through-copies.json) and [confidence-argument-challenges](../conformance/cases/confidence-argument-challenges.json).

## Upgrade from 0.18.0 to 0.19.0

Contract 6.2.0 settles the five situations reported in [#129](https://github.com/lasrod/safety-case-core-guidelines/issues/129), with one new optional field.

| Situation | Send |
| --- | --- |
| A challenges the claim, B challenges A, nothing decided | `open` for A and for B. When B is accepted, B is `sustained` and A is `answered` |
| No mark on the challenge or its target, in a notation that marks defeat | `open`, if the tool reads those marks. Otherwise omit `resolution` |
| One reasoning step joins several elements | One row per link the selected element is an end of |
| B challenges A's link to a relationship | A row for A without `relationship`, as if B challenged A. A is the only parent of B |
| A challenge recorded on an away copy | A row for the original, with the copy's ID in `recorded_on`. This replaces any private field |

If the target is marked defeated and the case does not show by which challenge, omit `resolution` on those challenges.

Compare [challenge-standing](../conformance/cases/challenge-standing.json), [challenge-relationships](../conformance/cases/challenge-relationships.json) and [challenge-away-copy](../conformance/cases/challenge-away-copy.json).

## Upgrade from 0.17.0 to 0.18.0

Contract 6.1.0 adds fields for four facts ([#126](https://github.com/lasrod/safety-case-core-guidelines/issues/126)). If the tool sends them in fields of its own, move them into the packages and stop sending the private copies.

| Fact | Send it in | When the tool does not know |
| --- | --- | --- |
| The element's name | `name` on the selected package and on each listed element | Omit the field |
| Challenges to the element or its relationships | `CHALLENGES` | Record `not_implemented` |
| Undeveloped claims and strategies below | `EVIDENCE_PATH.undeveloped_elements` | Omit the field |
| The type a prior finding was filed on | `element_type` on the `prior_finding` | Omit the field |

1. Record `CHALLENGES` in `package_availability` for all seven profiles, even before you build it. The new result validator requires it.
2. Build it from the full graph. List a challenge to a relationship at both ends, with `relationship`. Send counter-evidence under its own type, such as GSN Solution. Set `sustained` when the target is defeated by this challenge and `answered` when the challenge itself is defeated. Set `open` when the case shows neither and the tool reads the marks for both. Otherwise omit `resolution`.
3. Keep `check-evidence-trace` on the graph. Its result does not depend on the new list or on the package state.
4. Send the profile's `CHALLENGES` rationale with the package.

5. For a challenge to a relationship, send both ends in `PARENT` with `challenged_relationships`. Send `resolution` there too: on the parent for a challenge to the element, and on each entry for a challenge to a relationship. If the case records one challenge twice and the records disagree, omit it. Build `INHERITED_CONTEXT` from the end the relationship leaves.
6. Request SU.11 in `evidence_review` ([#120](https://github.com/lasrod/safety-case-core-guidelines/issues/120)). Expect `not_applicable` when the evidence challenges nothing. Do not treat an empty `SUPPORTED_CLAIMS` as unattached evidence when `PARENT` has a challenged target.

Compare [challenges-by-target](../conformance/cases/challenges-by-target.json), [undeveloped-below](../conformance/cases/undeveloped-below.json) and [element-names](../conformance/cases/element-names.json).

### Match Japanese markers (#119)

Replace the matcher for CL.1, EV.4, EV.7 and EV.8 with the rule in `marker_matching`. Run all terms on all text and do not detect the language. Mask quotations for CL.1 before matching either language. Compare [cl1-requirement-japanese](../conformance/cases/cl1-requirement-japanese.json) and [evidence-japanese](../conformance/cases/evidence-japanese.json). Earlier results on Japanese evidence can change in both directions.

## Upgrade from 0.15.0 to 0.16.0

### Map packet types before selecting a review (#63)

Replace `selectable_elements` with `element_types`. Index all entries by `element` for packets. Build selection and authoring menus from entries with `element_role` only. Match the selected name to the profile’s `applies_to` and its role to the selected package. Both `notation` and `element_role` can be absent. Reject an ineligible selection before creating a review result, even a `not_performed` result.

| Source | Send in `element_type` | Additional field |
| --- | --- | --- |
| Mapped reviewable element | Existing canonical name | None for this change |
| Choice junction | `GSN Choice` | None |
| Module or contract reference | `GSN Module Reference` or `GSN Contract Reference` | Keep `cites` in child and path rows |
| No established type, including a neutral import | `Unknown` | Omit `source_type` |
| Known type without a mapping | `Other` | Required nonblank `source_type` from the source model |

Replace the empty-string fallback in packet construction. Check whether the source has a known type before choosing the fallback. Preserve reference traversal and existing role boundaries. Never turn a junction into a strategy or a reference into a claim. Rebuild cached packets and validate them, including the English and Japanese samples.

Compare [packet-element-types](../conformance/cases/packet-element-types.json) against the adapter. None of its five children should trigger `check-explicit-strategy`. Retest [module](../conformance/cases/ev1-module-reference-interface.json) and [contract](../conformance/cases/ev1-contract-reference.json) traversal. See [the rationale](architecture.md#can-a-packet-mention-something-you-cannot-select).

### Check requirement phrasing (#65)

Register two `boolean_candidate` checks. Read only the selected element’s `text`.

| Package | Types | Pre-check |
| --- | --- | --- |
| `SELECTED_CLAIM` | GSN Goal, CAE Claim | `check-claim-requirement-phrasing` |
| `SELECTED_CHALLENGE` | GSN Counter Claim, CAE Defeater | `check-challenge-requirement-phrasing` |

Use one matcher driven by CL.1’s `requirement_phrasing` terms and the [published rule](../tool-integration.md#claim-contains-requirement-phrasing). Mask embedded quotes without joining phrases across them. Run the same English markers in every locale. Show the interpretation with the candidate and keep CL.1 in the review even when the check is clear. Leave `check-claim-is-proposition` as a suggested check.

Verify [all four markers](../conformance/cases/cl1-requirement-markers.json), [quotes](../conformance/cases/cl1-requirement-quotes.json), [clear cases including Japanese](../conformance/cases/cl1-requirement-clear.json) and [ambiguous uses of must](../conformance/cases/cl1-requirement-ambiguous.json). Both ambiguous statements trigger a candidate. The reviewer decides whether either warrants a finding.

### Update claim passes (#66)

Refresh the catalogue, both generated validators, authoring rules and cached prompts together. Keep the 0.15.0 validator for historical results. The trigger for `check-explicit-strategy` is unchanged.

1. Rebuild requests, response validators, scoring keys and coverage counts from `review_passes`. Keep all four claim passes. Structure now requires ten assessments including AR.2, bringing the total to 36. Request AR.2 even when the pre-check is clear. Keep AR.2 in `strategy_review`.
2. Send the revised candidate interpretation and AR.1/AR.2 notes. For a GSN Goal or CAE Claim, inspect direct child claims in `CHILDREN` even when `STRATEGY` is populated. Offer to insert a missing step only on the affected branches. Offer to reword an existing strategy or argument in its own review.
3. Recheck earlier claims flagged by this pre-check. In [mixed branches](../conformance/cases/ar2-mixed-branches.json), both G1 and C1 trigger. An unexplained inference warrants a finding on the parent. An adequately explained one warrants `no_finding`. With only [direct evidence](../conformance/cases/ar2-direct-evidence-only.json) or [a strategy](../conformance/cases/ar2-through-strategy.json), expect `not_applicable` for AR.2 on the claim. If missing data prevents a decision, use `cannot_judge` and identify the blocking package.

See [why the parent owns a missing step](architecture.md#who-reviews-a-missing-reasoning-step).

## Upgrade from 0.14.0 to 0.15.0

Use contract 5.1.0. Replace both validators, catalogue and cached prompts as a unit. Rebuild packets even for a cached 0.15.0 development snapshot on contract 5.0.0. Keep historical validators with their results. Send the shorter `review_result.instruction` and the relevant package guidance and neighbour notes in every applicable pass.

### Rebuild claim passes (#106, #110)

Read `claim_review.review_passes` from the new catalogue. Keep the four pass IDs. Move LF.5 and LF.7 from `reasoning` to `sufficiency` alongside RD.3 and SU.1. Send all four together with their neighbour notes so one reviewer can choose a single guideline for the same defect. Refresh both questions and the sufficiency display name. The pass sizes are 9 for wording, 9 for structure, 11 for sufficiency and 6 for reasoning.

For tools already using the 11-guideline sufficiency pass, keep the same assignments. Refresh the sufficiency question and first LF.7 review prompt verbatim. Keep LF.2 in reasoning. Include both LF.2 neighbour notes there and the reciprocal notes with LF.5 and RD.3 in sufficiency, even when the neighbour is outside the request. Check the delivered text against [claim-review-wording.json](../tests/fixtures/claim-review-wording.json).

Rebuild request lists, pass-specific response constraints, the review result validator and benchmark scoring keys. Reject assessments sent to the former pass, including retained results after a timeout. Restart in-flight reviews when switching revisions. Keep old results paired with their original validator. Key development caches by revision or catalogue digest because earlier snapshots can carry the same version numbers.

### Claim review (#108)

Register optional `SIBLING_CLAIMS` and record its availability on performed reviews. From the full graph, follow support links up one step to every strategy or CAE argument, then down one step to other claims. Ignore context links. Deduplicate (strategy ID, claim ID) pairs, sort by strategy then child in argument order and send the first six rows across all parents. Keep the same sibling under both strategies when shared. For example, when reviewing the departure claim G2, send the restart claim G4 as follows.

```json
{"siblings":[{"strategy_id":"S1","element_id":"G4","text":"Restart leaves departure inhibited."}]}
```

With no parent strategy or no sibling, send an empty array and state `empty`. Use `not_implemented` or `withheld` when appropriate. For eight rows with six sent record `{"state":"partial","omitted":{"siblings":2}}`. Send the SIBLING_CLAIMS rationale with the statements. If G4 describes the restart case in other words, G2 has no gap for that case. If the assignment is uncertain, leave that question to the strategy review.

### Evidence review (#107)

For every sent `supported_claims` target, inspect its immediate supporting evidence children before truncating any routes. Exclude the selected evidence and local away references leading to it. Keep distinct remaining IDs in argument order, including other local away evidence. Skip strategies, descendants and contextual attachments. Omit both new fields on intermediates.

| What the adapter knows | Fields on the target |
| --- | --- |
| No other direct evidence | `"other_evidence_ids":[]` |
| Direct inventory unknown | Omit both fields. The target and its via links still count as supplied. |
| Two other items | `"other_evidence_ids":["E2","E3"]` |
| Six others, four sent | `"other_evidence_ids":["E2","E3","E4","E5"],"other_evidence_omitted":2` |

For cuts, mark `SUPPORTED_CLAIMS` partial. Sum per-target counts into `package_availability.SUPPORTED_CLAIMS.omitted.other_evidence_ids`. Count a dropped target only under `supported_claims`. Never infer the absence of indirect support from a direct inventory.

### Packet budget and judgments

Measure the serialized request including instructions and metadata against 64,000 characters before sending. The list limits are ceilings. Send shorter prefixes as needed, retaining whole statements, per-target counts and package state. Even a zero-length prefix with counted omissions is partial. Reserve space for counts and remeasure. If necessary use the existing pass split and signal failure if required content still cannot fit. Never silently clip JSON.

- Forward the EV.7 pre-check interpretation even on clear. Check ownership and each control in the citation and linked records (#105).
- In sufficiency, use RD.3 only for a hidden statement of what is excluded, not covered or unresolved. If comparing a reported range, sample or date with the claim reveals overgeneralization, use LF.5. LF.7 needs an unanswered adverse result. Reserve SU.1 for a distinct overlooked challenge.

## Retained assessments (#82)

Refresh `dist/review_result.schema.json`. Check guideline IDs within each pass before indexing results by ID. Reject a duplicate even when the assessments agree. Preserve the raw response for diagnosis according to your retention policy. A failed pass may retain zero or more distinct assigned assessments and requires a reason. Keep multiple defects under one guideline together in its `findings` array. Count only completed passes toward coverage.

## Assemble the result

1. Read the profile's `required_data` and `optional_data` from `dist/sccg.full.json`. Find the package with role `selected_element`. If it is empty, withheld or unimplemented, skip reviewer calls. Record its state, a reason and an empty pass list. Supporting states are optional in this case.
2. Otherwise freeze one set of packets across all passes. Record every package in the profile, including optional packages and those that block no judgment. Use the registry's availability states. Distinguish an empty source from a source the tool lacks (`not_implemented`) and data deliberately withheld. If the packets change between passes, start a new review.
3. For any supporting list with omissions, copy positive per-field counts to `package_availability[package].omitted` and use state `partial`. Count applicable items left out and candidates whose relevance could not be checked, each once. This includes truncation at `max_items`. Omit counts for every other state. Remove the old root `partial_packages` map.
4. Send package states, the updated availability instructions and the profile's review instructions with each request. Request assessments from the reviewer. Change the structured response for `cannot_judge` from `{package, state}` to `{package, reason}`. Require a specific explanation. Resolve the package against the profile's supporting packages. Never copy a state from reviewer output.
5. Assemble the root in the tool. Reject duplicate JSON keys before parsing discards them. Validate packets against `dist/data_package_payloads.schema.json` and the assembled result against `dist/review_result.schema.json`. Compare states and counts with the actual packet snapshot. JSON Schema alone cannot verify what was sent.
6. Display availability from the root, including packages no assessment mentions. Track completed passes separately from judgments. A complete review can include `cannot_judge`. Exclude `not_performed` from completed reviews.

For upgrades from 0.12.2, also retain paths ending at inaccessible citations. Preserve `cites` and mark only the citing path element with `citation_unavailable: true`. A populated EVIDENCE_PATH can be available while EV.1 still needs the unavailable target. Check element/profile compatibility, unique pass IDs and full pass coverage for completed reviews.

## Evidence and justification traversal (#78)

Update the evidence adapter even if it already reads an earlier contract 5 snapshot. Replace optional `EVIDENCE_PATH` with required `SUPPORTED_CLAIMS` in `evidence_review`, including the availability map and blocker IDs. Refresh both generated schemas. Keep `PARENT` immediate. A strategy may be the parent without saying what the test must establish.

For example, report E covers indoor detection. Indoor claim GI uses it through SI and outdoor claim GO uses it through SO. A reviewer can now identify GO in a finding's `concerns` without questioning the indoor use. The packet below is the shape for this example.

```json
{
  "supported_claims": [
    {"element_id": "GI", "element_type": "GSN Goal", "text": "Indoor latency is at most 80 ms.", "via": ["SI"], "other_evidence_ids": []},
    {"element_id": "GO", "element_type": "GSN Goal", "text": "Outdoor latency is at most 80 ms.", "via": ["SO"], "other_evidence_ids": []}
  ],
  "intermediates": [
    {"element_id": "SI", "element_type": "GSN Strategy", "text": "Use indoor trials.", "via": ["E"]},
    {"element_id": "SO", "element_type": "GSN Strategy", "text": "Use outdoor trials.", "via": ["E"]}
  ],
  "unresolved_references": []
}
```

1. Walk backwards from E along incoming support and incoming away evidence citations. Through GSN strategies or CAE arguments, stop **each branch** at its first claim. A counter claim, defeater, confidence argument, warrant or side-claim (any element with the role `challenge` or `justification`) also ends a branch and goes in `supported_claims`. Evidence for one of these is attached, so never report it as `empty`. A latency report may directly establish a timing bound without establishing the top-level safety claim. Exclude context and challenge links.
2. Record each link toward E in `via`, including links to previously visited nodes. A direct claim has `via: ["E"]`. Retain only nodes reachable back down from an element that ends a branch. Visit each node once in each walk. Shared steps appear once even if exponentially many routes pass through them. Ignore cycles when reading a route.
3. Order each list by minimum distance from E, breaking ties by argument order. Order each set of IDs by argument order. Keep the first 100 claims and 200 intermediates. Count omitted nodes per list, retain their IDs in links and treat gaps as partial information.
4. An away solution can have local uses even when its target cannot be loaded. Include the selected reference in `unresolved_references` with `cites` and `citation_unavailable: true` in that case. Do not invent links to absent modules. If a necessary connection cannot be established, explain that limitation under `cannot_judge`. A genuinely unattached solution with no unresolved reference yields three empty lists.
5. Keep downward `EVIDENCE_PATH` for claims and strategies unchanged. Use `supported-claims-shared-report-gsn` for the [editor example](examples/shared-evidence/README.md). Exercise `supported-claims-shared-report`, `ev1-away-solution` and `ev1-evidence-through-strategy` against the adapter. Verify that a single report used under two different scopes preserves both routes.

## Justification evidence (#97)

Keep `EVIDENCE_PATH` optional in `justification_review`. If upgrading from an earlier contract 5 snapshot, replace `qualified_ids` with `support_origins` in the packet builder, types and reviewer input. Rebuild the traces because the earlier packet can lack the justification's own evidence.

- Always start at the selected justification, even when it qualifies no element. Add every element it qualifies and each assurance claim point's marked element or relationship source. Deduplicate starts.
- Walk support and citations independently per start. Context and assurance claim points identify starts only. Include a start on its own path only if it is evidence or an unresolved citation. Preserve `cites` and `citation_unavailable` at inaccessible targets.
- Merge by element ID. On every returned path element and evidence item include the contributing start IDs once in argument order in `support_origins`. Omit this field outside justification reviews. Sort by minimum distance then argument order before applying the 200 path element and 100 evidence item limits. Count each omitted item once per field.
- Pass the profile's evidence path rationale to the reviewer. An origin records structural reachability. It does not settle whether a factual assertion needs evidence or the evidence is adequate.

Check both directions using `supported-claims-other-elements`. When reviewing CA1, the calibration strategy S1 and calibration record Sn2 have origins `["CA1"]`. Interlock report Sn3 has `["G1"]`. If the same record served both purposes, its single entry would carry `["G1", "CA1"]`. Reviewing W1 must return Ev1 with `["W1"]`. Selecting Sn2 for evidence review must still stop at CA1.

## Challenge scope and shared ancestors (#79, #62)

Add `INHERITED_CONTEXT` to the required packages and availability map for `challenge_review`, including CAE defeaters. Keep `DIRECT_CONTEXT` optional for attachments to the challenge itself. Include the inherited package's rationale from `data_rationale.required` in the reviewer request. A challenge about unexpected rain may dispute the assumption that a robot reaches shelter in time. Relying on that assumption alone to reject the challenge would be circular.

Treat each challenged target as an immediate parent. Walk upward separately through each target, excluding the selected challenge and stopping cycles within each walk. Merge context and assumptions by ID before applying the existing list limits. In every profile, keep the minimum `distance` and all contributing parents once in `through`, in parent order. A longer route still counts. The `challenge-target-scope` fixture exercises this for a challenge and a report. Both inherit A1 with `distance` 1 and `through` ["G2", "G3"].

Review SU.11 separately for each target and identify affected targets in `concerns`. If missing scope prevents judgment, use `cannot_judge` with `INHERITED_CONTEXT` and a reason. Other assessments can proceed.

## Shared direct and inherited context (#83)

Build `DIRECT_CONTEXT` and `INHERITED_CONTEXT` independently from the same snapshot. Deduplicate by element ID within each list. Apply each list's limit and record its omissions independently. An unavailable or truncated package must never suppress an attachment in the other one. Exclude the selected element itself from the ancestor walk, including the first step of a self-loop.

In `challenge-target-scope`, H carries C1 and A1 directly and inherits both through G2 and G3. Keep each ID once per package. The inherited entries retain `distance` 1 and `through` ["G2", "G3"]. The direct attachment contributes no distance. Sn1 has the same inherited entries and no direct attachments.

Use unambiguous element IDs across modules. Equal text under different IDs does not establish identity. If the same ID has inconsistent text or type within a snapshot, report an integration error before review. A consolidated display can show one item with both relationships. Preserve the separate package states and counts and refresh `review_result.instruction` so reviewers avoid treating repeated attachments as independent corroboration or defects.

## Limits on a glossary search

A tool may limit how it searches a glossary, for example by term length. If two glossary terms exceeded the limit, send the matching terms you found and record `"PROJECT_GLOSSARY": {"state": "partial", "omitted": {"terms": 2}}` in the result. The count describes skipped candidates. It does not establish that the reviewed element uses either term. Exclude checked nonmatches from the count.

If no matches were found, still send `{"terms": []}` with the same partial state and counts. Use `empty` only after a complete search with no matches. A reviewer who needs those definitions for CL.5 should report `cannot_judge` and explain the search limitation. Keep independently established findings. Apply the same rule to incomplete lists in `STANDARD_LINKS` and `CHANGE_HISTORY`. Selected elements still require state `available` for a performed review.

## Examples

A subject withheld before review needs no supporting packets.

```json
{
  "sccg_version": "0.15.0",
  "profile_id": "claim_review",
  "element_id": "G1",
  "element_type": "GSN Goal",
  "status": "not_performed",
  "reason": "The supplier withheld the selected claim.",
  "package_availability": {"SELECTED_CLAIM": {"state": "withheld"}},
  "passes": []
}
```

A completed single-pass review can record both a blocked judgment and an optional package the tool cannot build.

```json
{
  "sccg_version": "0.15.0",
  "profile_id": "challenge_review",
  "element_id": "CC1",
  "element_type": "GSN Counter Claim",
  "status": "complete",
  "package_availability": {
    "SELECTED_CHALLENGE": {"state": "available"},
    "PARENT": {"state": "available"},
    "INHERITED_CONTEXT": {"state": "available"},
    "CHILDREN": {"state": "partial", "omitted": {"child_elements": 3, "relationship_types": 3}},
    "DIRECT_CONTEXT": {"state": "empty"},
    "CHANGE_HISTORY": {"state": "not_implemented"}
  },
  "passes": [{
    "profile_id": "challenge_review",
    "pass_id": null,
    "status": "completed",
    "assessments": [
      {"guideline_id": "CL.1", "code": "no_finding"},
      {"guideline_id": "CL.4", "code": "no_finding"},
      {"guideline_id": "AR.1", "code": "no_finding"},
      {"guideline_id": "SU.11", "code": "cannot_judge", "cannot_judge": {
        "package": "CHILDREN",
        "reason": "An omitted branch could contain the response to the challenge."
      }}
    ]
  }]
}
```

## Stored results and rollout

Keep historical results and their original catalogue versions. Validate them with their original schemas. Version 4 results can omit unreported package states and blocker explanations. Do not infer availability from silence or relabel old results as version 5. If the original packets are unavailable, retain the legacy view or run a fresh review.

Before switching writes, exercise both examples and the `ev1-citation-not-available` and `ev1-mixed-citations` conformance fixtures in the adapter. Verify that a repeated assessment state, missing optional package or unavailable subject in a completed result fails validation.
