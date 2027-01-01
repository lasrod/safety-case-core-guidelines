# Contributing

Thank you for contributing to the Safety Case Core Guidelines.

## Where to make changes

Edit the sources in [content/](content/). Everything else that depends on them is rebuilt.

| To change | Edit |
| --- | --- |
| Guideline text, examples, review prompts, tool metadata | [content/guidelines/](content/guidelines/) |
| Review profiles, data packages, pre-checks, authoring guidance | [content/tool_support/](content/tool_support/) |
| Reference sources | [content/references.yaml](content/references.yaml) |
| Document metadata, ID scheme, retired guidelines | [content/sccg.yaml](content/sccg.yaml) |
| How to use something in a tool | [tool-integration.md](tool-integration.md), by hand. Leave field definitions to the lookup. |
| Captions in the profile diagrams | [scripts/profile_diagrams.py](scripts/profile_diagrams.py) |
| Layout of the lookup page | [templates/lookup.md.j2](templates/lookup.md.j2) |

Do not edit these by hand: [dist/](dist/), [generated/](generated/), [docs/lookup.md](docs/lookup.md), [_data/toc.yml](_data/toc.yml), [assets/profiles/](assets/profiles/), and the parts of [index.md](index.md) between `BEGIN GENERATED` and `END GENERATED`.

## Local validation

You need Python 3.11 or later and a clone with its tags (`git fetch --tags`).

```bash
python -m pip install --require-hashes --no-deps -r requirements-dev.txt
python scripts/build_dist.py
python scripts/build_site.py
python scripts/check_coverage.py
python scripts/validate.py
python -m pytest
```

Commit the rebuilt files with your change. Building again must give no difference. The pull request form has a checklist.

Add a test with each new validation rule, and a test that would have caught the defect with each fix.

Dependencies are pinned with hashes. To change one, edit [requirements.in](requirements.in) or [requirements-dev.in](requirements-dev.in), and run the `uv pip compile` commands at the top of `requirements.in`.

## Writing a guideline

State a pattern a reviewer can find in the argument, not a quality to judge. Anyone can apply "use no promotional language". Nobody can apply "use context deliberately" without more instruction. AI reviewers also cite patterns more reliably than qualities.

- **Name what a reviewer can point at:** a word, a missing element, an element doing another's job, a result left unanswered.
- **Ask one review question.** The positive and negative form of an instruction are one guideline.
- **If it must be a judgement,** say what the reviewer judges, and from what.
- **Make the bad example checkable from the example alone.**
- **Check the neighbours first.** If an existing guideline could be cited for the same defect, improve that one, or add `distinguish_from` to both.

### Fields

Required: `id`, `category`, `title`, `statement`, `short_rule`, `rationale`, `review_prompts`, `examples` (`bad`, `problem` and `good`) and `references`.

- **`short_rule`** is the guideline as one instruction, under 140 characters. Tools quote it word for word, so keep it faithful to `statement`.
- **`distinguish_from`** names a guideline that reviewers confuse with this one, and says when to cite each: "Cite CL.5 when one evaluative word is left unbounded. Cite CL.4 when the subject or property could be read as different things." Add it for confusion seen in practice, normally on both sides.
- **`references`** use a `source_id` from [content/references.yaml](content/references.yaml). Paraphrase and cite. Do not copy protected text. Use `display_name` only when the guideline needs a more specific label than the source has.

### Examples are tests

Tools test their checks against `examples.bad` and `examples.good`. Do not reword one to improve its prose. Change it when the meaning changes or the example is wrong, and say so in the pull request.

### Markers, thresholds and repairs

These optional `tool` fields keep tools from inventing their own rules.

- **`markers`** are words that signal the defect (`candidate`), cancel it (`suppress`) or should be there (`expected`). Terms are lower-case English. `localized_terms` adds another language: cover every marker of a pre-check at once, with a fixture. Check markers against the guideline's own examples.
- **`thresholds`** are numbers that a check really needs. Say in `note` what the number means.
- **`repair`** is the repair the guideline prescribes.

Publish markers only where the words really decide. A published list becomes the rule that tools enforce. Say in `suggested_checks` how the markers combine.

### IDs

IDs never change and are never reused. A new guideline takes the next unused number in its category.

To retire one, move it to `retired_guidelines` in [content/sccg.yaml](content/sccg.yaml), with its title, the version, what replaces it and which guideline to cite for what. This is a contract change.

## Profiles, packages and pre-checks

Validation explains what it rejects. These are the rules to know before you design something:

- Each element type that can be selected has one profile, and each profile has one selected-element package.
- Every active guideline is in at least one profile. A guideline's `applicable_elements` are exactly the elements of the profiles that apply it, so change both together.
- `review_passes` list every guideline of the profile once.
- A pre-check's `fires_when` is its definition. A check that answers another question needs another id.
- Use `when_absent` only if the missing package leaves guidelines with nothing to judge.
- Each package field needs an entry in `field_meanings` and in `field_types`.
- Every category is represented in the authoring guidance.
- Use GSN and CAE names for elements. Types that cannot be reviewed have no `element_role`. Do not add names internal to a tool or file format.

A change to a pre-check or a package can change the [conformance fixtures](conformance/README.md). Update them in the same pull request and name them in the changelog. A new pre-check needs a positive, a negative, a boundary and an ambiguous case. If the catalogue does not decide a case, mark it `ambiguous` and give the reason. After you change [conformance/generate.py](conformance/generate.py), run it and commit the result.

## Writing documentation

Write for someone who starts today. Explain each thing in one place and link to it.

- [Review approach](docs/review-approach.md) says what a reviewer does.
- [Architecture](docs/architecture.md) answers one concrete question per section: the decision, the alternative and its consequence, with the issue and a fixture.

If you change an illustration, change its editable case too. Follow the [export instructions](docs/examples/index.md), and look at the page at desktop and phone width.

## Versioning

| Version | Covers | Major | Minor | Patch |
| --- | --- | --- | --- | --- |
| `schema_version` | The files in `dist/`, their keys and field names | A consumer may need to change code | Only adds keys or fields | A schema now enforces a rule that was already documented |
| `sccg_version` | Guidelines, examples, profiles, checks and the texts tools send | | The meaning changes | Wording only |

- Change `schema_version` in every schema and every authored file at once.
- For a patch of a schema, say in the changelog which results it now rejects.
- Do not change the shape of a field in a minor version. Add a new field beside it.
- Record every change in [CHANGELOG.md](CHANGELOG.md), with what a tool has to do. It is the only upgrade instruction a tool gets. Remove entries that no longer help anyone upgrade: each release tag keeps its own copy.

### Before adding a field or a package

Every addition costs each integrator an upgrade, and may be sent to a reviewer. Show all of these in the issue or pull request:

1. **It changes a judgment.** Without it, a reviewer would conclude something wrong, or two tools would send different packets for the same argument.
2. **Nothing existing carries it.** A field, the element's text or a clearer sentence would not do.
3. **A tool has the data.** Name one. If only one tool needs it, it stays that tool's own field, unless a reviewer must be told how to read it.
4. **It is safe in a minor version.** It is optional, and no existing field changes meaning or values.
5. **It has a conformance case,** with the expected packet written by hand.

Prefer the simpler rule, even if it loses a rare distinction, and record what is lost. Group small rulings into one release.

### What validation enforces

A finding names the version it used, so two different catalogues must never have the same one. Validation compares with the nearest release tag:

- If anything in the catalogue except the versions changed, `sccg_version` is higher, and the changelog has an entry that starts ``Changes in content `<new version>`, from `<released version>` `` and names every changed id, or the key of a section without ids.
- If `schema_version` changed, there is also an entry that starts ``Changes in contract `<new version>` ``.
- If a published schema changed or was removed, `schema_version` is higher.
- No version goes backwards, and no guideline id disappears without being retired. Ids of profiles, packages and checks stay within a `schema_version` major.

`python scripts/release_diff.py` lists what changed and who it affects: `tool` (code may need a change), `review` (a reviewer gets different text) or `reference` (documentation only).

Use `--release-ref <tag>` to compare with another release. In a checkout without tags, run `validate.py --no-release-check`.

### Making a release

1. Merge the version bump and its changelog entries to `main`.
2. For changes marked `review`, compare review results with the last release. See [when a change is real](benchmark/README.md#when-is-a-change-real).
3. Run `python scripts/release.py check`.
4. Tag the merge commit with the bare version and push the tag: `git tag -a 0.12.0 -m "0.12.0"`.
5. The [Release workflow](.github/workflows/release.yml) rebuilds and tests everything and makes a draft release. Read it and publish it.

Before publishing, you can delete the draft and push the tag again. After publishing, a release never changes. Correct a faulty one with a new release.

## License

By contributing to this repository, you agree that your contribution will be released under the same license as this project.
