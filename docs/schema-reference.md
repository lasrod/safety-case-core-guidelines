# Schema Reference

The schemas in [schemas/](../schemas/) validate authored content and the generated catalogue.

- [schemas/sccg.schema.json](../schemas/sccg.schema.json) validates [content/sccg.yaml](../content/sccg.yaml).
- [schemas/references.schema.json](../schemas/references.schema.json) validates [content/references.yaml](../content/references.yaml).
- [schemas/guideline_category.schema.json](../schemas/guideline_category.schema.json) validates each file in [content/guidelines/](../content/guidelines/).
- [schemas/review_profiles.schema.json](../schemas/review_profiles.schema.json) validates [content/tool_support/review_profiles.yaml](../content/tool_support/review_profiles.yaml).
- [schemas/data_packages.schema.json](../schemas/data_packages.schema.json) validates [content/tool_support/data_packages.yaml](../content/tool_support/data_packages.yaml).
- [schemas/data_package_diagram_layout.schema.json](../schemas/data_package_diagram_layout.schema.json) validates [content/tool_support/data_package_diagram_layout.yaml](../content/tool_support/data_package_diagram_layout.yaml).
- [schemas/prechecks.schema.json](../schemas/prechecks.schema.json) validates [content/tool_support/prechecks.yaml](../content/tool_support/prechecks.yaml).
- [schemas/authoring_guidance.schema.json](../schemas/authoring_guidance.schema.json) validates [content/tool_support/authoring_guidance.yaml](../content/tool_support/authoring_guidance.yaml).
- [schemas/sccg.full.schema.json](../schemas/sccg.full.schema.json) validates the whole catalogue, [dist/sccg.full.json](../dist/sccg.full.json). It reuses the schemas above section by section through relative `$ref`s, so a tool validating the catalogue has to load the schemas in this folder by file name.

The build also generates two schemas for tools.

- [data_package_payloads.schema.json](../dist/data_package_payloads.schema.json) validates the contents of a package against its definition under `definitions/<package id>`.
- [review_result.schema.json](../dist/review_result.schema.json) validates one review result against the catalogue version, profile and passes. See [Review results](../tool-integration.md#review-results) for package availability and blocked judgments.

JSON Schema validates local structure. [scripts/validate.py](../scripts/validate.py) performs cross-file checks that schemas cannot express reliably, including duplicate IDs, guideline category consistency, reference integrity, review profile references, pre-check references, legacy field rejection, and generated-output freshness.

It also enforces the contract rules a consuming tool relies on: one profile per selectable element, one selected-element package per profile matching its element role, guideline `applicable_elements` drawn only from the published element vocabulary, one selected-element package per pre-check, `when_absent` entries confined to their profile's required data and guidelines, `review_passes` that list every guideline of their profile exactly once, `distinguish_from` entries that name another active guideline, retired ids that are never reused and are replaced by active guidelines, a meaning for every data package field, a review pass instruction whose only placeholder is `{question}`, a `dist/` holding only the published files, an authoring guidance set covering every category, and `expected` marker lists that match their own guideline's good example.

## Versions

Two version numbers are published, and they answer different questions.

- `schema_version` is the version of the published contract: the files under [dist/](../dist/), the catalogue's top-level keys, and their field names. A major change means a consumer may need to change code. It appears in each authored YAML file and at the root of all three files in `dist/`.
- `sccg_version` in [content/sccg.yaml](../content/sccg.yaml) is the version of the guideline content, and moves whenever guidelines, examples, profiles, or checks change.

The current contract is `5.0.0`. What changed in each major, and what a consumer has to do about it, is recorded in the versioning section of [tool-integration.md](../tool-integration.md).
