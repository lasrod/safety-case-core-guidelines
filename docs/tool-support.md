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

A tool that cannot supply a package should report which state applies rather than omitting it silently: `available`, `not_implemented` (no source for it at all), `empty` (a source exists and this case has nothing in it), or `withheld` (the data exists and was deliberately not shared). A review told nothing assumes the data does not exist, and may report a sufficiency finding that is an artifact of what it was not shown.

Check for omissions first. A supplied supporting package is `partial` if a list excludes counted items or unchecked candidates, even with no published limit and no items returned. Otherwise a supplied package is `available` when its required fields are present and at least one of its fields is populated, and `empty` when it is supplied with nothing in it. A field is populated when its value is anything other than null, an empty string, an empty list, or an empty object. For example, `CHILDREN` with no children and no omissions is `empty`.

Every package publishes `field_meanings`, one line per field, and `field_types`, the type of each field. Use these names for package contents and omission counts. Only published fields count toward availability.

A type is `string`, `boolean`, `positive integer`, one of the registry's `item_types`, or a list of one, such as `list of parent_element`. An item type is the shape of an object a field carries: `parent_element` is an `element` (`element_id`, `element_type`, `text`) with a `relationship_type` and, where the tool has modules, a `module`. [dist/data_package_payloads.schema.json](../dist/data_package_payloads.schema.json) is the same as JSON Schema, generated from the catalogue, so a tool can check each package it sends against `definitions/<package id>`, limits included. A tool may add fields of its own to a package or an item; a review is not required to read them.

What the review then does is one rule for every profile, published as `when_unavailable` in [dist/sccg.full.json](../dist/sccg.full.json): assess every guideline against what was supplied. The tool records the state of each profile package in `package_availability` for every performed review. An `empty` package is a fact about the case that a review may rely on, such as a claim with no path to evidence. A package that is `not_implemented` or `withheld` is never a finding and never a reason to skip a guideline. A profile's `when_absent` entry is the only exception, and no profile currently carries one. The rule covers the packages around the reviewed element: if the selected-element package itself is unavailable there is nothing to review, and the tool reports that no review was performed rather than an empty result.

Some supporting lists have published limits. The packages that grow with the case (`PARENT`, `CHILDREN`, `DIRECT_CONTEXT`, `INHERITED_CONTEXT`, `STRATEGY`, `EVIDENCE_PATH`, `SUPPORTED_CLAIMS`) publish `max_items` for each list field. A tool that holds more sends the first items in the field's published order, which keeps the nearest or first-listed, reports the package as `partial`, and says how many items it left out. A review then follows `when_partial`: it judges what was sent, never concludes from a partial list that something is missing from the case, and says that a judgment needing the whole list could not be made on the data supplied. Pre-checks are not limited; a tool runs them on the whole case.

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
