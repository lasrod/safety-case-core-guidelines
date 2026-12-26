# Assurance Forge migration to SCCG contract 5

Use the catalogue and both generated schemas from the same revision. The first content version with this contract is 0.14.0. Update the packet builder, review adapter, storage and coverage display together.

## Assemble the result

1. Read the profile's `required_data` and `optional_data` from `dist/sccg.full.json`. Find the package with role `selected_element`. If it is empty, withheld or unimplemented, skip reviewer calls. Record its state, a reason and an empty pass list. Supporting states are optional in this case.
2. Otherwise freeze one set of packets across all passes. Record every package in the profile, including optional packages and those that block no judgment. Use the registry's availability states. Distinguish an empty source from a source the tool lacks (`not_implemented`) and data deliberately withheld. If the packets change between passes, start a new review.
3. For any supporting list with omissions, copy positive per-field counts to `package_availability[package].omitted` and use state `partial`. Count applicable items left out and candidates whose relevance could not be checked, each once. This includes truncation at `max_items`. Omit counts for every other state. Remove the old root `partial_packages` map.
4. Send package states, the updated availability instructions and the profile's review instructions with each request. Request assessments from the reviewer. Change the structured response for `cannot_judge` from `{package, state}` to `{package, reason}`. Require a specific explanation. Resolve the package against the profile's supporting packages. Never copy a state from reviewer output.
5. Assemble the root in Assurance Forge. Reject duplicate JSON keys before parsing discards them. Validate packets against `dist/data_package_payloads.schema.json` and the assembled result against `dist/review_result.schema.json`. Compare states and counts with the actual packet snapshot. JSON Schema alone cannot verify what was sent.
6. Display availability from the root, including packages no assessment mentions. Track completed passes separately from judgments. A complete review can include `cannot_judge`. Exclude `not_performed` from completed reviews.

For upgrades from 0.12.2, also retain paths ending at inaccessible citations. Preserve `cites` and mark only the citing path element with `citation_unavailable: true`. A populated EVIDENCE_PATH can be available while EV.1 still needs the unavailable target. Check element/profile compatibility, unique pass IDs and full pass coverage for completed reviews.

## Glossary search in Assurance Forge

Keep the 1,000-character search limit in `Builder::package` if needed. If two glossary terms exceeded it, send the matching terms you found and record `"PROJECT_GLOSSARY": {"state": "partial", "omitted": {"terms": 2}}` in the result. The count describes skipped candidates. It does not establish that the reviewed element uses either term. Exclude checked nonmatches from the count.

If no matches were found, still send `{"terms": []}` with the same partial state and counts. Use `empty` only after a complete search with no matches. A reviewer who needs those definitions for CL.5 should report `cannot_judge` and explain the search limitation. Keep independently established findings. Apply the same rule to incomplete lists in `STANDARD_LINKS` and `CHANGE_HISTORY`. Selected elements still require state `available` for a performed review.

## Examples

A subject withheld before review needs no supporting packets.

```json
{
  "sccg_version": "0.14.0",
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
  "sccg_version": "0.14.0",
  "profile_id": "challenge_review",
  "element_id": "CC1",
  "element_type": "GSN Counter Claim",
  "status": "complete",
  "package_availability": {
    "SELECTED_CHALLENGE": {"state": "available"},
    "PARENT": {"state": "available"},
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
