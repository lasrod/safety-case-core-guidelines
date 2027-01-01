# Security Policy

## Reporting a vulnerability

**Please do not open a public issue for a security vulnerability.** Report it with GitHub's
[Report a vulnerability](https://github.com/lasrod/safety-case-core-guidelines/security/advisories/new)
form. Only the maintainer sees it.

Say what the issue is and where, how to reproduce it, what an attacker could achieve, and which
`sccg_version` and `schema_version`, or commit, you tested.

A mistake in the guidance, such as a wrong guideline, source, profile or pre-check, is not a
vulnerability. Open an [issue](https://github.com/lasrod/safety-case-core-guidelines/issues/new/choose) for it.

## What to expect

One person maintains SCCG, so these are targets and not guarantees:

| Stage | Target |
|---|---|
| Acknowledgement of your report | within 7 days |
| Initial assessment | within 14 days |
| Fix or documented mitigation for an accepted issue | in the next release |

You are credited in the advisory and the changelog unless you ask not to be. If a report is
declined, you are told why.

## Supported versions

Only the **latest release** receives fixes. A published release never changes. A faulty one is
followed by a corrected one, and the [changelog](CHANGELOG.md) lists the affected versions and ids, so
that you can reassess reviews made with them.

## Scope

Tools send the catalogue to reviewers, often word for word and often to an AI. So the main risks are
what a review is told to do, and whether the catalogue is the one that was released.

**In scope**

- Text in the catalogue that makes a tool or an AI reviewer act outside its review. Examples are
  skipping a guideline, reporting a case as approved, or following instructions found in a case.
- A change in meaning without a version change, or a retired id that is reused.
- A way to publish a catalogue, release or site that did not come from a reviewed commit on `main`, or
  to change a published release.
- Vulnerabilities in the build, the checks, the workflows or the published site.

**Out of scope**

- Tools that use SCCG. Report those to the tool, such as
  [Assurance Forge](https://github.com/lasrod/assurance-forge/security).
- The Python dependencies themselves, unless SCCG's use makes the problem worse.
- Attacks that need a compromised machine or write access to the repository.
- Scanner findings with no demonstrated impact.

## Dependency updates

The Python dependencies only build and check SCCG. None is part of `dist/`. They are pinned with
hashes. A known vulnerability is handled within 14 days of its advisory: the dependency is updated, or, if SCCG is not
affected, an `osv-scanner.toml` is added with the reason and an expiry date. Other updates are merged, or
declined with a reason, within 30 days of Dependabot's proposal.

## How security is checked

- **Validate** checks the content and every generated file on each change, and compares the catalogue
  with the last release. See [the rules](CONTRIBUTING.md#what-validation-enforces).
- **Security** runs osv-scanner, gitleaks and CodeQL on each change and every week. OpenSSF Scorecard
  runs on `main`.
- **Release** rebuilds the files from the version tag and drafts a release with checksums and a build
  attestation, which the maintainer publishes. To check a file, see [Versioning](tool-integration.md#versioning-and-compatibility).

Workflows are read-only by default. Only the site deployment and the release job can publish the site
or a release, and neither runs code from the repository.

## What this policy does not claim

SCCG is not a standard, and it is not certified or approved for any regulatory or safety
qualification process.
