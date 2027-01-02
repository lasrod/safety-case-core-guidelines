---
title: Start here
description: The smallest useful SCCG integration, and how to grow it.
---

# Start here

This page is for a developer adding SCCG to a tool. Everything you need is in one file, `sccg.full.json`. Two more files check what you send and store.

Download all three from a [release](https://github.com/lasrod/safety-case-core-guidelines/releases), and keep to that version until you choose to move:

```bash
base=https://github.com/lasrod/safety-case-core-guidelines/releases/download/0.20.0
curl -fLO $base/sccg.full.json
curl -fLO $base/data_package_payloads.schema.json
curl -fLO $base/review_result.schema.json
```

## Choose what you need

The three uses are independent. Any one of them is a complete integration.

| You want to | Use | You have to build |
| --- | --- | --- |
| Help people or an AI write better arguments | `authoring_guidance.core_rules` | Nothing. Show the text, or add it to the AI's instructions |
| Flag likely problems without an AI | `prechecks` | Matching on text and links, as each check's `fires_when` says |
| Have a person or an AI review an element | `review_profiles` | A request and a stored result, as below |

## Review one element

Put the element in the middle and collect what is around it. This is a claim review; each [profile](lookup.md#profiles) has its own picture.

[![What to send for a claim review: what the claim supports is above it, its support is below, and its context is beside it. Optional packages are listed separately.](../assets/profiles/claim_review.svg)](../assets/profiles/claim_review.svg)

1. Find the profile whose `applies_to` names the element's type, such as `assumption_review` for a GSN Assumption.
2. Send the reviewer:
   - the element, as the profile's `SELECTED_...` package
   - the profile's guidelines, with their `distinguish_from` notes
   - `review_result.instruction` and the assessment codes
   - `when_unavailable`, and which packages you did not supply
   - the profile's `data_rationale` for the packages you send.
3. Store one assessment per guideline, and record which packages you supplied.

A claim has 36 guidelines, so its profile splits them into four passes. Sending one request per pass works best. Each has the same packages, only its own guidelines, and `review_pass_instruction` with the pass's question filled in. Every other profile is a single request.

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

This code finds the profile and builds the requests. Send each one to the reviewer as text.

```python
import json

with open("sccg.full.json", encoding="utf-8") as file:
    sccg = json.load(file)

ANSWER_FORMAT = (
    "Return only a JSON list with one item per guideline: guideline_id and code. "
    "For the code finding, add findings, a list of objects with problem, why_it_matters and repair. "
    "For the code cannot_judge, add cannot_judge, an object with package and reason."
)

def build_requests(element_type, packages):
    profile = next(p for p in sccg["review_profiles"] if element_type in p["applies_to"])
    guidelines = {g["id"]: g for g in sccg["guidelines"]}

    availability = {}
    for name in profile["required_data"] + profile["optional_data"]:
        if name not in packages:
            availability[name] = {"state": "not_implemented"}
        elif any(packages[name].values()):
            availability[name] = {"state": "available"}
        else:
            availability[name] = {"state": "empty"}  # you looked, and there is nothing

    requests = []
    whole_profile = [{"id": None, "guideline_ids": profile["guideline_ids"]}]
    for part in profile.get("review_passes", whole_profile):
        request = {
            "profile_id": profile["id"],
            "pass_id": part["id"],
            "instruction": sccg["review_result"]["instruction"],
            "answer_format": ANSWER_FORMAT,
            "assessment_codes": sccg["review_result"]["assessment_codes"],
            "when_unavailable": sccg["when_unavailable"],
            "guidelines": [guidelines[i] for i in part["guideline_ids"]],
            "packages": packages,
            "package_availability": availability,
            "data_rationale": [
                row for rows in profile["data_rationale"].values() for row in rows if row["id"] in packages
            ],
        }
        if part["id"]:
            request["pass_instruction"] = sccg["review_pass_instruction"].format(question=part["question"])
        requests.append(request)
    return requests
```

The reviewer returns only the list of `assessments`. Your tool adds everything around it, because only your tool knows what was sent. The stored result can look like this, with the `sccg_version` of the catalogue you loaded. For a claim, put the four replies in one result, as four entries in `passes`, each with the `pass_id` of its request.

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
| 2. Its neighbours | `PARENT`, `CHILDREN`, `DIRECT_CONTEXT`. In an evidence review, also `EVIDENCE_ITEM` | The links to and from the element |
| 3. The argument around it | `INHERITED_CONTEXT`, `STRATEGY`, `EVIDENCE_PATH`, `SUPPORTED_CLAIMS` | To follow links up and down the argument |
| Extras, only if you have the data | `CHALLENGES`, `SIBLING_CLAIMS`, `CONFIDENCE_OF`, `EVIDENCE_BASIS`, `PROJECT_GLOSSARY`, `STANDARD_LINKS`, `CHANGE_HISTORY` | The matching feature or records |

A profile lists only some of these. Look up a package in the [lookup](lookup.md#packages) when you build it, and skip the rest.

`EVIDENCE_ITEM` holds the details of one document, such as its version and date. In an evidence review, that is the document the selected evidence cites. SCCG does not yet say which one to send for a claim or a justification, so record it as `not_implemented` there.

### A claim with its neighbours

Here G2 is under review. The goal about detecting people is left out to keep the example short.

```text
G1  Vehicles do not hit people in the warehouse.
└── S1  Argue over detecting people and stopping in time.
    └── G2  Each vehicle stops within 2 m of detecting a person.
        ├── Sn1  Stop test report, 40 runs.
        ├── C1   Context: vehicles drive at 1 m/s or slower.
        └── A1   Assumption: the warehouse floor stays dry.
```

The tool sends four packages. The parent is the strategy S1, the next element up, and not the goal above it.

```json
{
  "SELECTED_CLAIM": {
    "element_id": "G2",
    "element_type": "GSN Goal",
    "text": "Each vehicle stops within 2 m of detecting a person."
  },
  "PARENT": {
    "parent_elements": [{
      "element_id": "S1",
      "element_type": "GSN Strategy",
      "text": "Argue over detecting people and stopping in time.",
      "relationship_type": "supported_by"
    }]
  },
  "CHILDREN": {
    "child_elements": [{
      "element_id": "Sn1",
      "element_type": "GSN Solution",
      "text": "Stop test report, 40 runs."
    }],
    "relationship_types": ["supported_by"]
  },
  "DIRECT_CONTEXT": {
    "context_elements": [{
      "element_id": "C1",
      "element_type": "GSN Context",
      "text": "Vehicles drive at 1 m/s or slower."
    }],
    "assumptions": [{
      "element_id": "A1",
      "element_type": "GSN Assumption",
      "text": "The warehouse floor stays dry."
    }],
    "justifications": []
  }
}
```

Write link types with underscores, as here: `supported_by`, `in_context_of` and `challenges`.

## Check your work

Check what you send and what you store against the two schemas. In Python, with `jsonschema`:

```python
import json
from jsonschema import Draft7Validator

def load(name):
    with open(name, encoding="utf-8") as file:
        return json.load(file)

packages = load("data_package_payloads.schema.json")
results = load("review_result.schema.json")

def package_errors(package_id, content):
    schema = {"$ref": f"#/definitions/{package_id}", "definitions": packages["definitions"]}
    return [error.message for error in Draft7Validator(schema).iter_errors(content)]

def result_errors(result):
    return [error.message for error in Draft7Validator(results).iter_errors(result)]

print(package_errors("SELECTED_ASSUMPTION", {"element_id": "A1"}))  # two fields are missing
```

Check each package against its own definition, as above. **The package schema as a whole accepts anything.**

The schemas check the form, not whether the content is right. They accept a wrong parent, a result stored for the wrong element, and a package marked as missing that you did send. So also check in your tool that:

- the element and the package states in the result match the request
- from level 2, your packages match the [conformance cases](../conformance/README.md). For a claim, start with G2 in [this case](../conformance/cases/profiles-structural-packages.json).

Tell users what was checked. A level 1 review covers how an element is written. It does not cover the argument around it.

## Keep up to date

The catalogue has two versions. `sccg_version` is the guidelines, and every result records it. `schema_version` is the structure of the files. Check its major number, which is 6 for the code on this page. A minor version adds optional things and does not change what you already read. The [changelog](../CHANGELOG.md) says what each version asks of a tool.

To build more than this, go on to [Tool integration](../tool-integration.md).
