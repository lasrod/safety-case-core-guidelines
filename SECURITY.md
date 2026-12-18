# Security Policy

## Reporting a vulnerability

**Please do not open a public issue for a security vulnerability.**

Report it privately through GitHub's
[Report a vulnerability](https://github.com/lasrod/safety-case-core-guidelines/security/advisories/new)
form, which creates a draft advisory visible only to the maintainer.

Please include, as far as you can:

- What the issue is, and the file, guideline, profile or pre-check it is in.
- How to reproduce it, ideally with the input or the tool request that shows it.
- What an attacker could achieve.
- The version you tested: `sccg_version` and `schema_version`, or the commit.

An error in the guidance itself, such as a wrong or ambiguous guideline, a
misattributed source, a profile that omits a guideline it should apply, or a
pre-check whose `fires_when` gives the wrong answer, is not a vulnerability.
Open an [issue](https://github.com/lasrod/safety-case-core-guidelines/issues/new/choose)
for it, naming the ids and the `sccg_version` you read.

## What to expect

The Safety Case Core Guidelines are maintained by one person as an open project.
There is no security team and no on-call rotation, so response times are
best-effort rather than contractual:

| Stage | Target |
|---|---|
| Acknowledgement of your report | within 7 days |
| Initial assessment | within 14 days |
| Fix or documented mitigation for an accepted issue | in the next release |

You will be credited in the advisory and the changelog unless you ask not to
be. If a report is declined, you will be told why.

## Dependency updates

The Python dependencies are used only to build and check the catalogue and the
site; none of them ships in `dist/`. They are pinned with hashes. A known
vulnerability in one is handled within 14 days of its advisory: the dependency
is updated, or, when SCCG is not affected, the advisory is ignored in
`osv-scanner.toml` with the reason and a date when it is looked at again. Other
updates are merged, or declined with the reason, within 30 days of Dependabot's
weekly proposal.

## Supported versions

Only the **latest release** receives fixes. A release is never changed after it
is tagged: a faulty one is followed by a corrected release, and the affected
versions and ids are listed in the
[tool integration changelog](tool-integration.md#versioning-and-compatibility)
so that reviews made with them can be reassessed.

## Scope

SCCG publishes review guidance and a machine-readable catalogue that tools load
and send, often verbatim, to reviewers, AI reviewers included. The risks that
matter most are about what a review is told to check, and whether the catalogue
a tool loads is the one that was released.

**In scope**

- Text in the catalogue that would make a tool or an AI reviewer act outside
  its review: skip a guideline, suppress a review pass, report a case as
  reviewed or approved, or follow instructions taken from a case.
- A silent change in what the guidance means. Two catalogues published under
  one version, a guideline, profile or pre-check changed without a version
  change, or a retired id reused, is treated as seriously as a vulnerability,
  because a review that cites a version must be able to say what it applied.
- A way to publish a catalogue, release or site build that did not come from a
  reviewed commit on `main`, or to change a release after it is tagged.
- Vulnerabilities in how the repository builds, checks or publishes, including
  its workflows and the published site.

**Out of scope**

- Vulnerabilities in tools that consume SCCG. Report those to the tool, such as
  [Assurance Forge](https://github.com/lasrod/assurance-forge/security).
- Vulnerabilities in the Python dependencies themselves. Report those upstream,
  and tell us if SCCG's use of one makes it materially worse.
- Attacks requiring an already-compromised machine or an attacker who can
  already write to the repository.
- Findings from automated scanners with no demonstrated impact.

## How security is checked

Every change and a weekly run are checked by two workflows, and a third makes
each release:

- **Validate** (`.github/workflows/validate-and-sync.yml`) validates the
  authored content and every generated output, and compares the catalogue with
  the last release so that nothing changes under an existing version. It also
  runs the tests in `tests/`. The rules are in
  [CONTRIBUTING.md](CONTRIBUTING.md#versioning).
- **Security** (`.github/workflows/security.yml`) runs osv-scanner on the
  pinned dependencies, gitleaks on the history, CodeQL on the Python and the
  workflows, and OpenSSF Scorecard.
- **Release** (`.github/workflows/release.yml`) runs only for a pushed version
  tag on `main`. It rebuilds the catalogue from the tag, requires it to match
  what is committed, validates it, and publishes each file with a GitHub
  build provenance attestation and a `SHA256SUMS`, as a draft the maintainer
  publishes. `gh attestation verify` checks that a file came from this
  workflow and that tag; the release notes give the command.

Workflows are read-only by default. Only two jobs can publish, and neither runs
repository code: the Pages deployment, and the release job that attests the
files and drafts the release.

## What this policy does not claim

SCCG is not a standard, and it is not certified, assessed or approved for use in
any regulatory or safety-qualification process. This policy describes how
security reports are handled; it is not a statement of assurance about the
guidelines.
