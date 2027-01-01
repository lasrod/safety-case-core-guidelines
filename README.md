# Safety Case Core Guidelines

Published site: https://lasrod.github.io/safety-case-core-guidelines/

This repository contains the authored source, generated website page, and tool-facing distribution files for the Safety Case Core Guidelines (SCCG).

- [Guidelines](index.md) — look up a rule, its rationale and examples.
- [Review approach](docs/review-approach.md) — review a shared test report and interpret the result.
- [Architecture & rationale](docs/architecture.md) — explore why the review needs particular facts.
- [Tool integration](tool-integration.md) — implement profiles, data packages and review results.

## Repository structure

- [content/](content/) is the authored source of truth.
- [dist/](dist/) contains generated files for tools and integrations.
- [generated/](generated/) contains generated coverage reports.
- [index.md](index.md) is the generated human-readable website page.
- [tool-integration.md](tool-integration.md) is the secondary GitHub Pages page for tool-facing integration guidance.
- [_data/toc.yml](_data/toc.yml) is the generated sidebar navigation tree used by the website layout.
- [schemas/](schemas/) contains JSON Schema contracts for authored content and exports.
- [scripts/](scripts/) contains validation and build tooling.
- [benchmark/](benchmark/README.md) contains paired guideline probes and instructions for scoring review results offline.

Do not edit generated files by hand. Edit [content/](content/) and regenerate outputs.

## Authored content

The guideline source is split by responsibility:

- [content/sccg.yaml](content/sccg.yaml) contains document metadata, source policy, method guidance, ID scheme, and required section names.
- [content/references.yaml](content/references.yaml) contains the reference source registry.
- [content/guidelines/](content/guidelines/) contains one file per guideline category.
- [content/tool_support/](content/tool_support/) contains review profiles, data packages, review-profile diagram layout metadata, deterministic pre-check metadata, and the authoring guidance set.

Guideline entries use the current field names `statement`, `short_rule`, `rationale`, `examples`, and `tool`. The older monolithic `data/guidelines.yaml` source has been removed; [content/](content/) is canonical.

## Generated outputs

Three files are generated into [dist/](dist/):

- `sccg.full.json` is the catalogue: guidelines, review profiles, data packages, pre-checks, and the authoring guidance set. A tool loads this file alone.
- `data_package_payloads.schema.json` is the JSON Schema for what a tool sends in each data package.
- `review_result.schema.json` validates [review results](tool-integration.md#review-results), including pass coverage, assessments and omitted item counts.

Contract 4.0.0 retired the other files `dist/` used to carry. [CHANGELOG.md](CHANGELOG.md) says where each one's content now sits.

Coverage reports are generated into [generated/](generated/):

- `review_profile_coverage.md`
- `data_package_coverage.md`
- `rule_coverage.md`

Tool documentation assets are generated into [assets/generated/review_profile_diagrams/](assets/generated/review_profile_diagrams/):

- one SVG diagram per review profile
- `index.html` for direct browsing of the generated diagrams

These diagram assets are generated from canonical content and are ignored by Git. The GitHub Pages deployment workflow regenerates them before building the published site, so the public tool integration page can link to them without committing generated SVGs.

## Website generation

The human-readable page [index.md](index.md) is generated between these marker blocks:

```text
<!-- BEGIN GENERATED: quick-index -->
<!-- END GENERATED: quick-index -->

<!-- BEGIN GENERATED: guidelines -->
<!-- END GENERATED: guidelines -->
```

Everything outside those markers remains hand-maintained. Generated anchors are stable and ID-based, for example `#cl1` for `CL.1`.

The tool integration page [tool-integration.md](tool-integration.md) keeps hand-maintained introduction text and generated sections for tool assets, review profiles, and pre-checks.

## Commands

Requires Python 3.11+.

```bash
python -m pip install --require-hashes --no-deps -r requirements-dev.txt
python scripts/build_dist.py
python scripts/build_site.py
python scripts/check_coverage.py
python scripts/validate.py
python -m pytest
```

Validation compares the catalogue with the last release tag, so clone with tags. See [CONTRIBUTING.md](CONTRIBUTING.md#versioning) for what that comparison enforces.

For local edits, the usual flow is:

```bash
python scripts/build_dist.py
python scripts/build_site.py
python scripts/check_coverage.py
python scripts/validate.py
```

CI runs the validation, generation and test commands and fails if tracked generated files are not committed. The ignored diagram assets under [assets/generated/review_profile_diagrams/](assets/generated/review_profile_diagrams/) are regenerated as needed and are not tracked.

GitHub Pages is deployed by a dedicated workflow that runs the same generation and validation commands before Jekyll builds the site artifact. This ensures generated diagram assets and tool-facing files are available on the published site even when they are ignored locally.

## Tooling consumers

**New to SCCG? [Start here](docs/start-here.md).** One page shows the smallest useful integration and a complete example. The pages below are reference.

Tools should consume [dist/](dist/) rather than the authored YAML unless they specifically need source-level authoring data. See [tool-integration.md](tool-integration.md), [docs/tool-support.md](docs/tool-support.md), [docs/ai-integration.md](docs/ai-integration.md), [docs/review-profiles.md](docs/review-profiles.md), and [docs/prechecks.md](docs/prechecks.md).

Two versions are published: `schema_version` is the tool-facing contract, and `sccg_version` is the guideline content. The current contract is `6.2.0`; what changed and what a consumer has to do about it is recorded in the [changelog](CHANGELOG.md).

Schema details are summarized in [docs/schema-reference.md](docs/schema-reference.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance.

## License

Licensed under CC BY 4.0.