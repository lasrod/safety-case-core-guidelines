# Shared evidence

Open [shared-evidence.sacm.xmi](shared-evidence.sacm.xmi) in [Assurance Forge](https://github.com/lasrod/assurance-forge/releases/tag/0.8.0). The [review walkthrough](../../review-approach.md) uses this drawing. The [architecture guide](../../architecture.md#two-views-of-the-shared-report) compares it with the [executable fixture](../../../conformance/cases/supported-claims-shared-report.json).

The seven fixture elements retain their identifiers and text. Both goals share J as context. The fixture has GI → SI → E and GO → SO → E/E2. To show goals under strategies in GSN, the drawing adds timing goals TI and TO and uses TI → SI → GI → E and TO → SO → GO → E/E2. This changes adjacency and the inventory of other direct evidence. See [#114](https://github.com/lasrod/safety-case-core-guidelines/issues/114).

Check the nine nodes and nine edges, including both uses of E and J, when [refreshing the drawing](../index.md#refresh-a-drawing).
