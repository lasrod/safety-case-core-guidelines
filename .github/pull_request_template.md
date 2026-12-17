<!--
Keep this short. A reviewer should be able to tell what changed and why
without reading the diff first.
-->

## What and why

<!-- What this changes, and the problem it solves. Link the issue. -->

**Kind of change:** editorial / tooling / content correction / behaviour change / breaking contract change

## Effect on reviews

<!--
Which guideline, profile, pass, data package or pre-check ids change, and how a
review using them now behaves differently. Say "none" for a tooling-only
change. For a behaviour change, give a before-and-after example and say which
earlier reviews may warrant reassessment.
-->

## Verification

<!-- What you ran, and what it said. -->

- [ ] `python scripts/validate.py` and `python -m pytest` pass, and generated files are committed
- [ ] New or changed behaviour has a test, or the PR states the invariant a refactor keeps
- [ ] If the catalogue changed, `sccg_version` was raised and the `tool-integration.md` changelog entry names every changed id with what a consumer has to do (`python scripts/release_diff.py`; CI shows it on the run's summary)
- [ ] If a published schema changed, `schema_version` was raised and there is a contract changelog entry
- [ ] For a `review` change: review results on the baseline cases, before and after
- [ ] No guideline id was renumbered or reused; a removed guideline is retired with its replacement
