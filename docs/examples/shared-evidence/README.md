# Shared evidence

Open [shared-evidence.sacm.xmi](shared-evidence.sacm.xmi) in [Assurance Forge](https://github.com/lasrod/assurance-forge/releases/tag/0.8.0). Use the [GSN companion](../../../conformance/cases/supported-claims-shared-report-gsn.json) to check the [walkthrough](../../review-approach.md). Use the [structural graph](../../../conformance/cases/supported-claims-shared-report.json) to test traversal through intermediate elements.

| Select | GSN companion | Structural graph |
| --- | --- | --- |
| E | GI and GO cite E directly. Both routes have `via: ["E"]`. | SI and SO cite E. The nearest claims are GI via SI and GO via SO. |
| GO | E and E2 support GO directly. | GO reaches both through SO. Its other direct evidence list for E is empty. |
| J | E has origins GI and GO. E2 has origin GO. | The same origins survive the intervening strategies. |

The drawing places SI and SO above the latency claims, between TI and GI and between TO and GO. Moving them below the claims changes the immediate users of E. [Why the distinction matters](../../architecture.md#why-three-views-of-support).

When [refreshing the drawing](../index.md#refresh-a-drawing), check all nine nodes and nine links. The tests compare the companion with the editable file, including both uses of E and J.
