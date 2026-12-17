# Security and error reporting

SCCG is review guidance and a machine-readable catalogue that tools load and send to reviewers, including AI reviewers. A defect in it can change what a review checks, so two kinds of report matter here.

## Report privately

Use [GitHub private vulnerability reporting](https://github.com/lasrod/safety-case-core-guidelines/security/advisories/new) for anything that could be abused before it is fixed, for example:

- text in the catalogue that would make a tool or an AI reviewer skip a guideline, suppress a review pass, or treat a case as approved;
- a way to publish a catalogue, release, or site build that did not come from a reviewed commit on `main`;
- a vulnerable dependency or workflow step that exposes the repository or its releases.

Please include the affected version (`sccg_version` and `schema_version`, or the commit), what you observed, and how to reproduce it. You will get an acknowledgement within seven days.

## Report in the open

Open an [issue](https://github.com/lasrod/safety-case-core-guidelines/issues) for an ordinary error in the guidance: a guideline that is wrong, ambiguous or missing, a misattributed source, a profile that omits a guideline it should apply, or a pre-check whose `fires_when` gives the wrong answer. Name the guideline, profile or pre-check ids and the `sccg_version` you read.

## Supported versions

Fixes go into the next release. A published release is never changed after it is tagged: a faulty release is followed by a corrected one, and the affected versions and ids are listed in the [tool integration changelog](tool-integration.md#versioning-and-compatibility) so that reviews made with them can be reassessed.
