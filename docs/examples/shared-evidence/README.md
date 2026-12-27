# Shared evidence

Open [shared-evidence.sacm.xmi](shared-evidence.sacm.xmi) in [Assurance Forge](https://github.com/lasrod/assurance-forge/releases/tag/0.8.0). The [review walkthrough](../../review-approach.md) uses this drawing. The [architecture guide](../../architecture.md#two-views-of-the-shared-report) compares it with the [executable fixture](../../../conformance/cases/supported-claims-shared-report.json).

The seven fixture elements retain their identifiers and text. Both goals share J as context. The fixture has GI → SI → E and GO → SO → E/E2. To show goals under strategies in GSN, the drawing adds timing goals TI and TO and uses TI → SI → GI → E and TO → SO → GO → E/E2. This changes adjacency and the inventory of other direct evidence. See [#114](https://github.com/lasrod/safety-case-core-guidelines/issues/114).

To refresh the [SVG](../../../assets/illustrations/shared-evidence.svg), open the whole case in Assurance Forge (web 0.8.0 for this export). Check the nine nodes and nine edges, including both uses of E and J. Choose **File → Export → Diagram as SVG**, one file, light appearance. Replace the SVG and check both pages at desktop and mobile widths. Keep the fixture as the authority for conformance expectations.
