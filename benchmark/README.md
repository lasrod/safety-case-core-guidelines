# Guideline regression benchmark

Each of the 46 active guidelines has two small warehouse cart scenarios in
[probes.yaml](probes.yaml). A defect case should elicit a finding under the
target guideline. Its control removes that defect. Other findings are allowed
on either variant. A correct control response says nothing about whether the
whole safety case is sound.

The suite covers all seven review profiles. It samples one applicable profile
per guideline. The structural [conformance fixtures](../conformance/README.md)
separately test pre-checks and packet construction.

## Prepare a run

Install the [development dependencies](../CONTRIBUTING.md#local-validation) and run from the repository root.
Keep reviewer inputs and results outside the checkout.

```bash
work=$(mktemp -d)
python scripts/benchmark.py check
python scripts/benchmark.py export > "$work/inputs.jsonl"
```

Each line gives the catalogue and contract versions, an opaque element ID,
profile ID, element type, selected text and surrounding context. Present the
text and context together to the reviewer. Use the specified profile with
its published passes. Present each case independently. Keep the answer key,
paired case, past scores and scoring report out of the review request.
The element ID is a stable digest of the reviewer-visible case, excluding
version labels. The ID is for matching results, not anonymisation.

A reviewer or external adapter supplies one
[review result](../tool-integration.md#review-results) per line with the exact
element ID, type, profile and SCCG version. If the result includes a
`schema_version`, it must match the selected contract. Use one file per repetition.
For contracts 5 and 6, have the adapter record [package availability](../docs/upgrade-guide.md)
for the data actually supplied. Use `not_implemented` for sources the adapter
lacks. An unmodelled relationship in a text probe does not establish an empty list.
The inputs are text scenarios. A harness that expects a project or a packet
needs an adapter. No command here invokes a provider.

## Score and compare

Suppose the first and second sets of results are in the files below. Identify
the reviewer, settings and repetition in each run label. Keep the original
records and inputs with the report.

```bash
python scripts/benchmark.py score "$work/first.jsonl" --run "reviewer-A config-1 repeat-1" > "$work/first.json"
python scripts/benchmark.py score "$work/second.jsonl" --run "reviewer-A config-2 repeat-1" \
    --baseline "$work/first.json" > "$work/second.json"
```

Use `--dist PATH` before the command to select the matching catalogue and
result schema when scoring an older run. Use the probe revision under which
the run was made. Each report includes both versions, a catalogue digest,
the run label, counts and per-case outcomes. Repeated IDs, unknown IDs,
mismatched profiles and invalid results stop scoring. Missing rows remain
visible as unscored. An empty results file is an error.

| Target assessment in a complete review | Defect | Control |
|---|---|---|
| `finding` | hit | false_alarm |
| `no_finding` | miss | correct_rejection |
| `cannot_judge` or `not_applicable` | unscored | unscored |

### When another guideline is also right

Guidelines overlap, and one defect can fit several. That is fine for a review, so a case can name the others under `also`, each with the reason. A finding under one of them on the defect is a hit, and the report's `accepted` shows which was cited. The same guideline must be judged `no_finding` on the control in the same run. Any other answer there, such as `cannot_judge`, leaves open whether the finding is about the defect, and it does not count.

| Case | Also accepted | Why both fit |
|---|---|---|
| CL.1 | AR.4 | A topic label is also too vague at a leaf |
| CL.3 | AR.1, AR.7, RD.1 | A packed claim carries reasoning and scope, and mixes roles |
| AR.1, LF.1 | AR.2 | A strategy that only asserts or restates the conclusion does not state the inference |
| AR.5, EV.3 | LF.2 | A claim about the wrong thing is also irrelevant to its parent |
| LF.6 | RD.2 | False precision is also false certainty |
| RD.1 | AR.1 | A claim written as context is also content in the wrong element |
| RD.4 | LF.4 | A superlative is also a comparison without comparators |

Where `distinguish_from` already decides which guideline to cite, prefer a clearer case to an alternative. Two findings for two different defects in one text are not an overlap.

An accepted hit does not show that reviewers cite the target itself. RD.1 is the case to watch: when its pair was last revised, both models tried cited AR.1 every time and never RD.1.

### What to run, and what it costs

A claim review has four passes, and usually one of them is scored. `benchmark.py passes` lists the scored
passes of each case. It is for the harness. Do not show it to the reviewer. Run only those, record each other
pass as `failed` with the reason `Not run: not scored`, and score with `--scored-passes-only`. That is 106
requests a round instead of 200, and each request is the same as in a full run. Use full runs to see findings
outside the target.

Keep one case per request. Giving the guidelines once for up to six cases was tried in January 2027 with
Claude Sonnet 5.6, over two rounds. On 72 cases it found the same planted defects but about half as many findings in all
(111 and 119, against 201 and 219), for a saving of about a quarter. The score would not have shown the loss.

### When is a change real?

Without `--scored-passes-only`, an incomplete or unperformed review is unscored even if one pass succeeded.
Check the unscored count before interpreting any change. An increase can
hide lost coverage. A hit measures attribution to the target ID. A person
must still check whether the finding actually identifies the intended defect.

`--baseline` compares one run with one run. Reviewers vary, so a single changed case is a
reason to repeat it, not a result. Score at least three runs of each catalogue, then compare them:

```bash
python scripts/benchmark.py compare --before "$work"/old-*.json --after "$work"/new-*.json
```

| Result | Meaning |
|---|---|
| `regression` or `improvement` | Always right on one side and always wrong on the other, with three or more scorable runs on each |
| `varies` | The rate differs, but not consistently. The report gives both rates. Run more if the case matters |
| `unchanged` | The same rate. Only counted, not listed |
| `unscored`, `unmatched` | Nothing to compare, or the case is not the same on both sides |

Paired comparison requires a matching input ID, target, variant, profile,
pass and list of alternatives. A defect with alternatives also needs the same
control, because its score depends on both. A hit becoming a miss or a correct rejection becoming a false alarm
is a regression. The reverse is an improvement. Changed cases and baseline-only
cases are listed separately, the latter as `baseline_only`, or `before_only` for
repeated runs. A scorable result on only one side cannot establish
a regression. Compare like-for-like reviewer configurations when assessing
a catalogue change. A successful scoring command means the report was produced,
even if it contains regressions.

### Historical attribution

Optionally add `--history PATH/TO/rule_verdicts.csv` to `score` to read a local
0.10.0 attribution table. It needs columns `guideline`, `retired` (True or False)
and `v0100_cited` (hits/runs). Retired rows are skipped. The
`historical_citations_0.10.0` map is keyed by guideline ID, with null for missing
history such as EV.10. These are counts from different probes. They cannot be
used for paired deltas or as human judgements. Keep reports containing private
reference data local.

## Maintain the suite

Use a new scenario rather than copying the catalogue examples visible to
reviewers. Keep the context fixed and vary the selected text. For a structural
defect, use `vary: context` with a fixed `element` instead. For example, EV.1
changes the support path, while EV.10 varies redundant detail at the same
precise citation. A control must be clean under its target. Guidelines that
ask an open question, such as SU.1 and SU.5, find a doubt in any rich scenario, so keep
their controls small and factual. Read the findings on a control before blaming the reviewer.
Run a new or changed pair several times, preferably with two reviewer models.
When adding a guideline, add its pair, check the profile
and pass, and update the coverage test and counts. Run
`python -m pytest -q tests/test_benchmark.py`. Synthetic test responses
exercise scoring only. No live review scores are shipped with the suite.

## Supplemental review cases for EV.7 and EV.8

Use these manual checks alongside the paired probes. They do not change the scored inputs.
Review a GSN Solution citing the braking test results on a controlled page at a stable
location. The record names the owner, approval status and date. Every edit triggers
immediate reassessment of the affected claim unless indicated otherwise.

| Citation and change process | EV.7 | EV.8 |
| --- | --- | --- |
| The link always shows the latest page. Edits overwrite earlier results. | no_finding | finding |
| The citation resolves to the retained snapshot reviewed on the approval date. | no_finding | no_finding |
| The snapshot is retained and cited, but the owner is missing. | finding | no_finding |
| The link follows the latest page. Edits overwrite results and trigger no reassessment. | finding | finding |

For the last case, explain the missing change control under EV.7 and the lost
reviewed content under EV.8. A date may suppress a mechanical pre-check even
when the earlier page is irretrievable. Judge retrieval from the scenario.

## Supplemental review cases for 0.15.0

Run these checks with the normal review packets and instructions. Inspect the
finding text as well as the guideline IDs. Record separate outcomes for each
control. These checks are outside the scored pairs.

| Review | Scenario | Expected judgment |
| --- | --- | --- |
| Claim (#108) | A strategy divides departure, loss of lock and restart among three claims. Use the sibling wording in `siblings-by-strategy`. Review the departure claim. | The sibling covers restart in other words. Report no restart gap here. Repeat with unclear sibling wording and leave the division to strategy review. Assess any independent promise the selected claim makes. |
| Evidence (#107) | A report and a trace support the same claim. Review the trace taken at 20 °C with the report ID in other_evidence_ids. | The trace alone cannot demonstrate the whole temperature range. Avoid calling it the only evidence. |
| Evidence (#105) | A complete citation record gives approval, date, revision and location. The pre-check is clear. No owner is recorded anywhere. | EV.7 finding for missing ownership. Repeat with the owner in linked controls and expect no ownership finding. |
| Claim (#106) | The claim covers −10 to 35 °C. The report lists trial temperatures of 15 to 25 °C without stating a limitation. | One LF.5 finding in sufficiency. No duplicate under RD.3 or SU.1. |
| Claim (#110) | An unqualified robustness claim cites a report whose appendix explicitly excludes heavy rain. | RD.3 alone for the hidden exclusion. No LF.5 or LF.7 finding for that same exclusion. If a distinct plausible challenge was never considered, assess that challenge under SU.1. |
| Claim (#110) | The report records a failed heavy rain trial. The argument cites only the successful dry trials. | LF.7 for the ignored result. A failure is an observation, distinct from excluding rain from testing. |
