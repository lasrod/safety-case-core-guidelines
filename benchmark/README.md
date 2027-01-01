# Guideline regression benchmark

Use this to see whether a change to the guidelines changes what reviewers find. Each of the 46 guidelines
has two small scenarios in [probes.yaml](probes.yaml): one with a defect, and a control without it. A
reviewer should report the guideline on the first and not on the second. Other findings are allowed on both.

The [conformance fixtures](../conformance/README.md) test tools instead: pre-checks and packets.

## Prepare a run

Install the [development dependencies](../CONTRIBUTING.md#local-validation) and run from the repository root.
Keep inputs and results outside the checkout.

```bash
work=$(mktemp -d)
python scripts/benchmark.py check
python scripts/benchmark.py export > "$work/inputs.jsonl"
```

Each line is one case. Review each on its own, with its text and context together, and with the profile and
passes it names. Do not show the reviewer the answer key, the paired case or earlier scores.

No command here calls an AI. Your own adapter does that, and writes one
[review result](../tool-integration.md#review-results) per line, with the same element ID, type, profile and
SCCG version. Use one file per repetition. Record [package availability](../tool-integration.md#say-what-is-missing)
for what was really sent. The cases are text, so use `not_implemented` for links they do not describe, not `empty`.

### What to run, and what it costs

A claim review has four passes, and usually only one is scored. `benchmark.py passes` lists the scored
passes of each case. Run only those, record the others as `failed` with the reason `Not run: not scored`, and
score with `--scored-passes-only`. That is 106 requests a round instead of 200. Use full runs to see findings
outside the target. The list is for your adapter. Do not show it to the reviewer.

Keep one case per request. When up to six cases shared one (January 2027, Claude Sonnet 5.6, two rounds), the
planted defects were still found, but only about half as many findings in all. The score does not show that loss.

## Score and compare

```bash
python scripts/benchmark.py score "$work/first.jsonl" --run "reviewer-A config-1 repeat-1" > "$work/first.json"
python scripts/benchmark.py score "$work/second.jsonl" --run "reviewer-A config-2 repeat-1" \
    --baseline "$work/first.json" > "$work/second.json"
```

Name the reviewer, settings and repetition in `--run`. To score an older run, use the probes of that revision
and put `--dist PATH` before the command.

| Target assessment in a complete review | Defect | Control |
|---|---|---|
| `finding` | hit | false_alarm |
| `no_finding` | miss | correct_rejection |
| `cannot_judge` or `not_applicable` | unscored | unscored |

Invalid, repeated or unknown rows stop the scoring. Missing rows are unscored. So is an incomplete review. With
`--scored-passes-only`, only the passes that are scored must be complete. Look at the unscored count first, because it can hide lost coverage. A hit only shows that the
right guideline was cited. A person must check that the finding describes the planted defect.

`--history PATH` adds citation counts from a local table of 0.10.0 results, for context only. Keep a report with private
data on your own machine.

### When another guideline is also right

One defect can fit several guidelines. A case can name the others under `also`, with the reason. A finding
under one of them is then a hit, if the same guideline is judged `no_finding` on the control in the same run.
`accepted` in the report shows which was cited.

| Case | Also accepted | Why both fit |
|---|---|---|
| CL.1 | AR.4 | A topic label is also too vague at a leaf |
| CL.3 | AR.1, AR.7, RD.1 | A packed claim carries reasoning and scope, and mixes roles |
| AR.1, LF.1 | AR.2 | A strategy that only asserts or restates the conclusion does not state the inference |
| AR.5, EV.3 | LF.2 | A claim about the wrong thing is also irrelevant to its parent |
| LF.6 | RD.2 | False precision is also false certainty |
| RD.1 | AR.1 | A claim written as context is also content in the wrong element |
| RD.4 | LF.4 | A superlative is also a comparison without comparators |

If `distinguish_from` already decides which to cite, write a clearer case instead. Watch RD.1: when its pair was
last revised, both models tried always cited AR.1 and never RD.1.

### When is a change real?

Reviewers vary, so one changed case is a reason to repeat it, not a result. Score at least three runs of each
catalogue, with the same reviewer and settings, and compare them:

```bash
python scripts/benchmark.py compare --before "$work"/old-*.json --after "$work"/new-*.json
```

| Result | Meaning |
|---|---|
| `regression` or `improvement` | Always right on one side and always wrong on the other, with three or more scorable runs on each |
| `varies` | The rate differs, but not consistently. Run more if the case matters |
| `unchanged` | The same rate. Only counted, not listed |
| `unscored`, `unmatched` | Nothing to compare, or the case is not the same on both sides |

The command succeeds even if the report contains regressions, so read it.

## Maintain the suite

- **Write a new scenario.** Do not copy the catalogue's examples, which reviewers see.
- **Change one thing.** Keep the context fixed and vary the text. For a structural defect, use `vary: context`
  with a fixed `element`.
- **Keep the control clean and small.** Open questions, such as SU.1 and SU.5, find a doubt in any rich scenario.
  Read the findings on a control before you blame the reviewer.
- **Run a new or changed pair several times,** preferably with two models.
- **A new guideline needs a pair.** Update the coverage test and the counts, and run
  `python -m pytest -q tests/test_benchmark.py`.

## Manual checks

These cover distinctions the scored pairs do not. Run them as normal reviews, read the findings and record
each outcome.

**EV.7 or EV.8?** A GSN Solution cites braking test results on a controlled page at a stable location. The record names the owner,
approval status and date, and every edit triggers a reassessment, unless the table says otherwise.

| Citation and change process | EV.7 | EV.8 |
| --- | --- | --- |
| The link always shows the latest page. Edits overwrite earlier results. | no_finding | finding |
| The citation leads to the retained snapshot reviewed on the approval date. | no_finding | no_finding |
| The snapshot is retained and cited, but the owner is missing. | finding | no_finding |
| The link follows the latest page. Edits overwrite results and trigger no reassessment. | finding | finding |

**Other reviews**

| Review | Scenario | Expected judgment |
| --- | --- | --- |
| Claim | A strategy divides departure, loss of lock and restart among three claims, worded as in `siblings-by-strategy`. Review the departure claim. | No restart gap, because the sibling covers it in other words. If the sibling is unclear, leave it to the strategy review. |
| Evidence | A report and a trace support the same claim. Review the trace, taken at 20 °C, with the report in `other_evidence_ids`. | The trace alone cannot show the whole temperature range. It is not called the only evidence. |
| Evidence | The citation gives approval, date, revision and location, and the pre-check is clear. No owner is recorded anywhere. | An EV.7 finding for the owner. None if a linked record names the owner. |
| Claim | The claim covers −10 to 35 °C. The report lists trials at 15 to 25 °C and states no limitation. | One LF.5 finding. No duplicate under RD.3 or SU.1. |
| Claim | An unqualified robustness claim cites a report whose appendix excludes heavy rain. | Only RD.3 for the hidden exclusion. |
| Claim | The report records a failed heavy rain trial. The argument cites only the dry trials. | LF.7 for the ignored result. |
