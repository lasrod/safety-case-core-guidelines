# Safety Case Core Guidelines

The Safety Case Core Guidelines (SCCG) are rules for writing and reviewing safety cases. Each has an ID to cite, a reason, and a bad and a good example. They are also published as one JSON file that a tool can load.

Read them at https://lasrod.github.io/safety-case-core-guidelines/.

## Find what you need

| You want to | Go to |
| --- | --- |
| Look up a guideline | [Guidelines](index.md) |
| Review a safety case | [Review approach](docs/review-approach.md) |
| **Add SCCG to a tool** | **[Start here](docs/start-here.md)** |
| Build a full integration | [Tool integration](tool-integration.md) |
| Look up a profile, package or field | [Lookup](docs/lookup.md) |
| Test your integration | [Conformance cases](conformance/README.md) |
| Understand why reviews work as they do | [Architecture & rationale](docs/architecture.md) |
| Change the guidelines | [Contributing](CONTRIBUTING.md) |

## For tools

Load `sccg.full.json` from the [latest release](https://github.com/lasrod/safety-case-core-guidelines/releases/latest), or from [dist/](dist/) at a release tag. You do not need the YAML in [content/](content/), which the file is built from.

Pin a release. `schema_version` is the version of the file format, and `sccg_version` is the version of the guidelines. The [changelog](CHANGELOG.md) says what each release asks of a tool.

## License

[CC BY 4.0](LICENSE.md)
