---
layout: default
title: Editable review examples
description: Small GSN cases for exploring SCCG review decisions in Assurance Forge.
---

Download a case and open it in [Assurance Forge](https://github.com/lasrod/assurance-forge/releases/tag/0.8.0). Each drawing isolates one decision. The linked fixtures define the expected tool output.

| Editable case | What to inspect | Relationship to tests |
| --- | --- | --- |
| [Shared evidence](shared-evidence/shared-evidence.sacm.xmi) | [Follow E to both users](../architecture.md#two-views-of-the-shared-report) | [Different strategy placement](shared-evidence/README.md) |
| [Siblings](siblings/siblings.sacm.xmi) | [Compare G2 and G4](../architecture.md#who-covers-restart) | One branch of the [restart fixture](../../conformance/cases/siblings-by-strategy.json), with expanded G2 and G3 and a new parent goal |
| [Confidence](confidence/confidence.sacm.xmi) | [Follow CA1 to Sn2](../architecture.md#confidence-in-evidence-has-its-own-support) | The [gate fixture](../../conformance/cases/supported-claims-other-elements.json) also includes a calibration strategy and a challenge |
| [Availability](availability/availability.sacm.xmi) | [Consider losing access to Sn1](../architecture.md#what-was-available) | The [module fixture](../../conformance/cases/ev1-citation-not-available.json) uses a remote citation where the drawing supplies a local log |
| [Findings](findings/findings.sacm.xmi) | [Vary the temperature evidence](../architecture.md#why-split-claim-reviews) | Teaching example for the [claim review wording](../../tests/fixtures/claim-review-wording.json) |

## Refresh a drawing

Open the XMI, check the links and choose **File → Export → Diagram as SVG**. Export the whole case as one file with the light appearance. These exports used the web edition of Assurance Forge 0.8.0. Save the SVG in `assets/illustrations/` using the case directory name. Keep a text description of the relationships with the figure.
