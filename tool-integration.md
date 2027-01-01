---
title: Tool integration
description: Secondary documentation for engineers integrating SCCG into review tooling, authoring tools, AI assistants, and MCP servers.
---

# Tool integration

This page is for engineers who want to integrate SCCG into a tool. The main guidelines remain on the home page; this page explains the machine-readable assets, how to carry SCCG into an authoring or AI-assisted workflow, and the generated review-profile documentation that sits behind them.

**New to SCCG? Read [Start here](docs/start-here.md) first.** This page is the reference behind it. The [review approach](docs/review-approach.md) follows one review from evidence to finding. Before implementing traversal, compare [two arrangements of the same evidence](docs/architecture.md#two-views-of-the-shared-report) and [why PARENT, SUPPORTED_CLAIMS and EVIDENCE_PATH answer different questions](docs/architecture.md#why-three-views-of-support).

## What this page covers

- Which generated files tools should consume.
- How to carry SCCG into an AI, agent, or MCP integration, and what such a tool may and may not claim.
- How review profiles describe reusable review features.
- Which data packages a tool needs to provide for each profile, and what a review may still conclude when one is missing.
- Which deterministic pre-checks are available as candidate signals.
- How element names map onto notation-neutral element roles.

<!-- BEGIN GENERATED: tool-overview -->
## Tool-facing assets

A tool loads one file, `dist/sccg.full.json`, rather than the authored YAML in `content/`. Contract 4.0.0 retired the other files `dist/` used to carry; the [changelog](CHANGELOG.md) says where each one's content now sits.

### Core files


- [dist/sccg.full.json](dist/sccg.full.json): The catalogue: guidelines, retired guidelines, review profiles and the pass instruction and merge rule, data packages with their field and item types, pre-checks, and the resolved authoring guidance. It is the one file a tool loads, for review, authoring and retirement alike. Each section's keys sit at its root, except authoring guidance, which sits under authoring_guidance. schemas/sccg.full.schema.json validates it.

- [dist/data_package_payloads.schema.json](dist/data_package_payloads.schema.json): JSON Schema, generated from the catalogue, for the content a tool sends in each data package: definitions/<package id> for a package, such as definitions/PARENT, and definitions/<item type> for an item. A tool can check what it sends against it.

- [dist/review_result.schema.json](dist/review_result.schema.json): JSON Schema, generated from the catalogue's review_result and review profiles, for what a review returns: one assessment for every guideline of each pass, with its code, findings that cite one guideline each, and the pass and review states. A completed pass is checked to assess each of its guidelines exactly once.

- [schemas/sccg.full.schema.json](schemas/sccg.full.schema.json): JSON Schema contract for dist/sccg.full.json. It reuses the authored files' schemas below, section by section.

- [schemas/sccg.schema.json](schemas/sccg.schema.json): JSON Schema contract for the canonical document metadata model.

- [schemas/guideline_category.schema.json](schemas/guideline_category.schema.json): JSON Schema contract for authored guideline category files.

- [schemas/references.schema.json](schemas/references.schema.json): JSON Schema contract for the reference source registry.

- [schemas/review_profiles.schema.json](schemas/review_profiles.schema.json): JSON Schema contract for authored review profiles.

- [schemas/data_packages.schema.json](schemas/data_packages.schema.json): JSON Schema contract for data package metadata.

- [schemas/prechecks.schema.json](schemas/prechecks.schema.json): JSON Schema contract for deterministic pre-check metadata.

- [schemas/authoring_guidance.schema.json](schemas/authoring_guidance.schema.json): JSON Schema contract for the authoring-time guidance set.


### Review workflow model

1. Select an element whose entry in `element_types` has an `element_role`.
2. Use the profile that names its type in `applies_to`.
3. Collect the required data packages and any useful optional data. Only the selected element is mandatory. Report any other package you cannot supply as `not_implemented`, even where the profile calls it required.
4. Run deterministic pre-checks where they exist.
5. Apply guideline judgment and cite SCCG guideline IDs in the result.

### Authoring workflow model

1. Deliver the authoring guidance set below while the author or agent is writing.
2. Write or change an element.
3. Run the mechanical checks the tool implements, and report which checks ran.
4. Offer the repair each guideline prescribes, rather than rewriting the argument.
5. Leave judgment to a review; authoring-time checks are not a conformance statement.

### Element vocabulary

Use the exact `element` name from `element_types` for `element_type`. Map by meaning and preserve the notation the author sees. Only entries with an `element_role` can start a review. A dash means the field is absent. Other elements can appear in supporting data where the package permits them.

Keep references and choices distinct. Use `Unknown` when the source gives no type. For a known type with no mapping, use `Other` and supply the original name in `source_type`. Omit that field in all other cases. Never assign a role from the wording alone.

| Element | Notation | Element role |
| --- | --- | --- |
| GSN Goal | GSN | claim |
| GSN Strategy | GSN | strategy |
| GSN Solution | GSN | evidence |
| GSN Context | GSN | context |
| GSN Assumption | GSN | assumption |
| GSN Justification | GSN | justification |
| GSN Confidence Argument | GSN | justification |
| GSN Counter Claim | GSN | challenge |
| CAE Claim | CAE | claim |
| CAE Argument | CAE | strategy |
| CAE Evidence | CAE | evidence |
| CAE Context | CAE | context |
| CAE Assumption | CAE | assumption |
| CAE Warrant | CAE | justification |
| CAE Side-warrant | CAE | justification |
| CAE Side-claim | CAE | justification |
| CAE Defeater | CAE | challenge |
| GSN Choice | GSN | — |
| GSN Module Reference | GSN | — |
| GSN Contract Reference | GSN | — |
| Unknown | — | — |
| Other | — | — |


### Data package fields

What each field of each package carries. Use these names for package contents and omission counts. The review only sees published fields.

| Package | Field | Required | Type | Meaning |
| --- | --- | --- | --- | --- |
| `SELECTED_CLAIM` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_CLAIM` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_CLAIM` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_CLAIM` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_CLAIM` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_CLAIM` | `undeveloped` | no | boolean | Whether the element is deliberately marked undeveloped, as true or false. |
| `SELECTED_CLAIM` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_CLAIM` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SELECTED_STRATEGY` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_STRATEGY` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_STRATEGY` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_STRATEGY` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_STRATEGY` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_STRATEGY` | `undeveloped` | no | boolean | Whether the element is deliberately marked undeveloped, as true or false. |
| `SELECTED_STRATEGY` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_STRATEGY` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SELECTED_EVIDENCE` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_EVIDENCE` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_EVIDENCE` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_EVIDENCE` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_EVIDENCE` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_EVIDENCE` | `undeveloped` | no | boolean | Whether the element is deliberately marked undeveloped, as true or false. |
| `SELECTED_EVIDENCE` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_EVIDENCE` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SELECTED_CONTEXT` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_CONTEXT` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_CONTEXT` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_CONTEXT` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_CONTEXT` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_CONTEXT` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_CONTEXT` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SELECTED_ASSUMPTION` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_ASSUMPTION` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_ASSUMPTION` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_ASSUMPTION` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_ASSUMPTION` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_ASSUMPTION` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_ASSUMPTION` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SELECTED_JUSTIFICATION` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_JUSTIFICATION` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_JUSTIFICATION` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_JUSTIFICATION` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_JUSTIFICATION` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_JUSTIFICATION` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_JUSTIFICATION` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SELECTED_CHALLENGE` | `element_id` | yes | string | The identifier of the selected element in the tool's model. |
| `SELECTED_CHALLENGE` | `element_type` | yes | string | The exact name from element_types with the review role of this selected package. |
| `SELECTED_CHALLENGE` | `text` | yes | string | The full text of the selected element as the author wrote it. |
| `SELECTED_CHALLENGE` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `SELECTED_CHALLENGE` | `status` | no | string | The element's lifecycle status in the tool, such as draft, in review, or approved. |
| `SELECTED_CHALLENGE` | `undeveloped` | no | boolean | Whether the element is deliberately marked undeveloped, as true or false. |
| `SELECTED_CHALLENGE` | `tags` | no | list of string | Labels the tool or the author attached to the element. |
| `SELECTED_CHALLENGE` | `notes` | no | string | Free-text notes attached to the element that are not part of its text. |
| `SIBLING_CLAIMS` | `siblings` | yes | list of sibling_claim | One row per distinct strategy and sibling pair, ordered by parent then child in argument order. A sibling shared through two strategies appears under both. No parent strategy or no siblings gives [] and empty. Apply one limit across parents. Report partial and count omitted rows in omitted.siblings on any cut. |
| `PARENT` | `parent_elements` | yes | list of parent_element | Each element the selected element is directly attached to, or that an away element repeating it challenges or, for evidence, supports, once, in argument order (the order in which the tool holds the elements, so that the same case always gives the same list), as element_id, element_type, text, relationship_type (the kind of link from that parent to the selected element, such as supported by, in context of, or challenges; where there are several, the first in the order its own meaning gives), resolution (where the parent itself is challenged), challenged_relationships (where the parent is an end of a challenged relationship; relationship_type is then end of challenged relationship, unless the parent is also attached in another way), and module (the module the parent is in, where the tool has modules). Empty at the top of the argument, and at the top of a confidence argument, which CONFIDENCE_OF ties to the case instead, unless it challenges something. |
| `CHALLENGES` | `challenges` | yes | list of challenge | One row per challenging element and target, in argument order of the challenging element. For one challenging element, the row for the selected element comes first, then its relationships in argument order of from_id and then to_id. The rows recorded on each away element follow in the same way, in argument order of the away elements. Rows with the same challenging element are one challenge, so judge it once. Several elements can also make one challenge together. Each then has its own row, with the standing of the whole challenge. |
| `CHILDREN` | `child_elements` | yes | list of child_element | Each element directly below the selected element in the argument, once, in argument order, as element_id, element_type, text, and, for an away element or a module or contract reference, cites (the element or module it stands for, which is developed elsewhere). |
| `CHILDREN` | `relationship_types` | no | list of string | The kind of link from the selected element to each child, in the same order as child_elements, and cut with it. |
| `DIRECT_CONTEXT` | `context_elements` | yes | list of element | Each context element attached directly to the selected element, once, in argument order, as element_id, element_type, and text. |
| `DIRECT_CONTEXT` | `assumptions` | yes | list of element | Each assumption attached directly to the selected element, in the same shape and order. |
| `DIRECT_CONTEXT` | `justifications` | yes | list of element | Each justification, warrant, or rationale element attached directly to the selected element, in the same shape and order. |
| `INHERITED_CONTEXT` | `ancestor_context` | yes | list of inherited_element | Each inherited context element once, with element_id, element_type, text, distance and through. Use the minimum distance across all ancestors carrying the item and include every parent reaching any of them in through, even on longer paths. Follow inherited_element ordering for through. Nearest first by distance, then in argument order. If the selected element and an ancestor both carry the same item, include it once in each applicable package before applying their separate limits. Only ancestor attachments contribute to distance and through. |
| `INHERITED_CONTEXT` | `ancestor_assumptions` | yes | list of inherited_element | Each inherited assumption once, following the same identity, attachment, distance and ordering rules as ancestor_context. |
| `CONFIDENCE_OF` | `assurance_claim_points` | yes | list of assurance_claim_point | Each assurance claim point that names the selected element as its confidence argument, once, in argument order, as relationship_type, from, and to. A confidence argument is judged as reasons for confidence in what each point marks, not as a claim that the argument has left unattached. |
| `STRATEGY` | `strategy_elements` | yes | list of strategy_element | Each connecting strategy or reasoning element, once, in argument order, as element_id, element_type, text, and strategy_context (the context, assumptions, and justifications attached to that strategy, in the same shape). Empty when there is none, as for a claim supported directly by evidence. |
| `EVIDENCE_ITEM` | `element_id` | yes | string | The identifier of the evidence element that cites the artifact. |
| `EVIDENCE_ITEM` | `element_type` | yes | string | The exact name from element_types with the evidence role. |
| `EVIDENCE_ITEM` | `text` | yes | string | The full text of that evidence element. |
| `EVIDENCE_ITEM` | `artifact_type` | no | string | The kind of artifact cited, such as test report, analysis, or review record. |
| `EVIDENCE_ITEM` | `owner` | no | string | The person or team responsible for the artifact. |
| `EVIDENCE_ITEM` | `version` | no | string | The version, revision, or issue of the artifact that is cited. |
| `EVIDENCE_ITEM` | `status` | no | string | The approval status of the cited artifact, such as draft, in review, approved, or released. |
| `EVIDENCE_ITEM` | `date` | no | string | The date of the cited version, such as its approval or release date. |
| `EVIDENCE_ITEM` | `location` | no | string | Where the cited version can be retrieved, such as a repository path or a document-control identifier. |
| `EVIDENCE_ITEM` | `cited_section` | no | string | The part of the artifact that carries the support, such as a section, table, figure, dataset, or test identifier. |
| `SUPPORTED_CLAIMS` | `supported_claims` | yes | list of support_node | The first claim, challenge or justification element on each branch, once, with its element_type saying which it is. Its via links preserve direct and indirect uses, including multiple routes through different strategies. Include other_evidence_ids per target when known, with other_evidence_omitted on a cut. |
| `SUPPORTED_CLAIMS` | `intermediates` | yes | list of support_node | Each intervening strategy or away evidence reference once, with via links toward the selected evidence. |
| `SUPPORTED_CLAIMS` | `unresolved_references` | yes | list of path_element | If the selected evidence is an away reference whose target is unavailable, include it with cites and citation_unavailable set to true. Otherwise empty. Keep local claims. Never attribute an inaccessible module's unknown contents to a specific solution. |
| `EVIDENCE_PATH` | `path_elements` | yes | list of path_element | The non-evidence elements from the starting points on paths to evidence or unavailable citations, including the citing elements marked citation_unavailable, once, as element_id, element_type, text, module (where the tool has modules), and cites (for an away element or a module or contract reference, what it stands for), nearest the start first by the fewest links down, then in argument order. Following a citation counts as one link. |
| `EVIDENCE_PATH` | `evidence_items` | yes | list of path_element | The evidence elements reached from the starting points, once, in the same shape, nearest the start first by the fewest links down, then in argument order. |
| `EVIDENCE_PATH` | `undeveloped_elements` | no | list of path_element | Each claim or strategy below the starting points that is deliberately marked undeveloped, once, in the same shape and order, whether or not it is on a path to evidence. Follow the same links and citations. Leave out the starting points, because the selected element's own mark is in its undeveloped field. An empty list means none was found in the support the tool could follow. An absent field means the tool does not say. These elements are not evidence, so a populated list here never establishes a path to evidence. |
| `EVIDENCE_BASIS` | `acceptance_criteria` | no | string | The criteria the evidence has to meet for the claim, such as pass conditions or required results. |
| `EVIDENCE_BASIS` | `coverage` | no | string | What the evidence covers and what it does not, such as conditions, functions, or hazards. |
| `EVIDENCE_BASIS` | `thresholds` | no | string | The numeric limits the results are judged against. |
| `EVIDENCE_BASIS` | `scenario_set` | no | string | The scenarios, test cases, or data set the evidence was produced from, and where they came from. |
| `EVIDENCE_BASIS` | `configuration` | no | string | The system, software, and sensor configuration the evidence applies to. |
| `EVIDENCE_BASIS` | `limitations` | no | string | Known limitations, exclusions, and unfavourable results recorded for the evidence. |
| `PROJECT_GLOSSARY` | `terms` | yes | list of term | Each project term used in the reviewed elements, with its definition. |
| `STANDARD_LINKS` | `linked_requirements` | yes | list of linked_requirement | Each external standard requirement or guidance clause linked to the reviewed elements, with its identifier and, where available, its text. |
| `CHANGE_HISTORY` | `review_comments` | no | list of review_comment | Remarks a person recorded against the reviewed elements, with author and date where known. |
| `CHANGE_HISTORY` | `prior_findings` | no | list of prior_finding | Findings an earlier review, by a person or a tool, raised against the reviewed elements, each with the ids of the guidelines it cites, its status, and the problem it states. |
| `CHANGE_HISTORY` | `proposal_history` | no | list of proposal | Changes proposed to the reviewed elements, and whether each was accepted, rejected, or is still pending. |
| `CHANGE_HISTORY` | `baseline` | no | baseline | The baseline, version, or snapshot of the case the elements are reviewed in, and whether they changed since the last reviewed baseline. |
| `USER_REVIEW_INTENT` | `review_intent` | yes | string | The concern or question the user asked the review to focus on, in the user's words. |

### Item types

The shape of each object a package field carries. A field typed `list of parent_element` is a list of objects with the fields below; a type that extends another carries that type's fields too. `dist/data_package_payloads.schema.json` gives the same types as JSON Schema.

A field's type in field_types, and a field's type in an item type, is string, boolean, positive integer (a whole number of 1 or more), the id of an item type, or list of any of these, such as list of element. A list is a JSON array, and an item type is a JSON object. A package or an item may carry fields the catalogue does not name, for a tool's own use; a review is not required to read them, and they do not count towards whether a package is populated.

| Item type | Field | Required | Type | Meaning |
| --- | --- | --- | --- | --- |
| `element` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `element` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `element` | `text` | yes | string | The full text of the element as the author wrote it. |
| `element` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `element` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `parent_element` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `parent_element` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `parent_element` | `text` | yes | string | The full text of the element as the author wrote it. |
| `parent_element` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `parent_element` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `parent_element` | `relationship_type` | yes | string | The kind of link from this parent to the selected element, such as supported by, in context of, or challenges. If the element is attached to this parent in several ways, give challenges first, then supported by, then in context of, and end of challenged relationship only when there is no other. |
| `parent_element` | `challenged_relationships` | no | list of relationship_challenge | For a parent that is an end of a relationship the selected element, or an away element that repeats it, challenges, each such relationship once, in argument order of from_id and then to_id. The other end is a parent too. Omit the field when no relationship is challenged. |
| `parent_element` | `module` | no | string | The module the parent is in, where the tool has modules. |
| `parent_element` | `resolution` | no | string | Only when the selected element, or an away element that repeats it, challenges this parent itself, where that challenge stands, with the same values and rule as resolution on the challenge item. When several such challenges reach this parent, give it only if all of them have the same one. |
| `child_element` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `child_element` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `child_element` | `text` | yes | string | The full text of the element as the author wrote it. |
| `child_element` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `child_element` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `child_element` | `cites` | no | string | For an away element or a module or contract reference, the element or module it stands for, which is developed elsewhere. |
| `inherited_element` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `inherited_element` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `inherited_element` | `text` | yes | string | The full text of the element as the author wrote it. |
| `inherited_element` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `inherited_element` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `inherited_element` | `distance` | yes | positive integer | The minimum number of upward links to any ancestor carrying this item, 1 for a parent. |
| `inherited_element` | `through` | yes | list of string | Every immediate parent ID whose upward path reaches any ancestor carrying this item, including longer routes. List each once in PARENT order. At the top of a confidence argument, add the standing-in elements after them, in CONFIDENCE_OF order. |
| `assurance_claim_point` | `to` | yes | element | For a point on a relationship, the element the relationship reaches, the supporting element or the context; for a point on an element, such as a solution or a context, that element. As element_id, element_type, and text. |
| `assurance_claim_point` | `from` | no | element | For a point on a relationship, the element the relationship leaves, the claim supported or put in context, as element_id, element_type, and text. Absent for a point on an element. |
| `assurance_claim_point` | `relationship_type` | no | string | For a point on a relationship, its kind, supported by or in context of; absent for a point on an element. |
| `strategy_element` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `strategy_element` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `strategy_element` | `text` | yes | string | The full text of the element as the author wrote it. |
| `strategy_element` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `strategy_element` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `strategy_element` | `strategy_context` | yes | list of element | The context, assumptions, and justifications attached to the strategy, in argument order; empty when it has none. |
| `path_element` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `path_element` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `path_element` | `text` | yes | string | The full text of the element as the author wrote it. |
| `path_element` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `path_element` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `path_element` | `citation_unavailable` | no | boolean | Set to true exactly when traversal stops here because the tool lacks the cited target. Keep cites on that element. In EVIDENCE_PATH omit on away evidence, which counts as evidence reached. In SUPPORTED_CLAIMS also mark the selected away reference if its target is unavailable. |
| `path_element` | `cites` | no | string | For an away element or a module or contract reference, the element or module it stands for, which is developed elsewhere. |
| `path_element` | `module` | no | string | The module the element is in, where the tool has modules. |
| `path_element` | `support_origins` | no | list of string | In a justification review, list every starting element whose support reaches this item, once in argument order. Include the selected justification ID for its own support and each contributing qualified ID for the underlying argument. These IDs indicate reachability only. Omit in other reviews. |
| `support_node` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `support_node` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `support_node` | `text` | yes | string | The full text of the element as the author wrote it. |
| `support_node` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `support_node` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `support_node` | `citation_unavailable` | no | boolean | Set to true exactly when traversal stops here because the tool lacks the cited target. Keep cites on that element. In EVIDENCE_PATH omit on away evidence, which counts as evidence reached. In SUPPORTED_CLAIMS also mark the selected away reference if its target is unavailable. |
| `support_node` | `cites` | no | string | For an away element or a module or contract reference, the element or module it stands for, which is developed elsewhere. |
| `support_node` | `module` | no | string | The module the element is in, where the tool has modules. |
| `support_node` | `support_origins` | no | list of string | In a justification review, list every starting element whose support reaches this item, once in argument order. Include the selected justification ID for its own support and each contributing qualified ID for the underlying argument. These IDs indicate reachability only. Omit in other reviews. |
| `support_node` | `via` | yes | list of string | IDs one step toward the selected evidence on these routes, once in argument order. Use the selected evidence ID for a direct step. Keep IDs even if a list limit removes the referenced node. |
| `support_node` | `other_evidence_ids` | no | list of string | On each supported_claims item, list the IDs of its other immediate supporting evidence in argument order, once per ID. Exclude the selected evidence and away evidence on a via route to it. Include other direct away evidence by local ID. Ignore context, challenges and indirect support. Supply [] for a known empty list. Omit the field only when direct links are unknown or on intermediates. Maximum 4 per item. |
| `support_node` | `other_evidence_omitted` | no | positive integer | Only with a cut other_evidence_ids list, the number of additional IDs left out for this item. Include the list even when the budget leaves room for zero IDs. Sum counts across sent items under SUPPORTED_CLAIMS.omitted.other_evidence_ids and report partial. |
| `challenged_relationship` | `from_id` | yes | string | The ID of the element the relationship leaves, such as the claim supported or put in context. |
| `challenged_relationship` | `relationship_type` | yes | string | The kind of link challenged, such as supported by, in context of, or challenges. |
| `challenged_relationship` | `to_id` | yes | string | The ID of the element the relationship reaches, such as the supporting element or the context. |
| `relationship_challenge` | `from_id` | yes | string | The ID of the element the relationship leaves, such as the claim supported or put in context. |
| `relationship_challenge` | `relationship_type` | yes | string | The kind of link challenged, such as supported by, in context of, or challenges. |
| `relationship_challenge` | `to_id` | yes | string | The ID of the element the relationship reaches, such as the supporting element or the context. |
| `relationship_challenge` | `resolution` | no | string | Where the challenge to this relationship stands, with the same values and rule as resolution on the challenge item. When several challenges give this entry, give it only if all of them have the same one. |
| `challenge` | `element_id` | yes | string | The identifier of the element in the tool's model. |
| `challenge` | `element_type` | yes | string | The exact name from element_types. Use Unknown if the source gives no type, or Other with source_type if a known type has no mapping. |
| `challenge` | `text` | yes | string | The full text of the element as the author wrote it. |
| `challenge` | `name` | no | string | The element's name, where the source gives it one apart from its text and its identifier. Read it together with text. A context element can give in its name the term its text defines. Pre-checks read text only. Omit the field when there is no such name or the tool does not know. |
| `challenge` | `source_type` | no | string | Required only for Other and forbidden otherwise. Preserve the nonblank original type name, qualified by notation where needed. |
| `challenge` | `recorded_on` | no | string | Only when the challenge is recorded on an away element that repeats the selected element, or on a relationship at that away element, the ID of the away element. The challenge concerns the use of the selected element in that place, and may not hold where the element is developed. |
| `challenge` | `relationship` | no | challenged_relationship | The relationship challenged. Omit it when the challenge is to the selected element itself. |
| `challenge` | `resolution` | no | string | Where the challenge stands. open means it is neither answered nor accepted, and an undecided reply leaves it open. answered means the case records why it no longer counts against its target, or a change that meets it. sustained means it has defeated its target. Where several elements make one challenge together, each has the standing of the whole challenge, so sustained does not say that one of them alone defeated the target. If the tool reads the notation's defeat marks, no mark on the challenge or its target means open. Omit the field when the tool cannot tell, or when the case's records of the same challenge disagree, rather than assume open. |
| `sibling_claim` | `element_id` | yes | string | ID of the other claim. |
| `sibling_claim` | `strategy_id` | yes | string | ID of the shared parent strategy or argument. |
| `sibling_claim` | `text` | yes | string | The other claim's full statement. |
| `term` | `definition` | yes | string | The project's definition of the term. |
| `term` | `term` | yes | string | The term as the project writes it. |
| `linked_requirement` | `requirement_id` | yes | string | The identifier of the requirement or clause, with its standard, such as ISO 26262-8:2018 clause 9.4. |
| `linked_requirement` | `text` | no | string | The text of the requirement or clause, where the tool has it. |
| `review_comment` | `text` | yes | string | The remark as written. |
| `review_comment` | `author` | no | string | Who wrote it, where known. |
| `review_comment` | `date` | no | string | When it was written, where known. |
| `prior_finding` | `guideline_ids` | yes | list of string | The ids of the guidelines the finding cites. |
| `prior_finding` | `problem` | yes | string | The problem the finding states. |
| `prior_finding` | `status` | yes | string | Where the finding stands, such as open, resolved, or rejected. |
| `prior_finding` | `element_id` | no | string | The element the finding was raised against, where the review covers more than one. |
| `prior_finding` | `element_type` | no | string | The element's type when the finding was filed, as an exact name from element_types. Send it whenever the tool knows it. If its role differs from the element's role now, the finding was judged under another profile. It then settles no guideline of this review, so assess each one afresh. An absent field means the tool does not say. |
| `prior_finding` | `source_type` | no | string | Required only when element_type is Other and forbidden otherwise. The nonblank original type name. |
| `proposal` | `status` | yes | string | Whether the change was accepted, rejected, or is still pending. |
| `proposal` | `summary` | yes | string | What the change proposed. |
| `baseline` | `baseline_id` | yes | string | The baseline, version, or snapshot of the case. |
| `baseline` | `changed_since_last_review` | no | boolean | Whether the reviewed elements changed since the last reviewed baseline, where the tool knows. |


### Data package availability

A tool that cannot supply a package should say which of these applies, rather than omitting the package silently. A review told nothing cannot tell absent data from an unimplemented source, and may report a sufficiency finding that is an artifact of what it was not shown.

- `available`: The package is supplied with its required fields present and no counted omissions, and at least one of its fields is populated. A field is populated when its value is anything other than null, an empty string, an empty list, or an empty object. The same rule applies to every package, whether or not it has required fields.
- `not_implemented`: The tool has no source for this package at all.
- `empty`: The tool has a source for this package and this case has nothing in it after checking all candidates, so none of its fields is populated. That is a fact about the case, for example a claim with no children.
- `withheld`: The data exists and was deliberately not shared with the review, for example by a consent or confidentiality decision.
- `partial`: A supplied supporting package has a list with counted omissions. Count each applicable item left out and each candidate the tool could not check for relevance, once per affected field. Exclude items known to be irrelevant. Report the positive counts in omitted. This applies with or without max_items and takes precedence over available and empty, even when all supplied lists are empty.


When a package is not available: Assess every guideline of the profile against the data that was supplied. The tool records each package state once in package_availability. A package that is empty tells the review that the case has nothing there, and the review may rely on that, for example to report that a claim has no path to evidence. In EVIDENCE_PATH, citation_unavailable marks a path the tool could not follow. Never infer missing evidence from that marker. Assess the visible support and retain findings it establishes. If a judgment depends on the unseen target, report cannot_judge with EVIDENCE_PATH and explain why. A package that is not implemented or withheld tells the review nothing about the case. It never silences a guideline and is never by itself a finding against the argument, and the review does not infer what it would have contained. A profile's when_absent entry, where one is published, is the only exception. The rule is for the packages around the reviewed element; if the profile's selected-element package itself is not available, there is nothing to review, and the tool reports that no review was performed rather than an empty result.

### Size limits

What a tool sends for one element would otherwise grow with the case: a claim many levels deep inherits every ancestor's context, a strategy over a long enumeration has every item as a child, and the top claim's evidence path is most of the case. These limits bound it. A tool that holds more items than a field's limit sends the first items in the field's published order, which puts the nearest or first-listed items first, reports the package as `partial`, and says how many items it left out.

| Package | Field | Most items sent |
| --- | --- | --- |
| `SIBLING_CLAIMS` | `siblings` | 6 |
| `PARENT` | `parent_elements` | 20 |
| `CHALLENGES` | `challenges` | 20 |
| `CHILDREN` | `child_elements` | 100 |
| `CHILDREN` | `relationship_types` | 100 |
| `DIRECT_CONTEXT` | `context_elements` | 25 |
| `DIRECT_CONTEXT` | `assumptions` | 25 |
| `DIRECT_CONTEXT` | `justifications` | 25 |
| `INHERITED_CONTEXT` | `ancestor_context` | 50 |
| `INHERITED_CONTEXT` | `ancestor_assumptions` | 50 |
| `CONFIDENCE_OF` | `assurance_claim_points` | 20 |
| `STRATEGY` | `strategy_elements` | 10 |
| `SUPPORTED_CLAIMS` | `supported_claims` | 100 |
| `SUPPORTED_CLAIMS` | `intermediates` | 200 |
| `SUPPORTED_CLAIMS` | `unresolved_references` | 1 |
| `EVIDENCE_PATH` | `path_elements` | 200 |
| `EVIDENCE_PATH` | `evidence_items` | 100 |
| `EVIDENCE_PATH` | `undeveloped_elements` | 50 |


When a package is partial: Assess each guideline using the supplied items. The tool records omitted counts in package_availability. They may include unchecked candidates that do not apply. Never infer absence from an incomplete list or assume an omitted item is relevant. For example, an incomplete glossary cannot establish that a term is undefined. If a judgment depends on the missing information, report cannot_judge with the supporting package and the reason. Keep findings established by the supplied data. Pre-checks still run on the whole case.

### Review results

SCCG publishes what a review returns as well as what goes into it, so that coverage means the same in every tool: an element whose review says nothing about a guideline is not the same as one whose review found nothing. [dist/review_result.schema.json](dist/review_result.schema.json) is the result as JSON Schema, generated from the codes and states below and from the review profiles.

The tool assembles the result from the actual packets and the reviewer's assessments. Record each package once in `package_availability`. For complete and incomplete reviews include every required and optional package of the profile. The selected element must be available. If it is unavailable, report `not_performed` with its state, a reason and no passes. Only the selected package is required then.

For a partial package copy the packet's `omitted` counts under its entry. For each affected supporting list, count omitted items and unchecked candidates once, even without a published limit. Keep required list fields in the payload, using an empty array when nothing was sent. Omit `omitted` for all other states. This excerpt shows one entry for G0 in `scale-wide-300`.

```json
{
  "package_availability": {
    "EVIDENCE_PATH": {"state": "partial", "omitted": {"path_elements": 101, "evidence_items": 200}}
  }
}
```

A completed review can include blocked judgments. A `cannot_judge` assessment references a supporting package of this profile and explains why it was insufficient. Read its state from the root. Validate stored results against the schema for their own `sccg_version`. See [Start here](docs/start-here.md) and the [upgrade guide](docs/upgrade-guide.md#examples) for complete examples.

With every review request, split into passes or not, send this instruction verbatim, followed by the assessment codes below with their meanings: "Return one assessment per requested guideline using the supplied codes. Assess only those guidelines. For one defect that fits several guidelines, follow distinguish_from and cite it once. Give separate findings for distinct defects. Cite the guideline ID without repeating its text. Explain the problem and its impact on this element and suggest a repair where applicable, using the guideline's repair when supplied. Treat one ID in DIRECT_CONTEXT and INHERITED_CONTEXT as one item with both attachments. Repetition alone provides no corroboration and establishes no defect. Write no prose for no_finding or not_applicable."

Each guideline of a pass gets one assessment, with one of these codes:

- `finding`: The guideline was assessed against the element and is not met. The assessment carries at least one finding.
- `no_finding`: The guideline was assessed against the element and no defect was found. It is not a statement that the element conforms; it says that this review, on the data it was given, found nothing under this guideline.
- `not_applicable`: The guideline does not apply to this element as written, for example a guideline about decomposition on a claim that has no sub-claims. It is a judgment of the review, not of the profile, which already applies the guideline to this kind of element.
- `cannot_judge`: The guideline could not be assessed on the data supplied. Return the supporting package ID (package) and explain why the data was insufficient (reason). Even an available package can leave a question open. The tool records the state once in package_availability.

A pass is:

- `completed`: The pass returned an assessment for every guideline it carries, and nothing for any other guideline.
- `failed`: The pass did not return an assessment for every guideline it carries, for example because the request failed or the answer was cut off. Keep at most one assessment per assigned guideline, with multiple findings together in that assessment. A failed pass contributes no reviewed guidelines.

A review is:

- `complete`: Every pass of the review completed, so every guideline of the profile has an assessment. A profile without passes is one pass.
- `incomplete`: At least one pass failed. The review is not one that found nothing in the failed passes, and its result says which passes failed.
- `not_performed`: No review was performed, because the selected-element package was not available. The result says why and carries no passes.
<!-- END GENERATED: tool-overview -->

## Integrating with AI assistants, agents, and MCP servers

The review workflow above assumes a tool asking for a judgment about an element that already exists. A tool with an AI assistant, an agent integration, or an MCP server also has a second moment to serve: the one where an author or a model is writing. SCCG applies at both, and a tool that carries it only into review will correct at review time what it could have prevented at writing time.

Nothing in this section is a separate standard. It is guidance on which published asset serves which channel, and on what a tool may claim once it has used them.

### Which asset serves which channel

Every asset is a section of `dist/sccg.full.json`.

| Channel | Section | Notes |
| --- | --- | --- |
| Session or system instructions, including an MCP server's `initialize` instructions | `authoring_guidance.core_rules` | One line for each selected guideline, already condensed. Short enough to carry unprompted, and every guideline family is represented. |
| A resource the client reads on demand, such as an MCP resource | `guidelines`, one entry per guideline | The full catalog. Address a single guideline by its id so a client can re-read one rule cheaply. |
| Guidance for a specific authoring job | `authoring_guidance.element_rules` | Names the review profile the written element will be judged under, and its guideline ids. Deriving the guidance from the profile is what stops writing criteria and review criteria drifting apart. |
| The result of a write, staging, or save call | `tool.markers`, `tool.thresholds`, `tool.suggested_checks`, `tool.repair` | Mechanical signals a tool can decide, and the repair SCCG prescribes for each. |
| A review | `review_profiles`, `data_packages`, `prechecks` and `retired_guidelines` | The review workflow model above. One loader serves review, authoring, and retirement. |

### What an AI or agent integration should do

1. **Quote rather than paraphrase.** Use `short_rule` or `statement` verbatim and cite the guideline id. A paraphrase becomes the tool's rule, and drifts from SCCG at the next revision.
2. **Carry the version.** Every tool-facing JSON file carries a `document` block alongside top-level `schema_version` and `sccg_version`. A finding that cites a guideline id without a version cannot be reproduced later.
3. **Say what was checked.** An empty finding list means the checks that ran found nothing, not that the argument conforms. Report which check ids ran and which guidelines were not examined. The review result format, under Review results above, gives every guideline of a pass an assessment code, so a guideline not looked at, or one that could not be judged on the data supplied, is never read as clean.
4. **Treat pre-checks and markers as candidate signals.** Carry each pre-check's `interpretation` text through to whoever reads the result. A marker hit is a prompt to look, not a finding.
5. **Never present mechanical results as SCCG conformance.** Most of SCCG can only be judged by a reader. A green result from the decidable subset says nothing about the rest.
6. **Offer the repair; do not apply it silently.** `tool.repair` states the shape of the repair SCCG prescribes, in the notation-neutral element roles. Which repair is right, and whether it is right at all, is the author's decision.
7. **Report data availability honestly.** Build every package under its published field names, judge its state by the `available` rule, which is the same for every package, and carry the registry's `when_unavailable` rule into the review verbatim. An empty package is a fact about the case that a review may rely on; a package that is not implemented or withheld is never a finding. A review told nothing will assume the data does not exist and may report a finding that is an artifact of what it was not shown.
8. **Do not invent word lists or thresholds.** Where a guideline publishes `markers` or `thresholds`, use them; where it does not, the guideline is judgment-level for now. Propose an addition here rather than inventing a private list, so that two tools do not enforce two different rules under the same guideline id.
9. **Record who performed a review.** An agent that reviews argument it wrote itself has not produced an independent review, and a clean result from such a review should be marked as such wherever a person decides on it.
10. **Deliver the neighbour notes with the guidelines.** Where a guideline carries `distinguish_from`, send the notes with it. They say which of two confusable guidelines to cite for a defect, so that two tools, or two runs of one tool, cite the same id for the same finding. Send them in a pass request too, including notes that name a guideline of another pass: `review_pass_instruction` relies on them to leave that defect to the other pass.
11. **Consider fanning out over review passes.** Where a profile publishes `review_passes`, a tool can send one request per pass and merge the findings under the one profile. Guidelines that answer the same kind of question are cited in each other's place more often when many arrive in one request; the passes keep such guidelines together and separate the rest. Send `review_pass_instruction` with each pass request, and merge by `review_pass_merge`, both in the catalogue, so that two tools given the same model responses report the same result. Passes cost input: the data packages and the tool's own instructions are repeated in every request, and one vendor measured four `claim_review` passes at about 47% more prompt than one request (issue #17). Choose knowingly.
12. **Rank findings yourself, and say how.** SCCG publishes no severity, priority, or weight for its guidelines, and does not intend to: how much a finding matters depends on where it sits in the argument and what the claim carries, not on which guideline it cites. A tool that ranks findings should state its own basis, and must not present that ranking as SCCG's.

### Mapping SCCG element names onto a tool's own model

SCCG names elements in GSN and CAE, because those are the notations reviewers and authors read. `element_role` is the notation-neutral role behind each name, and it is the intended mapping point for a tool whose internal model is neither: map the tool's own element types onto the role, keep presenting element names in the notation the user sees, and match review profiles by the elements of that notation.

The same roles are used by `tool.repair` and by the selected-element data packages, so one mapping serves element selection, profile selection, and repair rendering.

### The examples are a test corpus

Every guideline carries an `examples.bad` and an `examples.good`, and a tool implementing a mechanical check can hold the check against them: it should fire on the bad example and stay silent on the good one. That makes the examples part of the published contract, not illustration. They are treated as stable and are not reworded without a version change.

<!-- BEGIN GENERATED: authoring-guidance -->
## Authoring-time guidance

The SCCG subset a tool should deliver while an author or an AI agent is writing, rather than when a review is run. Every guideline still applies; this set names the rules that are most often broken at the moment of writing and short enough to carry in a system prompt, an editor hint, or an agent's session instructions.

Render each rule from the guideline's short_rule field and cite its id. Do not paraphrase, and do not present this set as SCCG conformance; it is a delivery subset, not a reduced standard.

### Core rules

| Guideline | Rule |
| --- | --- |
| [CL.1](index.md#cl1) | State each claim as a short proposition a reviewer could judge true or false. |
| [CL.2](index.md#cl2) | Put one claim in one goal; separate properties that need different evidence. |
| [CL.3](index.md#cl3) | Keep claim text short: scope belongs in context, reasoning in a strategy, topics in sub-claims. |
| [CL.5](index.md#cl5) | Bound every evaluative or universal qualifier in the claim, its context, or a defined term. |
| [CL.6](index.md#cl6) | Do not chain identification, implementation, and validation in one claim; decompose them. |
| [AR.1](index.md#ar1) | Let each element do its own job: claims assert, reasoning elements explain, evidence elements cite. |
| [AR.2](index.md#ar2) | State the decomposition or inference rule explicitly instead of leaving it to be inferred. |
| [AR.7](index.md#ar7) | Move scope, qualifiers, and dependency clauses out of claim text into context or assumptions. |
| [EV.1](index.md#ev1) | Give every claim a path to evidence, or mark it undeveloped deliberately. |
| [EV.3](index.md#ev3) | Claim the fact the evidence establishes, not the document that holds it. |
| [EV.4](index.md#ev4) | Cite the exact section, table, figure, or test identifier, not a whole report. |
| [EV.8](index.md#ev8) | Cite a fixed, versioned, or archived state, never live mutable content. |
| [SU.2](index.md#su2) | State each assumption where it constrains the argument, justify it, and monitor it where needed. |
| [LF.1](index.md#lf1) | Support a claim with independent grounds, never by restating or renaming it. |
| [LF.3](index.md#lf3) | Do not argue from absence: nothing found is not evidence that nothing exists. |
| [RD.1](index.md#rd1) | Signpost each element's role in its wording so no reader has to guess what it does. |
| [RD.4](index.md#rd4) | Use no promotional language; persuade through structure and evidence. |


### Review criteria by element role

Each selectable type has one review profile. A tool delivering authoring guidance for an element should draw it from that profile, so that writing guidance and review criteria cannot drift apart.

| Element role | Elements | Review profile | Guidelines |
| --- | --- | --- | --- |
| `claim` | GSN Goal, CAE Claim | `claim_review` | CL.1, CL.2, CL.3, CL.4, CL.5, CL.6, AR.1, AR.2, AR.4, AR.5, AR.6, AR.7, EV.1, EV.3, EV.9, EV.10, SU.1, SU.2, SU.4, SU.5, SU.6, SU.7, SU.8, SU.11, LF.1, LF.2, LF.3, LF.4, LF.5, LF.6, LF.7, RD.1, RD.2, RD.3, RD.4, RD.5 |
| `strategy` | GSN Strategy, CAE Argument | `strategy_review` | AR.1, AR.2, EV.9, EV.10, SU.1, SU.2, LF.1 |
| `evidence` | GSN Solution, CAE Evidence | `evidence_review` | AR.1, EV.1, EV.2, EV.4, EV.5, EV.6, EV.7, EV.8, EV.10, SU.1, SU.3, SU.6, SU.7, SU.8, SU.11, LF.2, LF.5, LF.7, RD.1 |
| `assumption` | GSN Assumption, CAE Assumption | `assumption_review` | AR.1, AR.7, SU.1, SU.2, SU.4, SU.10, RD.1 |
| `justification` | GSN Justification, GSN Confidence Argument, CAE Warrant, CAE Side-warrant, CAE Side-claim | `justification_review` | AR.1, AR.8, AR.9, EV.5, SU.1, SU.3, SU.5, SU.7, LF.3, LF.4, RD.1, RD.5 |
| `context` | GSN Context, CAE Context | `context_review` | CL.5, AR.1, AR.5, AR.6, AR.7, SU.1, RD.1, RD.3 |
| `challenge` | GSN Counter Claim, CAE Defeater | `challenge_review` | CL.1, CL.4, AR.1, SU.11 |
<!-- END GENERATED: authoring-guidance -->

## Versioning and compatibility

Two version numbers are published, and they answer different questions.

- `schema_version` is the version of the published contract: the files in `dist/`, the top-level keys of the catalogue, and the field names within them. A major change means a consumer may need to change code. It appears at the root of all three files in `dist/`.
- `sccg_version` is the version of the guideline content: the guidelines, their wording, examples, profiles, and checks. It moves whenever the content changes, including when the contract does not. The text SCCG publishes for a tool to use as given, such as the availability state meanings, `when_unavailable`, `review_pass_instruction`, and `review_pass_merge`, is content: its meaning can change in a minor content version. A tool that sends it verbatim picks the change up without code changes, and a tool that has re-implemented it in code should check the content changelog.

What a tool may rely on being stable within a `schema_version` major:

- The file names under `dist/` and the top-level keys of `dist/sccg.full.json`.
- Guideline ids, review profile ids, data package ids, pre-check ids, and check ids.
- The meaning of a published pre-check, as stated by its `fires_when` sentence. A tool that answers a different question must not report that pre-check's id.
- The `examples.bad` and `examples.good` of each guideline, as described above.

A tool should check the major of `schema_version` only. A minor version adds to the contract without changing what a tool already reads.

Releases from `0.12.0` on are made by the [Release workflow](https://github.com/lasrod/safety-case-core-guidelines/blob/main/.github/workflows/release.yml) from a version tag on `main`. Each GitHub release carries `sccg.full.json`, `data_package_payloads.schema.json`, `review_result.schema.json`, the schemas that validate the catalogue, `manifest.json` (the versions, the commit and each file's SHA-256) and `SHA256SUMS`, and each file has a build provenance attestation. A tool that vendors the catalogue can check where a file came from before loading it:

```
gh attestation verify sccg.full.json --repo lasrod/safety-case-core-guidelines \
  --signer-workflow lasrod/safety-case-core-guidelines/.github/workflows/release.yml \
  --source-ref refs/tags/<version>
```

A tool that pins the repository at a tag instead, as a submodule does, gets the same bytes: the workflow refuses to release a tag whose committed outputs differ from a rebuild.

What changed in each version, and what a tool has to do about it, is in the [changelog](CHANGELOG.md). The [upgrade guide](docs/upgrade-guide.md) gives the steps for recent versions.

<!-- BEGIN GENERATED: review-profiles -->
## Review profiles

For `justification_review`, include the profile’s `EVIDENCE_PATH` rationale so the reviewer can distinguish evidence for the rationale from evidence for the underlying argument.

For `challenge_review`, include the profile's `INHERITED_CONTEXT` rationale in the reviewer request so the reviewer considers challenges to the target's own assumptions.


### Claim review

Complete review of a selected claim (goal), covering wording, context, decomposition, evidence support, reasoning soundness, and sufficiency, in four passes.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/claim_review.svg)](assets/profiles/claim_review.svg)

- Profile ID: `claim_review`
- Applies to: GSN Goal, CAE Claim
- Selected element package: `SELECTED_CLAIM`
- Required data: SELECTED_CLAIM, PARENT, CHILDREN, STRATEGY, DIRECT_CONTEXT, INHERITED_CONTEXT, EVIDENCE_PATH, CONFIDENCE_OF
- Optional data: CHALLENGES, SIBLING_CLAIMS, EVIDENCE_ITEM, EVIDENCE_BASIS, PROJECT_GLOSSARY, STANDARD_LINKS, CHANGE_HISTORY
- Guidelines: CL.1, CL.2, CL.3, CL.4, CL.5, CL.6, AR.1, AR.2, AR.4, AR.5, AR.6, AR.7, EV.1, EV.3, EV.9, EV.10, SU.1, SU.2, SU.4, SU.5, SU.6, SU.7, SU.8, SU.11, LF.1, LF.2, LF.3, LF.4, LF.5, LF.6, LF.7, RD.1, RD.2, RD.3, RD.4, RD.5

#### Review passes

The guidelines of this profile, split by review question. Each guideline is in exactly one pass. A reviewer can work through the passes in turn; a tool can send one request per pass and merge the findings, still under this one profile.

With each pass request, send this instruction verbatim, with `{question}` replaced by the pass's question: "This request is one pass of a review that is split into several passes. The question for this pass is: {question} Review the selected element only against the guidelines in this request, and do not report a finding under any other guideline; the other passes cover them. Where a note in this request says to cite a guideline that is not in this request for some defect, that defect is not a finding in this pass: another pass reports it if this review applies that guideline, and otherwise it is outside this review."

Merging the passes: A finding counts only for the pass that carries its guideline. A finding that a pass cites under a guideline outside that pass is discarded, and a tool may record that it discarded it but does not report it as a finding. A review in which any pass did not complete is incomplete, not a review that found nothing in that pass.

| Pass | Question | Guidelines |
| --- | --- | --- |
| Wording (`wording`) | Is the claim stated well, as one falsifiable and unambiguous proposition, bounded, plainly worded, and no more confident than its support? | CL.1, CL.2, CL.3, CL.4, CL.5, CL.6, RD.2, RD.4, RD.5 |
| Structure (`structure`) | Do the claim’s role, context and level of detail fit the argument? Check the inference from direct sub-claims, scope across decomposition and the path to evidence. | AR.1, AR.2, AR.4, AR.5, AR.6, AR.7, EV.1, EV.3, EV.9, EV.10 |
| Sufficiency and coverage (`sufficiency`) | Is the claim's support sufficient for its scope? Examine assumptions, limitations, remaining uncertainty, challenges and adverse evidence. Assess each guideline independently before assigning each distinct defect to one guideline. | SU.1, SU.2, SU.4, SU.5, SU.6, SU.7, SU.8, SU.11, RD.3, LF.5, LF.7 |
| Reasoning (`reasoning`) | Is the inference clear and sound, with relevant premises, justified comparisons and warranted precision? | LF.1, LF.2, LF.3, LF.4, LF.6, RD.1 |


#### Data package rationale

Required data:
- `SELECTED_CLAIM`: The selected claim is the subject of the whole review. Its wording drives CL.1, CL.2, CL.3, CL.4, CL.5, CL.6, RD.2, RD.4, and LF.6, and its scope drives every structural, evidential, and sufficiency check applied to the claim.

- `PARENT`: The parent claims or reasoning steps are needed to check that the claim preserves inherited scope and terminology (AR.5), still supports the branch above it, and does not merely restate it (LF.1). A claim shared by several branches has to do so for each of them. Judge this claim against its own assignment. A parent it only challenges, listed with the relationship challenges or end of challenged relationship, is disputed, so do not apply these checks to it.

- `CHILDREN`: Child elements are the decomposition and first support step below the claim. They are required for CL.2, CL.6, AR.2, AR.4, LF.1, and LF.2, and to check whether evidence is attached at the correct level.

- `STRATEGY`: Assess AR.2 here only for direct sub-claims in CHILDREN, even if another branch has a strategy. If you can establish there are none, return not_applicable for AR.2. Assess each strategy’s inference in its own review. Check for restatement under LF.1.

- `DIRECT_CONTEXT`: Context, assumptions, and justifications attached to the claim determine whether scope, definitions, and dependencies are externalized rather than hidden in the claim text (CL.3, AR.6, AR.7, RD.1), whether the conditions the claim depends on are stated where they constrain it (SU.2), and whether known limitations are visible where the claim is read (RD.3).

- `INHERITED_CONTEXT`: Scope and assumptions carried down from ancestors bound how broad or absolute the claim may be (CL.5, AR.5, RD.3) and show whether a dependency is stated where it constrains this claim or only higher up (SU.2). Where the claim sits in several branches, each inherited element says which branch it comes through.

- `EVIDENCE_PATH`: The path from the claim to its evidence is required to judge traceable support (EV.1), correct claim subject (EV.3), premise relevance (LF.2), representativeness and coverage of the claimed conditions (LF.5), unanswered unfavourable results (LF.7), and dismissed or human-derived support (SU.6, SU.8). Where undeveloped_elements is supplied, support below the claim is unfinished at each element listed. Do not judge the support complete, and do not report a deliberate mark itself as missing evidence under EV.1.

- `CONFIDENCE_OF`: A claim at the top of a confidence argument has no parent, and is about the relationship or artefact its assurance claim point marks. Without it, a review takes the claim for one left unattached and without scope (AR.5, AR.6); with it, the claim is judged as a reason for confidence in what the point marks, and its inherited context comes from there.


Optional data:
- `CHALLENGES`: A challenge listed here has been raised, so do not report the same doubt again under SU.1. Assess under SU.11 whether its resolution, or its state as an open issue, is visible in the case. An open challenge that the case shows as open is not a defect by itself. Judge the claim's wording separately: a claim worded as settled while a challenge to it is open or sustained can still be a defect under CL.5 or RD.2. An empty list shows only that no challenge is recorded, not that there is no doubt to raise.

- `SIBLING_CLAIMS`: Review only the selected claim. A case covered by a sibling under the same strategy, even in other words, is not a gap in this claim. If coverage is uncertain, including when the list is incomplete, do not report the gap here. The strategy review checks the full division of cases.

- `EVIDENCE_ITEM`: Metadata for terminal evidence helps confirm that the traced support is precise and controlled where the claim's credibility depends on the cited artifact (EV.1, EV.3).

- `EVIDENCE_BASIS`: Coverage, thresholds, scenarios, and limitations help judge whether the evidence is sufficient for the claim's scope, not merely relevant (LF.5, SU.8), and expose unfavourable results the argument must answer (LF.7).

- `PROJECT_GLOSSARY`: Controlled definitions of terms such as safe, acceptable, nominal, or ODD resolve apparent ambiguity or overloaded wording (CL.4, AR.6).

- `STANDARD_LINKS`: Linked standard requirements help confirm that decomposition or scope claims that appeal to a standard are grounded rather than vague (AR.6), and that reused safety credit is tied to a real conformance basis (SU.5).

- `CHANGE_HISTORY`: Prior findings, review comments, and baseline state show whether the claim has been challenged, whether reused credit still applies (SU.5), and whether monitoring or open-issue commitments exist (SU.4, SU.11).



### Strategy review

Complete review of a selected strategy or reasoning step, covering whether the inference between the parent claim and its supporting claims is explicit and sound.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/strategy_review.svg)](assets/profiles/strategy_review.svg)

- Profile ID: `strategy_review`
- Applies to: GSN Strategy, CAE Argument
- Selected element package: `SELECTED_STRATEGY`
- Required data: SELECTED_STRATEGY, PARENT, CHILDREN, DIRECT_CONTEXT
- Optional data: CHALLENGES, INHERITED_CONTEXT, EVIDENCE_PATH, PROJECT_GLOSSARY, STANDARD_LINKS, CHANGE_HISTORY
- Guidelines: AR.1, AR.2, EV.9, EV.10, SU.1, SU.2, LF.1

#### Data package rationale

Required data:
- `SELECTED_STRATEGY`: Judge the role of this reasoning step (AR.1), whether it explains how its children support the parent (AR.2) and whether it adds independent support rather than restating the parent (LF.1).

- `PARENT`: A strategy can only be judged against the claim it supports. AR.2 asks whether it explains how the parent is decomposed or argued, and LF.1 whether the reasoning merely restates the parent. A parent it only challenges, listed with the relationship challenges or end of challenged relationship, is disputed, so do not apply these checks to it.

- `CHILDREN`: The supporting elements are needed to judge whether the reasoning rule actually produces this child set and whether the decomposition is complete, relevant, and non-circular (AR.2, LF.1).

- `DIRECT_CONTEXT`: Strategies rely on local scope, decomposition criteria, and dependencies that must be visible to decide whether the reasoning is valid for the branch (AR.1, AR.2), and whether the conditions the reasoning step depends on are stated where it uses them (SU.2).


Optional data:
- `CHALLENGES`: A challenge listed here has been raised, so do not report the same doubt again under SU.1. It can be against the strategy or against a relationship it is an end of. Whether it is resolved is judged in its own review, which for counter-evidence is the evidence review. An empty list shows only that no challenge is recorded, not that there is no doubt to raise.

- `INHERITED_CONTEXT`: Inherited scope and assumptions help confirm that the strategy does not silently override ancestor terminology or boundaries (AR.2 consistency).

- `EVIDENCE_PATH`: The descendant evidence path is useful when the reasoning relies on undocumented system knowledge (EV.9) or leaves plausible challenges to the decomposition unaddressed (SU.1).

- `PROJECT_GLOSSARY`: The glossary resolves project-specific decomposition categories, functions, hazards, or ODD terms used in the reasoning rule.

- `STANDARD_LINKS`: Standard links help verify that a decomposition claiming to follow a standard or external structure is grounded rather than a vague appeal to authority (AR.2).

- `CHANGE_HISTORY`: Prior findings and review comments reveal whether plausible challenges to the reasoning step have already been raised and left unaddressed (SU.1).



### Evidence review

Complete review of a selected evidence item (solution), covering reviewability, control, citation precision, sufficiency, and inferential fit to the supported claim.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/evidence_review.svg)](assets/profiles/evidence_review.svg)

- Profile ID: `evidence_review`
- Applies to: GSN Solution, CAE Evidence
- Selected element package: `SELECTED_EVIDENCE`
- Required data: SELECTED_EVIDENCE, EVIDENCE_ITEM, PARENT, INHERITED_CONTEXT, SUPPORTED_CLAIMS
- Optional data: CHALLENGES, EVIDENCE_BASIS, DIRECT_CONTEXT, PROJECT_GLOSSARY, STANDARD_LINKS, CHANGE_HISTORY
- Guidelines: AR.1, EV.1, EV.2, EV.4, EV.5, EV.6, EV.7, EV.8, EV.10, SU.1, SU.3, SU.6, SU.7, SU.8, SU.11, LF.2, LF.5, LF.7, RD.1

#### Data package rationale

Required data:
- `SELECTED_EVIDENCE`: The selected solution or evidence reference is the element under review. It identifies which artifact is cited and what role it plays, which is the basis for AR.1, EV.1, and RD.1.

- `EVIDENCE_ITEM`: Artifact metadata such as type, owner, version, date, status, location, and cited section is required to judge whether the evidence type is reviewable and the citation precise, controlled, and stable (EV.2, EV.4, EV.7, EV.8). For EV.7, a clear control pre-check can reflect a single marker. Check owner, date, status, stable location and revision or live reassessment trigger individually, including linked controls.

- `PARENT`: Immediate attachments show how the evidence enters each reasoning step (EV.6). An immediate parent may be a strategy, and may be in another module, where an away element repeats this evidence. A parent with the relationship challenges, or with challenged_relationships, is what this evidence disputes: here it is counter-evidence. The challenge may be made through an away element that repeats this evidence. Judge EV.1 and LF.2 against that target. If SUPPORTED_CLAIMS also lists claims, even the same one, judge them against those claims too, each use on its own. Judge EV.6 by whether a reader can see what the evidence shows against it, and SU.11 by whether the challenge is visibly resolved or open. The resolution given with the target, or with each challenged relationship, says what the case records. Without one, the standing is unknown or differs between uses. Return not_applicable for SU.11 when the evidence challenges nothing.

- `INHERITED_CONTEXT`: The scope of each claim the evidence supports is usually set by context attached to that claim or above it, which reaches the evidence only as inherited context. Each item says which parent it comes through, so evidence shared by claims with different scopes is judged against each scope on its own (LF.2, EV.5, SU.8), for example a braking report that covers dry roads but is also cited for wet roads.

- `SUPPORTED_CLAIMS`: Judge the evidence against the first claim on each support path, or the counter claim, defeater, confidence argument, warrant or side-claim it supports instead (EV.1, LF.2, LF.5). A report may establish indoor performance but leave an outdoor claim unsupported. Identify the affected claim in concerns. State what this item supports and where it falls short. Use other_evidence_ids to identify additional direct support. IDs alone cannot establish what those items prove.


Optional data:
- `CHALLENGES`: A challenge listed here has been raised, so do not report the same doubt again under SU.1. A challenge to the relationship between a claim and this evidence disputes the use of the evidence, not the evidence itself. SU.11 in this review is about a challenge that this evidence makes. Whether a challenge listed here is resolved is judged in its own review. An empty list shows only that no challenge is recorded, not that there is no doubt to raise.

- `EVIDENCE_BASIS`: Scope, coverage, thresholds, scenarios, configurations, and limitations let the review judge whether the evidence is actually adequate for the claim, not only whether the argument states a basis (LF.5, SU.7, SU.8), and expose unfavourable results the argument must answer (LF.7). Many tools cannot build it, because the data lives in test reports and evidence registers rather than in the argument. Without it every guideline is still assessed from the argument: a missing sufficiency basis is reported under EV.5, and coverage or representativeness is judged only as far as the argument itself states it.

- `DIRECT_CONTEXT`: Context and assumptions attached to the evidence itself, such as the configuration it was produced on, define what the evidence covers and help detect evidence that is relevant to a neighboring or broader claim but not sufficient here (LF.2, EV.5).

- `PROJECT_GLOSSARY`: The glossary resolves controlled terms used in the artifact or its acceptance criteria so the evidence is interpreted consistently.

- `STANDARD_LINKS`: Standard links confirm that an evidence type or acceptance criterion that appeals to a standard is grounded rather than assumed (EV.2, EV.5).

- `CHANGE_HISTORY`: Prior findings, review comments, and baseline state identify unstable, challenged, stale, or dismissed evidence (EV.7, EV.8, SU.1, SU.6).



### Assumption review

Complete review of a selected assumption, covering whether it is explicit, bounded, correctly placed, monitorable, not hiding an unsupported claim, and whether a plausible doubt that it holds is raised and addressed.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/assumption_review.svg)](assets/profiles/assumption_review.svg)

- Profile ID: `assumption_review`
- Applies to: GSN Assumption, CAE Assumption
- Selected element package: `SELECTED_ASSUMPTION`
- Required data: SELECTED_ASSUMPTION, DIRECT_CONTEXT, INHERITED_CONTEXT
- Optional data: CHALLENGES, PARENT, CHANGE_HISTORY, PROJECT_GLOSSARY
- Guidelines: AR.1, AR.7, SU.1, SU.2, SU.4, SU.10, RD.1

#### Data package rationale

Required data:
- `SELECTED_ASSUMPTION`: The selected assumption is the dependency under review. SU.2, SU.10, and AR.7 require checking whether it is explicit, justified, bounded, monitorable, and correctly placed, and SU.4 whether it carries a re-assessment trigger where only operation can confirm it, while AR.1 and RD.1 check that it is used and signposted for its role.

- `DIRECT_CONTEXT`: Assumptions and justifications attached at the selected point expose the reasonableness basis, the monitoring expectation, and whether the condition should instead be context or a claim (SU.2).

- `INHERITED_CONTEXT`: Assumptions often propagate from ancestors, so inherited context is required to detect conflicting or over-broad inherited dependencies, and assumptions stated higher up that belong at this point (SU.2, SU.10).


Optional data:
- `CHALLENGES`: A challenge listed here has been raised, so do not report the same doubt again under SU.1. Whether it is resolved is judged in its own review, which for counter-evidence is the evidence review. An empty list shows only that no challenge is recorded, not that there is no doubt to raise.

- `PARENT`: The scope and argument location the assumption qualifies help decide whether it is local, should be inherited more broadly, or should be converted into a claim that requires support (SU.2), and whether it may fail to hold where each claim it qualifies relies on it (SU.1). A parent it only challenges, listed with the relationship challenges or end of challenged relationship, is disputed, so do not apply these checks to it.

- `CHANGE_HISTORY`: Prior findings and baseline state show whether the assumption is monitored, has been challenged, or needs a defined re-assessment trigger (SU.1, SU.2, SU.4).

- `PROJECT_GLOSSARY`: Controlled definitions help judge whether the assumption is specific enough to be checked, challenged, and monitored (SU.10).



### Justification review

Complete review of a selected justification or warrant, covering whether it explains local rationale without replacing needed argument or evidence, and whether a plausible doubt about that rationale is raised and addressed.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/justification_review.svg)](assets/profiles/justification_review.svg)

- Profile ID: `justification_review`
- Applies to: GSN Justification, GSN Confidence Argument, CAE Warrant, CAE Side-warrant, CAE Side-claim
- Selected element package: `SELECTED_JUSTIFICATION`
- Required data: SELECTED_JUSTIFICATION, PARENT, CONFIDENCE_OF
- Optional data: CHALLENGES, INHERITED_CONTEXT, STRATEGY, EVIDENCE_PATH, EVIDENCE_ITEM, EVIDENCE_BASIS, CHANGE_HISTORY
- Guidelines: AR.1, AR.8, AR.9, EV.5, SU.1, SU.3, SU.5, SU.7, LF.3, LF.4, RD.1, RD.5

#### Data package rationale

Required data:
- `SELECTED_JUSTIFICATION`: The selected justification or warrant is the object of review. AR.8, AR.9, EV.5, SU.3, SU.5, LF.3, LF.4, RD.1, and RD.5 all require inspecting what the rationale actually says and whether it names the responsible actor.

- `PARENT`: A justification can only be judged against the element or inference it is attached to. AR.8 asks whether it replaces evidence or argument, AR.9 whether it explains this exact parent rather than a different issue elsewhere in the branch, and SU.1 whether its rationale may be false or, though true, may not be a reason for what it justifies. A confidence argument written as text has no parent; CONFIDENCE_OF names what it justifies instead. A parent it only challenges, listed with the relationship challenges or end of challenged relationship, is disputed, so do not apply these checks to it.

- `CONFIDENCE_OF`: A confidence argument written as text gives the reasons for confidence in the relationship or artefact its assurance claim point marks. That is what it is judged against: whether its reasons replace evidence the argument needs (AR.8), are about that relationship or artefact and not another (AR.9), rest on opinion or prior use (SU.3, SU.5), and could be false or beside the point (SU.1). Empty for any other justification.


Optional data:
- `CHALLENGES`: A challenge listed here has been raised, so do not report the same doubt again under SU.1. Whether it is resolved is judged in its own review, which for counter-evidence is the evidence review. An empty list shows only that no challenge is recorded, not that there is no doubt to raise.

- `INHERITED_CONTEXT`: The scope and assumptions in force where the justification is attached show whether its rationale holds within them, or relies on conditions the argument above does not state or contradicts (SU.1, SU.3). For a confidence argument written as text, the context comes through its assurance claim point, so it is judged within the scope of what it is about.

- `STRATEGY`: When the justification explains a decomposition or inference choice, the strategy shows whether it is local rationale for that step or is trying to carry the argument itself (AR.8, AR.9).

- `EVIDENCE_PATH`: Use support_origins to distinguish support for the selected justification from support for what it qualifies. A rationale explaining an argument choice may need no independent evidence. For a factual assertion, judge whether it needs substantiation and whether the supplied evidence addresses it. Shared evidence alone does not establish circularity. The evidence path helps detect rationale used as hidden support, arguments from ignorance, and low-risk claims resting only on simulation or uneventful operation (AR.8, LF.3, SU.7).

- `EVIDENCE_ITEM`: When the justification cites expert review, prior practice, or proven-in-use evidence, artifact metadata shows whether the cited basis is controlled and reviewable rather than unsupported opinion (SU.3, SU.5).

- `EVIDENCE_BASIS`: Coverage, thresholds, and comparison basis help judge sufficiency appeals and unjustified comparisons or distinctions (EV.5, LF.4, SU.7).

- `CHANGE_HISTORY`: Prior review comments, unresolved findings, and baseline shifts show whether the justification has been challenged, whether agency is clear (RD.5), and whether reused safety credit still applies (SU.5).



### Context review

Complete review of a selected context element, covering whether it gives the claim it qualifies bounded, consistent scope and definitions, whether it carries the claim's known limitations, and whether a plausible doubt about what it states is raised and addressed.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/context_review.svg)](assets/profiles/context_review.svg)

- Profile ID: `context_review`
- Applies to: GSN Context, CAE Context
- Selected element package: `SELECTED_CONTEXT`
- Required data: SELECTED_CONTEXT, PARENT, INHERITED_CONTEXT
- Optional data: CHALLENGES, PROJECT_GLOSSARY, STANDARD_LINKS, CHANGE_HISTORY
- Guidelines: CL.5, AR.1, AR.5, AR.6, AR.7, SU.1, RD.1, RD.3

#### Data package rationale

Required data:
- `SELECTED_CONTEXT`: The selected context element is the object of review. AR.1 and RD.1 check that it is used and signposted as context, CL.5 that its evaluative terms are bounded, AR.6 that it supplies the scope and definitions the claim needs, and RD.3 that it carries the claim's known limitations. Read its name with its text: the name can state the term that the text defines.

- `PARENT`: The claim or element the context qualifies is required to judge whether the context is sufficient and relevant for interpreting that claim (AR.6), whether scope and qualifiers have been moved out of the claim text into it (AR.7), whether the claim's known limitations are visible where it is read (RD.3), and whether what the context states may be wrong or too narrow for each claim it scopes (SU.1). A parent it only challenges, listed with the relationship challenges or end of challenged relationship, is disputed, so do not apply these checks to it.

- `INHERITED_CONTEXT`: Ancestor context is required to check whether this context restates, silently narrows, redefines, or contradicts what the branch already inherits (AR.5).


Optional data:
- `CHALLENGES`: A challenge listed here has been raised, so do not report the same doubt again under SU.1. Whether it is resolved is judged in its own review, which for counter-evidence is the evidence review. An empty list shows only that no challenge is recorded, not that there is no doubt to raise.

- `PROJECT_GLOSSARY`: Controlled definitions confirm that terms introduced or relied on by the context are bounded and used consistently across the branch (CL.5, AR.5, AR.6).

- `STANDARD_LINKS`: When the context cites external standards or operating constraints, standard links help verify that the reference is relevant and defines what the context says it does (AR.6).

- `CHANGE_HISTORY`: Earlier findings on the context, and whether they were dealt with, let the review neither raise one again nor miss one that is still open. Scope and definitions are what a later revision of the case most often changes (AR.5, AR.6, AR.7, RD.3, SU.1).



### Challenge review

Complete review of a selected counter claim or defeater, covering whether the challenge is a clear, specific proposition used as a challenge, and whether it is carried to a visible resolution.

[![What to send: required packages around the selected element, and optional packages beside them](assets/profiles/challenge_review.svg)](assets/profiles/challenge_review.svg)

- Profile ID: `challenge_review`
- Applies to: GSN Counter Claim, CAE Defeater
- Selected element package: `SELECTED_CHALLENGE`
- Required data: SELECTED_CHALLENGE, PARENT, INHERITED_CONTEXT
- Optional data: CHALLENGES, CHILDREN, DIRECT_CONTEXT, CHANGE_HISTORY
- Guidelines: CL.1, CL.4, AR.1, SU.11

#### Data package rationale

Required data:
- `SELECTED_CHALLENGE`: The selected counter claim or defeater is the challenge under review. CL.1 and CL.4 require it to be a specific proposition that competent readers would take the same way, AR.1 that it states a challenge rather than a note, a claim, or its own resolution, and SU.11 that it is an explicit element rather than something left in review comments or reviewer intuition.

- `PARENT`: The claim, reasoning step, or evidence being challenged is required to judge whether the challenge is relevant to its target and whether the branch has been updated to resolve it (SU.11).

- `INHERITED_CONTEXT`: Assess each challenged target separately using through to identify its context and assumptions (SU.11). A challenge can dispute a restriction, its enforcement or an assumption itself. Check whether the premise is justified and the resolution visible. A conflict with that premise alone cannot justify dismissal.


Optional data:
- `CHALLENGES`: A challenge can itself be challenged. The challenges listed here are against the selected challenge, and help judge whether its rejection is visible in the case (SU.11).

- `CHILDREN`: Supporting elements added in response show whether the challenge was resolved by added evidence, a narrowed claim, or new assumptions and monitoring (SU.11).

- `DIRECT_CONTEXT`: Context and assumptions attached directly to the challenge clarify the conditions under which it is raised (SU.11).

- `CHANGE_HISTORY`: Review comments, prior findings, and proposal history show whether the challenge was rejected, sustained, or left as a visible and traceable open issue (SU.11).
<!-- END GENERATED: review-profiles -->

<!-- BEGIN GENERATED: prechecks -->
## Deterministic pre-checks

How to match markers (`marker_matching`): Run every term of a marker, in every language, on all text. Do not detect the language first, so mixed text needs no special case. A marker is present when any of its terms matches. Match each English term in terms without regard to case, as a whole word or phrase: the character on either side is not a letter, digit or underscore. Han characters and kana do not count as letters here, because Japanese is written without spaces, so wiki matches in 最新のwiki. Here a Han character is one in U+3005 to U+3007, U+3400 to U+4DBF, U+4E00 to U+9FFF, U+F900 to U+FAFF or U+20000 to U+3FFFF, and kana is one in U+3040 to U+30FF, U+31F0 to U+31FF, U+FF66 to U+FF9F or U+1AFF0 to U+1B16F. Before matching localized_terms, apply Unicode normalization form NFKC, so ４ is 4. Then follow match. substring: the term occurs anywhere. after_number: the term follows a digit 0 to 9, or 第 and one or more of 一二三四五六七八九十百, with optional spaces between, as in 第4節. before_number: a digit 0 to 9, or one letter A to Z that no other letter A to Z or a to z follows, comes after the term, with optional spaces between, and no Han character stands directly before the term. 表3 matches and 代表3名 does not. English terms are published for every marker, and Japanese terms only for the markers a pre-check uses. In any other language a check sees only the terms that happen to occur, so a clear result there says nothing, and a missing expected term is weak evidence of a gap.


### Claim has sub-claims but no explicit reasoning step

Detects candidate cases where a claim is decomposed without an explicit reasoning step.

- Pre-check ID: `check-explicit-strategy`
- Expected data: SELECTED_CLAIM, CHILDREN, STRATEGY
- Related guidelines: AR.2
- Result type: `boolean_candidate`
- Fires when: The selected claim has at least one supporting child claim (sub-claim) and no strategy or reasoning element between the claim and that child. A claim whose only supporting children are evidence elements does not fire; evidence children alongside a sub-claim do not change the result. A sub-claim is a child whose element role is claim; a challenge element, such as a counter claim, linked by supported-by is not one, and is left to the review. It does not fire on a strategy that has no children; that is a different defect and is not this pre-check.
- Interpretation: Review the parent claim under AR.2. Report a finding only if the case leaves the inference from direct sub-claims unexplained. A strategy on another branch does not resolve this candidate.


### Claim has no evidence path

Detects candidate cases where a claim has no path to evidence and is not intentionally undeveloped. The path is followed across modules.

- Pre-check ID: `check-evidence-trace`
- Expected data: SELECTED_CLAIM, EVIDENCE_PATH
- Related guidelines: EV.1
- Result type: `boolean_candidate`
- Fires when: No evidence element is reached from the selected claim by following supported-by links down, and the claim is not marked undeveloped. An evidence element attached by an in-context-of link is context, not support, and is not reached. Where support is developed in another module, the trace goes on there: from an away claim to the claim it repeats; from a reference to a module, or to a contract module, to the claims its interface publishes or, where it has no interface, to its top claims, those no element of that module supports. Away evidence repeats evidence of another module and counts as evidence reached. Each element is visited once, so a cycle ends. When the trace needs an element of a module the tool does not have, the trace cannot be completed and the claim is not a candidate.
- Interpretation: Candidate finding only; reviewer or AI judgment is still required.


### Evidence reference too broad

Detects candidate cases where an evidence element cites a broad artifact without a precise location.

- Pre-check ID: `check-evidence-citation-precision`
- Expected data: SELECTED_EVIDENCE, EVIDENCE_ITEM
- Related guidelines: EV.4
- Result type: `boolean_candidate`
- Fires when: Neither the selected evidence element's text nor the evidence item's cited_section identifies a section, clause, table, figure, dataset, or test identifier within the artifact it cites (see the EV.4 markers, matched as marker_matching says), and neither a file path in the text nor the evidence item's location names a file that is itself the supporting portion. A file that is not a document, such as a test, a source file, or a dataset, is that portion. A document is a file whose extension is one of pdf, doc, docx, odt, rtf, md, txt, html, htm, ppt, or pptx, and its path cites the whole document unless a fragment after a '#' identifies a part of it. A file path in the text is as check-evidence-restated defines it, so a URL's host is never the file. The location is read as a path whether or not it has a separator, except that a location with no slash or backslash whose first full-stop-separated part is www, or whose last is com, org, net, edu, gov, int, or mil, such as intranet.example.com, is a host name and names no file. Every evidence element is taken to name an artifact, in its text or in its evidence item, so an element that cites nothing more precise than "see the hazard analysis" is a candidate.
- Interpretation: Candidate finding only; reviewer or AI judgment is still required.


### Evidence missing control attributes

Detects evidence references without useful control attributes such as owner, version, status, date, or location.

- Pre-check ID: `check-evidence-control-attributes`
- Expected data: SELECTED_EVIDENCE, EVIDENCE_ITEM
- Related guidelines: EV.7
- Result type: `missing_fields`
- Fires when: The evidence item carries none of owner, version, status, date, or location, and no such attribute is stated in the selected evidence element's text (see EV.7's control_attribute_marker, matched as marker_matching says). An evidence element that cites nothing has an evidence item with none of them, so it is a candidate when its text states none. The result names which of those fields are missing. Only these attributes decide the pre-check. EV.7's uncontrolled-source markers, such as draft or wiki, are a signal for the review, so an item carrying a version is not a candidate even when its text says draft.
- Interpretation: A candidate means no control attributes were detected. A clear result means at least one attribute or control attribute marker was detected. An empty missing_fields list on clear gives no assurance of completeness. Check owner, date, status, stable location and revision or explicit reassessment trigger in the citation and linked controls.


### Live mutable evidence reference

Detects evidence references that appear to point to mutable live documents without a fixed version.

- Pre-check ID: `check-evidence-state-fixed`
- Expected data: SELECTED_EVIDENCE, EVIDENCE_ITEM
- Related guidelines: EV.8
- Result type: `boolean_candidate`
- Fires when: The evidence reference, which is the selected evidence element's text and the evidence item's location, carries a mutable-source marker (see the EV.8 markers, matched as marker_matching says), carries no fixing marker such as a revision, version, snapshot, or capture date, and the evidence item carries no version or date. A version or date in the evidence item fixes the reference as a fixing marker in its text does.
- Interpretation: Candidate finding only; reviewer or AI judgment is still required.


### Evidence element restates its work product

Detects candidate cases where an evidence element carries the content of its work product, such as identifiers, paths, and counts, instead of naming and locating it.

- Pre-check ID: `check-evidence-restated`
- Expected data: SELECTED_EVIDENCE
- Related guidelines: EV.10
- Result type: `boolean_candidate`
- Fires when: The selected evidence element's text holds at least signal_count of three signals (see the EV.10 thresholds). The signals are at least requirement_identifier_count distinct requirement-style identifiers; a file path; and at least number_count numbers. A token is a run of characters between spaces, with surrounding brackets, quotes, backticks, commas, semicolons, colons, and a final full stop removed. A file path is a token that contains a slash or a backslash and whose last part, after the last slash or backslash and before any fragment after a '#', ends in a full stop followed by a letter and up to four further letters or digits, such as tests/parser.rs or docs/HA-01.pdf. In a token holding '//', as a URL does, the host that follows the '//', up to the next slash or backslash, is not part of the path: https://www.iso.org is no file path, and https://example.com/docs/HA-01.pdf is one. A requirement-style identifier, outside a file path, is an upper-case letter followed by upper-case letters or digits, then one or more hyphen-joined parts of upper-case letters or digits of which the last is all digits, such as ABC-12 or LIB-SEC-006, not joined to a further letter, digit, or hyphen; each distinct identifier counts once. A number, outside a file path or an identifier, is a run of digits, with a comma or a full stop allowed between digits, that is not joined to a letter, digit, or hyphen before it or a letter, digit, or hyphen after it, so 1,017 and 1.0 are one number each and the digits of W3C or G6 are none. Throughout, a letter is one of A to Z or a to z and a digit one of 0 to 9, so in 120回 the 120 is a number.
- Interpretation: Candidate finding only; reviewer or AI judgment is still required. Restated detail is a matter of judgment; the signals only point at where to look.


### Claim contains requirement phrasing

Flags a possible obligation in a claim.

- Pre-check ID: `check-claim-requirement-phrasing`
- Expected data: SELECTED_CLAIM
- Related guidelines: CL.1
- Result type: `boolean_candidate`
- Fires when: The text of the selected element named by expected_data contains any CL.1 requirement_phrasing marker. Match its English and Japanese terms as marker_matching says, treating runs of whitespace as one space. Ignore text inside paired quotes (straight double quotes U+0022, “…”, or 「…」) only if a letter or number remains outside all pairs. Pair straight double quotes consecutively from left to right. Never join a phrase across a quotation. If recognised quotes are unmatched, mismatched or nested, check the full text. Apostrophes are ordinary punctuation. Report once per element.
- Interpretation: Candidate only. Check whether the author states an obligation in place of a proposition. A marker can also occur in a factual assertion. A clear check cannot establish CL.1, especially for topic labels or wording in languages other than English and Japanese.


### Challenge contains requirement phrasing

Flags a possible obligation in a counter claim or defeater.

- Pre-check ID: `check-challenge-requirement-phrasing`
- Expected data: SELECTED_CHALLENGE
- Related guidelines: CL.1
- Result type: `boolean_candidate`
- Fires when: The text of the selected element named by expected_data contains any CL.1 requirement_phrasing marker. Match its English and Japanese terms as marker_matching says, treating runs of whitespace as one space. Ignore text inside paired quotes (straight double quotes U+0022, “…”, or 「…」) only if a letter or number remains outside all pairs. Pair straight double quotes consecutively from left to right. Never join a phrase across a quotation. If recognised quotes are unmatched, mismatched or nested, check the full text. Apostrophes are ordinary punctuation. Report once per element.
- Interpretation: Candidate only. Check whether the author states an obligation in place of a proposition. A marker can also occur in a factual assertion. A clear check cannot establish CL.1, especially for topic labels or wording in languages other than English and Japanese.
<!-- END GENERATED: prechecks -->
