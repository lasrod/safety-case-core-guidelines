# Conformance fixtures

Small and large arguments, and what a tool that implements SCCG's pre-checks and structural data packages must find in them. A tool runs each fixture through its own implementation and compares the results. SCCG publishes no review engine; these files say what the catalogue's `fires_when` sentences and package descriptions mean on concrete cases.

| Folder | What |
| --- | --- |
| [cases/](cases/) | Hand-written fixtures: for each pre-check a positive, a negative and a boundary case; one argument with an element of every role, for the seven profiles' structural packages; and the shared-evidence case from issue #28. |
| [generated/](generated/) | Large arguments with defects planted at known nodes, written by [generate.py](generate.py): a deep chain, a wide decomposition, shared nodes, cycles and modules. |
| [fixture.schema.json](fixture.schema.json) | The format. |

The fixtures follow the catalogue in this repository at the same commit: they are checked against its marker lists and wording on every change, and a change to a pre-check's meaning changes its fixtures in the same pull request.

## Editor examples and structural tests

Start with an [editable example](../docs/examples/index.md) to check an import. Open its SACM XMI, select the element in the table and compare the resulting packages with the companion JSON. For adapter tests, supply the JSON graph directly. Both routes use the same SCCG package rules.

| GSN companion | Check in the editor | Related structural test |
| --- | --- | --- |
| [Shared report](cases/supported-claims-shared-report-gsn.json) | Select E. GI and GO use it directly. Only GO also cites E2. | [Intermediate routes](cases/supported-claims-shared-report.json) put SI and SO between the claims and E. |
| [Siblings](cases/siblings-by-strategy-gsn.json) | Select G2. Expect G3 then G4 under S1. | [Multiple parents](cases/siblings-by-strategy.json) also tests that a solution under S1 is excluded from sibling claims. |
| [Confidence](cases/supported-claims-confidence-gsn.json) | Select CA1. Sn2 supports confidence in the test. Sn3 supports G1. | [Other elements](cases/supported-claims-other-elements.json) adds a strategy between CA1 and Sn2 and tests several stopping roles. |

In GSN authoring, a strategy leads to goals. The three structural tests above deliberately put solutions under strategies. [Mixed citations](cases/ev1-mixed-citations.json) also puts a second strategy under S1 to test a shared path to inaccessible references. Preserve those inputs when testing traversal. The [brake drawing](../docs/examples/availability/availability.sacm.xmi) has a local log and cannot exercise that boundary.

A node type can have a review role or appear only in supporting data. It does not certify the graph against a notation. An editor can reject a relationship at authoring time while its adapter can still process the graph for review. For another notation, document the mapping to SCCG roles and links and check it against an example from that notation. The `structure` tag alone says nothing about editor support.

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

**What to compare.** Expectations are of four kinds:

- `prechecks`: for each check in `covers`, every candidate in the whole case. A tool must report exactly these for those checks: no fewer, and no other node. `missing` is the fields EV.7's result names. Checks not in `covers` are not stated.
- `ambiguous`: results the catalogue does not decide. Either outcome is accepted; `reason` says what is unclear. Each of these is a question for the guidance, not for the tool. None is open now.
- `packets`: a structural package as a tool sends it for one selected `element`, after its lists are cut at `max_items`. Its availability `state`, `omitted` (for a `partial` package, how many items each cut field left out), and for each field either the element `ids` it carries (in that order when `order` is `exact`, as a set otherwise) or their `count`. For `INHERITED_CONTEXT`, `details` gives an inherited element's `distance` and `through`. When `payload` is given, compare the complete standard fields, including text, order, nested IDs and per-target omission counts. Ignore tool-specific extensions. A node flagged `direct_evidence_unknown` has no enumerable direct evidence inventory, so the two inventory fields must be absent. Whatever a tool sends should also validate against [dist/data_package_payloads.schema.json](../dist/data_package_payloads.schema.json); the tests check that every package built for every node of every fixture does.
- `contract_gaps`: what the contract cannot express for this case. No fixture records one now: several parents (#28) and support across modules (#29) were the last, and 4.0.0 settles both. A tool may refuse the package or answer in its own way, but must not report its answer as SCCG's. A tool reporting a candidate for a gap's `check`, or building a gap's `package`, is outside these fixtures.

## Readings the fixtures rely on

Where the catalogue's words allow more than one reading, the fixtures take the one below. Each is a candidate for clearer wording in the catalogue.

- **Markers** match as `marker_matching` in the catalogue says. English terms are whole words in any case: `sections` is not `section`, and `currently` is not `current`. Japanese terms have their own rules.
- **Argument order** is the order in which the case lists its nodes. `CHILDREN`, `DIRECT_CONTEXT`, `PARENT` and `STRATEGY` are in argument order; `INHERITED_CONTEXT` and `EVIDENCE_PATH` nearest first, then in argument order. A cut keeps the first items in that order.
- **PARENT** of an element is every element it is attached to: those above it by `supported_by`, the one it is in the context of by `in_context_of`, and for a challenge the element it `challenges`, or both ends of a relationship it challenges, with `relationship_type` `challenged_relationship_end`. What an away element challenges is listed for the element it repeats too, and so is what away evidence supports. A parent attached in several ways is `challenges` first, then `supported_by`, `in_context_of` and `challenged_relationship_end`.
- **STRATEGY** for a selected claim is every strategy below it, between the claim and its sub-claims, which is what `check-explicit-strategy` needs. For any other element it is every strategy above it.
- **INHERITED_CONTEXT** is the context and assumptions of every ancestor along every upward path, each once, never the selected element itself; it stops at a cycle. An item's `distance` is the fewest links up to an ancestor it is attached to, and `through` includes every immediate parent reaching any ancestor carrying the item, once in parent order. In `challenge-target-scope`, G2 contributes a link at distance 1 and G3 a route at distance 2. Both appear in `through` for the shared context and assumption, each with `distance` 1. The challenge also carries C1 and A1 directly. Compare both packages independently. The report has no direct attachments and retains the same inherited origins. Exclude the selected element itself from the initial inheritance frontier even for a self-loop.
- **Modules**: an away element `cites` an element of another module; a module or contract reference has `cites_module`, and enters that module at the claims of its `interface`, listed under the case's `modules`, or else at its top claims. A `cites` naming an element the case does not hold is a module the tool does not have.
- **Assurance claim points**: a case's `acps` each name a confidence argument, `argument`, and mark a relationship, `from` its upper element `to` its lower one with its `relationship_type`, or, with no `from`, the element `to`. CONFIDENCE_OF lists the points naming the selected element; at the top of a confidence argument, which supports and qualifies nothing, the element each point marks (for a relationship, its `from`) stands in for a parent in INHERITED_CONTEXT, after any target it challenges.
- For `SUPPORTED_CLAIMS`, compare the fixture's `via` map with every sent claim and intermediate ID and its ordered links toward the solution. A direct step names the selected solution. Stop at the nearest claim, challenge or justification element on each branch; `supported-claims-other-elements` has one of each kind. The `supported-claims-shared-report` fixture shows why two uses of a report need separate judgments.
- In a justification's `EVIDENCE_PATH`, compare `support_origins` with the map from each sent path element and evidence item to all contributing starts in argument order. Include the selected justification for its own support. In `supported-claims-other-elements`, CA1 reaches S1 and Sn2, G1 reaches Sn3, and W1 reaches Ev1.
- In `EVIDENCE_PATH`, keep paths to unavailable citations too. Where a fixture states `unavailable_citations`, compare it with the complete map from each sent element marked `citation_unavailable: true` to its `cites` value. An empty map expects no markers.
- **EVIDENCE_PATH**'s `evidence_items` is every evidence element reached by `supported_by` links at any depth, each once, nearest first by the fewest links down.

- **CHALLENGES** lists each challenge once per target: the selected element, or a relationship it is an end of. A challenge to a challenge belongs to the challenge it targets. A challenge recorded on an away element is also listed for the element it repeats, with `recorded_on`. Relationships with the same kind and ends are one target.
- **Optional fields**: `name`, `resolution`, `recorded_on` and `undeveloped_elements` can be left out by a tool that does not hold them. Such a tool ignores them when it compares, and `EVIDENCE_PATH` is then `empty` where only `undeveloped_elements` is populated.

## Ambiguities settled

Six results were once marked `ambiguous`, because the wording did not decide them. Content 0.12.0 settled each in the pre-check's `fires_when`, and the fixtures now expect one answer:

| Fixture | Settled |
| --- | --- |
| `ar2-supported-by-a-counter-claim` | A challenge linked as support is not a sub-claim: no candidate. |
| `ev1-evidence-attached-as-context` | An in-context-of link is not support: the claim is a candidate. |
| `ev4-no-artifact-named` | Every evidence element names an artifact, and one citing nothing carries no control attribute: a candidate for both. |
| `ev7-draft-with-version` | Only control attributes decide EV.7's pre-check: no candidate. |
| `ev8-version-only-in-the-item` | A version or date in the evidence item fixes the reference: no candidate. |
| `ev8-page-of-a-report` | `page` is not a mutable-source marker: no candidate. |

A new ambiguity is recorded the same way: an `ambiguous` expectation, which accepts either outcome, with its reason.

## Large cases

[generate.py](generate.py) builds each shape at any size, with the same planted defects:

```bash
python conformance/generate.py                                   # rewrite generated/
python conformance/generate.py --shape deep_chain --size 10000 --out /tmp/cases
```

What the case holds for one node grows with it:

- a claim `n` levels deep inherits up to `n` contexts and assumptions;
- a strategy over `n` sub-claims has `n` children;
- the top claim's `EVIDENCE_PATH` reaches every evidence element below it, which in a large case is most of the case.

What a tool sends does not: each list field of those packages has a `max_items`, and a package cut at it is `partial`, with the number of items left out. The generated fixtures state the cut packages, read from the published limits, so a changed limit makes them out of date.

The tests build cases of 5,000 to 10,000 elements of each shape in memory, and check that every planted result is still found exactly where it was planted and nowhere else. For every node of every generated case, no structural package sends more than its limits.
