# Review Profiles

Review profiles are authored in [content/tool_support/review_profiles.yaml](../content/tool_support/review_profiles.yaml) and published in [dist/sccg.full.json](../dist/sccg.full.json), under `review_profiles`.

Each profile contains:

- `id`
- `display_name`
- `description`
- `applies_to`, naming elements from `selectable_elements`
- `guideline_ids`
- `required_data`
- `optional_data`
- `data_rationale`, explaining why each required and optional data package is used by that profile
- `review_passes`, optional, splitting a large profile's guidelines by review question
- `when_absent`, optional, an exception to the general rule for missing data

## Selecting a profile

Each selectable element maps to exactly one profile, so a tool resolves the profile from the selected element without asking the user. The elements of a profile all share one `element_role`, and the profile requires exactly one data package whose `role` is `selected_element` and whose `element_role` matches. Validation enforces all three rules.

That is the intended lookup: from the selected element, to its element role, to the profile, to the selected-element package that carries it.

## Review passes

`claim_review` applies 35 guidelines, which is a long checklist for a person and a crowded request for a model: guidelines that answer the same kind of question are more often cited in each other's place when they arrive together. `review_passes` splits the profile into four questions (wording, structure, sufficiency, reasoning). Each guideline of the profile is in exactly one pass, so a reviewer can work through them in turn, and a tool can send one request per pass and merge the findings. Profile selection does not change: the element still resolves to one profile.

In claim review the sufficiency pass puts RD.3, LF.5, LF.7 and SU.1 together. One reviewer can distinguish a hidden exclusion from overgeneralization, an unanswered adverse result or a separate challenge. Use the catalogue's pass assignments even when a guideline ID starts with LF.

Two registry-level sentences make a fanned-out review the same across tools. `review_pass_instruction` is sent verbatim with each pass request, with `{question}` replaced by the pass's question. It also says that where a neighbour note assigns a defect to a guideline that is not in the pass, the defect is not a finding in that pass: another pass reports it if the profile applies that guideline, and otherwise it is outside the profile, as it is in a single-request review. One defect is then not reported once per pass under two ids. `review_pass_merge` says that a finding counts only for the pass that carries its guideline, so one cited under another pass's guideline is discarded, and that a review with a pass that did not complete is incomplete rather than clean.

## When data is missing

The data package registry publishes one rule, `when_unavailable`, for every profile and package: assess every guideline against the data that was supplied. The tool records the state of each profile package in `package_availability` for every performed review. An `empty` package is a fact about the case that the review may rely on, for example that a claim has no path to evidence. A package that is `not_implemented` or `withheld` is never a finding and never a reason to skip a guideline. A profile does not need a statement of its own for that to hold.

A supporting list with counted omissions makes its package `partial`, even when no candidates could be checked. Under `when_partial`, review the supplied items and avoid inferring absence from an incomplete list. Report `cannot_judge` with a reason when the judgment requires the whole list.

A `when_absent` entry is the exception: it names a required package whose absence leaves some of the profile's guidelines with nothing to judge, and what the review should say instead. No profile carries one in the current content. `evidence_review` used to carry one for `EVIDENCE_BASIS`, but the guidelines it silenced turned out to be assessable from the argument itself, so the package is now optional and the general rule applies.

## Validation

Validation requires all `guideline_ids` to exist in [content/guidelines/](../content/guidelines/) and not be retired, all data package IDs to exist in [content/tool_support/data_packages.yaml](../content/tool_support/data_packages.yaml), each `data_rationale.required` / `data_rationale.optional` list to match the profile's `required_data` / `optional_data` list exactly, `review_passes` to list every guideline of the profile exactly once and nothing else, and each `when_absent` entry to name a required package of that profile and only guidelines that profile applies.

Coverage output in [generated/review_profile_coverage.md](../generated/review_profile_coverage.md) shows which guidelines are included in each profile and which guidelines are not mapped to any profile.

Profiles are intended as reusable review intents. They should stay focused enough for a tool or reviewer to request the right context without pulling in unrelated guideline families.
