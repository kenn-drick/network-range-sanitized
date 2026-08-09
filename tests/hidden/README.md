# tests/hidden/

Drop staff-issued fixture files here:
- `holdout-fixtures.json` — the 5 holdout policy assertions (same schema as
  `tests/cases/public-fixtures.json`), activates `test_holdout_policy.py`
  automatically.

Nothing in this directory is committed by default (it's empty in this
scaffold) — populate it from your authenticated stage room when the
assessor issues the holdout set, and re-run `make test`.
