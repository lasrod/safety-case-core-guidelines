---
title: Changelog
description: What changed in each version of the SCCG contract and content, and what a tool has to do about it.
---

# Changelog

What changed in each version, newest first, and what a tool has to do about it. `contract` is `schema_version`, and `content` is `sccg_version`. See [what the two versions promise](tool-integration.md#versioning-and-compatibility).

This page starts at content `0.18.0` and contract `6.0.0`. For older versions, see the [changelog as released with 0.20.0](https://github.com/lasrod/safety-case-core-guidelines/blob/0.20.0/CHANGELOG.md).

Changes in content `0.21.0`, from `0.20.0`, with contract `7.0.0` ([#143](https://github.com/lasrod/safety-case-core-guidelines/issues/143)). No guideline or pre-check changes. Refresh the catalogue, both validators and cached prompts together.

- **`EVIDENCE_ITEM`** is no longer part of `claim_review` and `justification_review`. Stop sending it there. Those reviews never said which document to describe when there are several, and none of their guidelines depends on a document's version, date or owner. They still get the evidence elements in `EVIDENCE_PATH`. `evidence_review` still requires the package, and its description now says which document it is about.

A justification review can no longer see that a document it calls approved is recorded as a draft. To check the documents, [review each evidence element](tool-integration.md#check-a-claim-against-its-evidence) too. A stored review needs repeating only if its packet had `EVIDENCE_ITEM` and a finding relied on it.

Changes in contract `7.0.0`, from `6.2.0` ([#143](https://github.com/lasrod/safety-case-core-guidelines/issues/143)). A result of `claim_review` or `justification_review` must leave `EVIDENCE_ITEM` out of `package_availability`, where contract 6 required it. `cannot_judge` cannot name it either. A tool that reads the package list from the profile only has to accept the new major. No file, key or field changes. Keep checking a stored result against the schema of its own `sccg_version`.

Changes in content `0.20.0`, from `0.19.0`, with contract `6.2.0` ([#133](https://github.com/lasrod/safety-case-core-guidelines/issues/133), [#135](https://github.com/lasrod/safety-case-core-guidelines/issues/135)). No guideline, pre-check, field or schema shape changes. Refresh the catalogue, both validators and cached prompts together. Send the revised PARENT rationale of `claim_review`, `strategy_review`, `evidence_review`, `assumption_review`, `justification_review` and `context_review`, and check these in the packet builder:

- **What an away copy challenges**: list it in `PARENT` of the element the copy repeats, whatever its type, and follow it in `INHERITED_CONTEXT`. Without it, evidence used only to challenge in another module looked unattached, and SU.11 not applicable. When several challenges reach one `parent_element` or `relationship_challenge`, give `resolution` only if all have the same one.
- **What away evidence supports**: list the claim or strategy it directly supports in `PARENT` of the evidence it repeats, and follow it in `INHERITED_CONTEXT`. Each `inherited_element` names it in `through`. Without it, a report cited in another module was reviewed without the scope of that use. A claim reused through an away goal keeps its own scope.
- **A confidence argument that also challenges something**: `INHERITED_CONTEXT` starts at the target and at what CONFIDENCE_OF names. The target alone used to replace it.
- **`STRATEGY`**: leave out a strategy that the element only challenges.
- **A parent attached in several ways**: `relationship_type` is `challenges` first, then supported by, in context of, and end of challenged relationship. An element that supports and challenges the same one stays in its `CHILDREN`.
- **A challenge made by several elements together**: each `challenge` row in `CHALLENGES` has the standing of the whole challenge.
- **`challenged_relationship`**: relationships with the same kind and ends are one, so send one row per challenging element.

Compare `challenge-from-away-copy`, `evidence-scope-through-copies`, `confidence-argument-challenges`, `challenge-and-support`, `challenge-joint` and `challenge-parallel-relationships`. Repeat a stored review only if these rules change its packet, or if its evidence both supports and challenges. Build the packet again to tell: a change can also come from an ancestor, through `INHERITED_CONTEXT`.

Changes in contract `6.2.0`, from `6.1.0` ([#129](https://github.com/lasrod/safety-case-core-guidelines/issues/129)), additive. **`recorded_on`** is optional on `challenge`. It names the away element on which the challenge is recorded.

Changes in content `0.19.0`, from `0.18.0`, with contract `6.2.0` ([#129](https://github.com/lasrod/safety-case-core-guidelines/issues/129)). No guideline, review profile or pre-check changes. A tool that does not send `CHALLENGES` has nothing to change. Otherwise, refresh the catalogue and both validators together, and check these in the packet builder:

- **`resolution`**, on `challenge` and wherever its rule is used: an undecided reply leaves a challenge `open`. If the tool reads the notation's defeat marks, no mark on the challenge or its target means `open`. 0.18.0 said never to infer `open` from a missing record.
- **`challenged_relationship`**: list a challenged step that joins several elements link by link. List a challenge to another challenge's link to a relationship as a challenge to that other challenge.
- **`CHALLENGES`**: include the challenges recorded on away elements that repeat the selected element, with `recorded_on`. Rows with the same challenging element are one challenge.

Compare `challenge-standing`, `challenge-relationships` and `challenge-away-copy`. A stored review needs repeating only if its packet left out a challenge, or gave a `resolution` that these rules change.

Changes in contract `6.1.0`, from `6.0.0` ([#126](https://github.com/lasrod/safety-case-core-guidelines/issues/126)), all additive. A tool that sends none of the new fields has only one thing to change: record the availability of the new package.

- **`CHALLENGES`** is a new optional package in every profile. It lists the challenges to the selected element and to the relationships it is an end of, each with an optional `resolution` (`open`, `answered` or `sustained`). Record it in `package_availability` on every performed review, as `not_implemented` when the tool has no source for it. An `empty` package says the case records no challenge.
- **`name`** is optional on every `SELECTED_*` package and on the `element` item, so every item that extends it can carry it too.
- **`undeveloped_elements`** is an optional list in `EVIDENCE_PATH`. A tool that sends it can report the package as `available` when `evidence_items` is empty. The state alone then no longer says that evidence was reached. Read `evidence_items`, `citation_unavailable` and any omitted counts for that.
- **`element_type`**, with `source_type` for `Other`, is optional on `prior_finding`.
- **`challenged_relationships`** and `resolution` are optional on `parent_element`, so a review of the challenge sees where it stands. Each entry is a `relationship_challenge`. A challenge to a relationship lists both ends in `PARENT`, and inherits context through the end the relationship leaves.
- **`marker_matching`** is a new top-level key that says how to match marker terms, and **`localized_terms`** is an optional list on a marker, by language and matching rule ([#119](https://github.com/lasrod/safety-case-core-guidelines/issues/119)). A tool that ignores both still runs the English terms, but does not give SCCG's result on Japanese text.

Changes in content `0.18.0`, from `0.17.0`, with contract `6.1.0` ([#126](https://github.com/lasrod/safety-case-core-guidelines/issues/126)). Refresh the catalogue, both validators and cached prompts together. Send the `CHALLENGES` rationale of the profile with the package: a recorded challenge is not reported again under SU.1, and in a claim review its resolution is assessed under SU.11. Send the revised `EVIDENCE_PATH` rationale of `claim_review` and the revised SELECTED_CONTEXT rationale of `context_review`. In `strategy_review`, `evidence_review`, `assumption_review` and `justification_review`, the challenge's own review judges whether it is resolved. In `challenge_review`, the package lists challenges to the selected challenge. Read `name` with `text` on SELECTED_CLAIM, SELECTED_STRATEGY, SELECTED_EVIDENCE, SELECTED_CONTEXT, SELECTED_ASSUMPTION, SELECTED_JUSTIFICATION and SELECTED_CHALLENGE. The new `challenge` item names a challenged link in a `challenged_relationship`. A `prior_finding` filed under another role settles no guideline of the current review. Compare `challenges-by-target`, `undeveloped-below` and `element-names`.

Counter-evidence ([#120](https://github.com/lasrod/safety-case-core-guidelines/issues/120)): `evidence_review` now applies SU.11, so its results need one more assessment. It is `not_applicable` unless the evidence challenges something. The evidence rows of `authoring_guidance.element_rules` list SU.11 too. The `parent_element` item says where the challenge stands and names each challenged relationship as a `relationship_challenge`. Send the revised PARENT rationale of that profile, the new review prompts of EV.6 and SU.11, and the revised descriptions of PARENT, SUPPORTED_CLAIMS and INHERITED_CONTEXT. CL.1 and EV.6 cite GSN v3 §1:6.4.

Japanese markers ([#119](https://github.com/lasrod/safety-case-core-guidelines/issues/119)): match all terms as `marker_matching` says. CL.1, EV.4, EV.7 and EV.8 have Japanese terms, so `check-claim-requirement-phrasing`, `check-challenge-requirement-phrasing`, `check-evidence-citation-precision`, `check-evidence-control-attributes` and `check-evidence-state-fixed` give new results on Japanese text. English terms now also match directly beside Japanese characters. Compare `cl1-requirement-japanese` and `evidence-japanese`. In `cl1-requirement-clear`, the Japanese obligation is replaced by a German one.

Sources ([#46](https://github.com/lasrod/safety-case-core-guidelines/issues/46)): the CAE website was reconsulted on 27 December 2026. The original consultation date remains unknown. No review changes.

Changes in contract `6.0.0`, from `5.1.0` ([#63](https://github.com/lasrod/safety-case-core-guidelines/issues/63)). Replace `selectable_elements` with `element_types`. Filter by presence of `element_role` before selecting a review. Replace the catalogue and validators together. Send canonical names in packets, including GSN Choice, GSN Module Reference and GSN Contract Reference. Replace empty types with `Unknown`. Use `Other` with `source_type` for known unmapped types.
