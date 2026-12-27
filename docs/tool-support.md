# Tool Support

SCCG tool support is authored under [content/tool_support/](../content/tool_support/) and generated into [dist/](../dist/).

The source files are:

- [content/tool_support/review_profiles.yaml](../content/tool_support/review_profiles.yaml) declares the selectable element vocabulary and maps review intents to guideline IDs and data package IDs.
- [content/tool_support/data_packages.yaml](../content/tool_support/data_packages.yaml) defines context packages a tool may provide to a review workflow, and the availability states a tool reports when it cannot provide one.
- [content/tool_support/prechecks.yaml](../content/tool_support/prechecks.yaml) defines deterministic candidate checks.
- [content/tool_support/authoring_guidance.yaml](../content/tool_support/authoring_guidance.yaml) names the guidelines a tool should deliver while an author or an AI agent is writing.

All of it is published in one file, [dist/sccg.full.json](../dist/sccg.full.json): review profiles, data packages and pre-checks at its root, the authoring set under `authoring_guidance`. The diagram layout in [content/tool_support/data_package_diagram_layout.yaml](../content/tool_support/data_package_diagram_layout.yaml) is an input to this site's profile diagrams and is not published.

Validation ensures every review profile and pre-check references existing guideline IDs and data package IDs, and enforces the structural rules below.

## Element vocabulary

`selectable_elements` is the complete set of elements a review profile may apply to, named in GSN and CAE because those are the notations authors and reviewers see. Each entry carries an `element_role`: `claim`, `strategy`, `evidence`, `context`, `assumption`, `justification`, or `challenge`.

`element_role` is the mapping point for a tool whose internal model is neither GSN nor CAE. Map the tool's own element types onto the role, present element names in the notation the user sees, and match profiles by those names. The same roles are used by selected-element data packages and by `tool.repair`, so one mapping serves element selection, profile selection, and repair rendering.

A guideline's `tool.applicable_elements` may only use names from this vocabulary, and lists exactly the elements on which the guideline is judged when selected: those whose review profile applies it. A guideline that bears on an element only as surrounding context, such as SU.2 on the context a claim depends on, does not list it.

## Data packages

A data package describes information that may be available to a tool or reviewer.

Each package has a `role`:

- `selected_element` marks the package carrying the element under review. There is one per element role — `SELECTED_CLAIM`, `SELECTED_STRATEGY`, `SELECTED_EVIDENCE`, `SELECTED_CONTEXT`, `SELECTED_ASSUMPTION`, `SELECTED_JUSTIFICATION`, `SELECTED_CHALLENGE` — and every review profile requires exactly one of them. A tool that does not want to hard-code the seven names can find it by role.
- `supporting` marks everything supplied around the reviewed element.

`required_fields` are the fields a supplied package must carry; a list-valued field may be empty, and an absent field is not the same as an empty list. `optional_fields` are useful where the tool has them. Packages carrying a single element use `element_id`, `element_type`, and `text`, and array-valued fields contain elements of the same shape.

## Availability

Record what the tool supplied once per review. Check for counted omissions before treating a returned list as complete. The [brake controller example](architecture.md#what-was-available) explains how a visible citation can lead to inaccessible information.

Use the generated [availability rules](../tool-integration.md#data-package-availability) and [size limits](../tool-integration.md#size-limits) when assembling packages. Keep the published order and count omitted items and unchecked candidates. Run pre-checks on the whole case before limiting the packet. See [missing data in review profiles](review-profiles.md#when-data-is-missing) for reviewer behavior.

## Package fields

Every package publishes `field_meanings`, one line per field, and `field_types`, the type of each field. Use these names for package contents and omission counts. Only published fields count toward availability.

A type is `string`, `boolean`, `positive integer`, one of the registry's `item_types`, or a list of one, such as `list of parent_element`. An item type is the shape of an object a field carries: `parent_element` is an `element` (`element_id`, `element_type`, `text`) with a `relationship_type` and, where the tool has modules, a `module`. [dist/data_package_payloads.schema.json](../dist/data_package_payloads.schema.json) is the same as JSON Schema, generated from the catalogue, so a tool can check each package it sends against `definitions/<package id>`, limits included. A tool may add fields of its own to a package or an item; a review is not required to read them.

See the generated [package fields](../tool-integration.md#data-package-fields) for the current definitions.

## Review profiles

A review profile groups guidelines for a common review intent. Profiles identify applicable notation elements, guideline IDs, required data packages, and optional data packages.

Each selectable element maps to exactly one profile, and each profile's elements all share one element role, so a tool can resolve the profile from the selected element without asking the user. A large profile may also publish `review_passes`, a split of its guidelines by review question that a tool can fan out over without changing which profile applies.

## Neighbouring guidelines

Where two guidelines have been observed to be cited in each other's place, each carries `distinguish_from`: the neighbour's id and a note saying which to cite when. A tool should deliver the notes with the guidelines, so that two reviews citing the same defect cite the same id. In a review split into passes, a note can name a guideline that is not in the pass; the review pass instruction then leaves that defect to the pass that carries the guideline, or, where the profile does not apply it, outside the review.

## Pre-checks

Pre-checks are deterministic candidate checks. They can identify cases worth review, but their `interpretation` field should make clear that reviewer or AI judgment is still required. Each pre-check's `fires_when` sentence defines the check: a tool that answers a different question must not report that pre-check's id.

## Authoring guidance

The authoring set is the SCCG subset a tool delivers while an element is being written, rather than when it is reviewed. `core_rules` is an ordered list of guidelines, each rendered from that guideline's own `short_rule`, with a recorded reason for its inclusion; every guideline category is represented. `element_rules` names the review profile each element role will be judged under, so a tool's authoring guidance and its review criteria come from the same source and cannot drift apart.

The set is a delivery subset, not a reduced standard. A tool must not present it as the whole of SCCG.
