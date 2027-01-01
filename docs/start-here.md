---
title: Start here
description: The smallest useful SCCG integration, and how to grow it.
---

# Start here

This page is for a developer adding SCCG to a tool. You need one file, [dist/sccg.full.json](../dist/sccg.full.json). Everything else is reference.

## Choose what you need

The three uses are independent. Any one of them is a complete integration.

| You want to | Use | You have to build |
| --- | --- | --- |
| Help people or an AI write better arguments | `authoring_guidance.core_rules` | Nothing. Show the text, or add it to the AI's instructions |
| Flag likely problems without an AI | `prechecks` | Matching on text and links, as each check's `fires_when` says |
| Have a person or an AI review an element | `review_profiles` | A request and a stored result, as below |

## Review one element

Put the element in the middle and collect what is around it. This is a claim review; each [profile](../tool-integration.md#review-profiles) has its own picture.

[![What to send for a claim review: what the claim supports is above it, its support is below, and its context is beside it. Optional packages are listed separately.](../assets/profiles/claim_review.svg)](../assets/profiles/claim_review.svg)

1. Find the profile whose `applies_to` names the element's type, such as `assumption_review` for a GSN Assumption.
2. Send the reviewer:
   - the element, as the profile's `SELECTED_...` package
   - the profile's guidelines, with their `distinguish_from` notes
   - `review_result.instruction` and the assessment codes
   - `when_unavailable`, and which packages you did not supply.
3. Store one assessment per guideline, and record which packages you supplied.

A claim has 36 guidelines, so its profile splits them into four passes. Send one request per pass, each with `review_pass_instruction`. Every other profile is a single request.

### A complete example

The tool knows only the element. It sends one package:

```json
{
  "SELECTED_ASSUMPTION": {
    "element_id": "A1",
    "element_type": "GSN Assumption",
    "text": "The warehouse floor stays dry."
  }
}
```

The stored result can look like this. Use the version of the catalogue you loaded.

```json
{
  "sccg_version": "0.20.0",
  "profile_id": "assumption_review",
  "element_id": "A1",
  "element_type": "GSN Assumption",
  "status": "complete",
  "package_availability": {
    "SELECTED_ASSUMPTION": {"state": "available"},
    "DIRECT_CONTEXT": {"state": "not_implemented"},
    "INHERITED_CONTEXT": {"state": "not_implemented"},
    "CHALLENGES": {"state": "not_implemented"},
    "PARENT": {"state": "not_implemented"},
    "CHANGE_HISTORY": {"state": "not_implemented"},
    "PROJECT_GLOSSARY": {"state": "not_implemented"}
  },
  "passes": [{
    "profile_id": "assumption_review",
    "pass_id": null,
    "status": "completed",
    "assessments": [
      {"guideline_id": "AR.1", "code": "no_finding"},
      {"guideline_id": "AR.7", "code": "no_finding"},
      {"guideline_id": "SU.1", "code": "cannot_judge", "cannot_judge": {
        "package": "PARENT",
        "reason": "The claim that relies on the dry floor is not shown."
      }},
      {"guideline_id": "SU.2", "code": "cannot_judge", "cannot_judge": {
        "package": "DIRECT_CONTEXT",
        "reason": "A justification could be attached to the assumption."
      }},
      {"guideline_id": "SU.4", "code": "cannot_judge", "cannot_judge": {
        "package": "INHERITED_CONTEXT",
        "reason": "Monitoring could be defined higher in the argument."
      }},
      {"guideline_id": "SU.10", "code": "finding", "findings": [{
        "problem": "The assumption covers the whole floor at all times and does not say how dry is dry enough.",
        "why_it_matters": "Nobody can tell whether a wet loading bay breaks it.",
        "repair": "Name the area and the condition, such as no standing water in lanes 1 to 4."
      }]},
      {"guideline_id": "RD.1", "code": "no_finding"}
    ]
  }]
}
```

`not_implemented` is a normal answer, **even for a package the profile calls required**. Only the selected element is mandatory. The reviewer answers `cannot_judge` where the missing data matters, so the result never claims more than was looked at.

## Grow when it pays off

Each level turns more `cannot_judge` answers into real ones. Stop where the benefit stops.

| Level | Add | Your tool needs |
| --- | --- | --- |
| 1. The element | `SELECTED_...` | The element's text and type |
| 2. Its neighbours | `PARENT`, `CHILDREN`, `DIRECT_CONTEXT`, `EVIDENCE_ITEM` | The links to and from the element |
| 3. The argument around it | `INHERITED_CONTEXT`, `STRATEGY`, `EVIDENCE_PATH`, `SUPPORTED_CLAIMS` | To follow links up and down the argument |
| Extras, only if you have the data | `CHALLENGES`, `SIBLING_CLAIMS`, `CONFIDENCE_OF`, `EVIDENCE_BASIS`, `PROJECT_GLOSSARY`, `STANDARD_LINKS`, `CHANGE_HISTORY` | The matching feature or records |

A profile lists only some of these. Look up a package in [tool integration](../tool-integration.md#data-package-fields) when you build it, and skip the rest.

## Check your work

- Validate what you send with [data_package_payloads.schema.json](../dist/data_package_payloads.schema.json), and what you store with [review_result.schema.json](../dist/review_result.schema.json).
- From level 2, compare your packets with the [conformance cases](../conformance/README.md).
- Say what was checked. A level 1 review covers how an element is written. It does not cover the argument around it.

## Keep up to date

Pin a release. Check the major number of `schema_version`. A minor version adds optional things and does not change what you already read. The [changelog](../CHANGELOG.md) says what each version asks of a tool.
