# Retrieval evaluation

Public, synthetic fixtures and the protocol for evaluating experimental guideline retrieval. Nothing here is ever ingested into the searchable corpus.

- [PROTOCOL.md](PROTOCOL.md) is the frozen protocol: arms, splits, metrics, budgets, scoring, and promotion criteria.
- [cases/retrieval/](cases/retrieval/) holds retrieval cases, one per JSONL line, scored without a reviewing model.
- [cases/review/](cases/review/) holds review cases, one per JSON file. Only a case's `input` reaches a reviewing model; its `labels` stay with the scorer.
- `dev` files may be used to tune; `test` files are reserved for the frozen comparison.

Every case conforms to [schemas/retrieval_eval_case.schema.json](../../schemas/retrieval_eval_case.schema.json), and `python scripts/validate.py` checks the cases against the catalogue: profiles, passes, and guideline ids must exist, review-mode expectations must be inside the declared scope, and review-case packages must use published field names.

The labels are drafted by their author and are `unadjudicated` unless a case names an independent adjudicator. Unadjudicated cases support development and regression testing, not a promotion decision.

How to run the evaluations is in [docs/retrieval.md](../../docs/retrieval.md#evaluation).
