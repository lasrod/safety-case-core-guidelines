# Conformance fixtures

Use these to test that your tool runs the pre-checks and builds the packages as SCCG means them. Each fixture is an argument with the results a tool must get. Run it through your own code and compare.

| Folder | What |
| --- | --- |
| [cases/](https://github.com/lasrod/safety-case-core-guidelines/tree/main/conformance/cases) | Small, hand-written arguments: several for each pre-check, and the packages of all seven profiles. |
| [generated/](https://github.com/lasrod/safety-case-core-guidelines/tree/main/conformance/generated) | Large arguments with defects planted at known places. |
| [fixture.schema.json](fixture.schema.json) | The format. |

Use the fixtures and the catalogue from the same release. On GitHub, choose the release under Tags.

## Editor examples and structural tests

If your tool imports SACM, open an [editable example](../docs/examples/index.md), select the element below and compare the packages with the JSON. Otherwise, feed your code the JSON graph.

| Example | What to expect | Harder variant |
| --- | --- | --- |
| [Shared report](cases/supported-claims-shared-report-gsn.json) | Select E. GI and GO use it directly. Only GO also cites E2. | [Strategies between](cases/supported-claims-shared-report.json) the claims and E. |
| [Siblings](cases/siblings-by-strategy-gsn.json) | Select G2. Expect G3, then G4, under S1. | [Several parents](cases/siblings-by-strategy.json), and a solution under S1 that is not a sibling. |
| [Confidence](cases/supported-claims-confidence-gsn.json) | Select CA1. Sn2 supports confidence in the test. Sn3 supports G1. | [Other elements](cases/supported-claims-other-elements.json), with a strategy between CA1 and Sn2. |

Some variants break GSN authoring rules on purpose, for example with a solution under a strategy. Your packet builder must still handle them, even if your editor would not allow them.

If you use another notation, write down how it maps to the SCCG roles and links, and test the mapping on an example in that notation.

## Format

A fixture has a `case` and an `expect`.

**The case.** `nodes` each have an `id`, a `type` that is one of the catalogue's `element_types` (such as `GSN Goal` or `GSN Choice`), and a `text`. A node may have:

- `source_type` for `Other` only. Preserve the original name. If the source gives no type, use `Unknown` without `source_type`.
- `cites_module` for a module or contract reference. Compare the resulting `cites` in [packet-element-types](cases/packet-element-types.json).
- `module`: the module it is in. A node without one is in the case's only module.
- `undeveloped: true`: deliberately marked undeveloped.
- `name`: its name, apart from its text and its id.
- `cites`: it is an away element, standing for the named node in another module. An away element has no role of its own.
- `evidence_item`: what an evidence element cites, in `EVIDENCE_ITEM`'s optional fields. Its presence means the element names an artifact.

`links` go `from` an element `to` another, as `supported_by`, `in_context_of` (context, assumptions and justifications are attached this way), or `challenges`. A `challenges` link can have a `resolution`. A challenge to a relationship is listed under `relationship_challenges`, with the relationship's kind and its two ends. A step that joins several elements has one entry per link. An entry without `to_id` challenges the link that `from_id`, itself a challenge, makes to another relationship. `reads_defeat_marks: true` on the case means that the tool can read which elements are defeated, so a challenge with no `resolution` is open. Without it, such a challenge has an unknown standing, and the packet omits `resolution`.

**What to compare.**

- `prechecks`: every candidate in the case, for each check in `covers`. Report exactly these, and no others. `missing` is the fields that EV.7's result names. A check that is not in `covers` is not stated.
- `packets`: a package for one selected `element`, after its lists are cut at `max_items`.
  - `state`, and `omitted` for a `partial` package.
  - For each field, the `ids` it carries or their `count`. Compare the order when `order` is `exact`.
  - For `INHERITED_CONTEXT`, `details` gives `distance` and `through`.
  - When `payload` is given, compare all standard fields. Ignore your tool's own fields.
  - For a node with `direct_evidence_unknown`, leave out both fields about other evidence.
- `ambiguous`: results the catalogue does not decide. Both are accepted, and `reason` says why. There are none now.
- `contract_gaps`: what the contract cannot express. There are none now.

Also check what you send against [data_package_payloads.schema.json](../dist/data_package_payloads.schema.json).

## Readings the fixtures rely on

The `description` of each package in the [lookup](../docs/lookup.md#packages) is the rule. These notes say how the fixtures read it.

**Order.** Argument order is the order of the nodes in the case. `CHILDREN`, `DIRECT_CONTEXT`, `PARENT` and `STRATEGY` use it. `INHERITED_CONTEXT`, `EVIDENCE_PATH` and `SUPPORTED_CLAIMS` put the nearest first, then use argument order. A cut keeps the first items.

**Modules.** An away element `cites` an element in another module. A module or contract reference has `cites_module`, and leads to the claims in that module's `interface`, or else to its top claims. If `cites` names an element that the case does not hold, the tool does not have that module.

**Assurance claim points.** Each entry in `acps` names a confidence `argument` and what it marks: a relationship (`from`, `to` and `relationship_type`), or, without `from`, the element `to`.

| Package | Reading |
| --- | --- |
| `PARENT` | Everything the element is attached to: what it supports, is context for or challenges. For a challenged relationship, both ends. What an away copy challenges, or away evidence supports, is listed for the original too. If attached in several ways, the first of `challenges`, `supported_by`, `in_context_of`, `challenged_relationship_end`. |
| `STRATEGY` | For a claim or a challenge, the strategies directly below it. For any other element, the strategies directly above that it supports or qualifies. |
| `INHERITED_CONTEXT` | `distance` is the fewest links up to an ancestor that carries the item. `through` lists every parent that leads to one, in parent order. Never start from the selected element itself, even in a loop. At the top of a confidence argument, start from the marked element, or from the `from` end of a marked relationship, after any target it challenges. See `challenge-target-scope`. |
| `SUPPORTED_CLAIMS` | `via` gives each item's links toward the evidence, in order. A direct step names the evidence itself. See `supported-claims-other-elements`. |
| `EVIDENCE_PATH` | Each evidence element once, nearest first. `unavailable_citations` lists every element that must have `citation_unavailable`, and an empty map means none. In a justification review, `support_origins` lists every start that leads to the item, in argument order. The justification itself is one of the starts. |
| `CHALLENGES` | One row per challenge and target. A challenge to a challenge belongs to the one it targets. One recorded on an away copy is listed for the original too, with `recorded_on`. Relationships with the same kind and ends are one target. |

**Optional fields.** Ignore `name`, `resolution`, `recorded_on` and `undeveloped_elements` if your tool does not have them. `EVIDENCE_PATH` is then `empty` where only `undeveloped_elements` has content.

## Large cases

[generate.py](generate.py) builds large cases of any size: a deep chain, a wide division, shared nodes, loops and modules.

```bash
python conformance/generate.py                                   # rewrite generated/
python conformance/generate.py --shape deep_chain --size 10000 --out /tmp/cases
```

They test two things: that every planted defect is found and nothing else is, and that no package is longer than its limits. In a large case, a claim can inherit hundreds of contexts and reach most of the evidence. What you send is cut at `max_items`, and the package is then `partial`.
