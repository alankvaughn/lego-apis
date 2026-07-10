# CODEX-TASKS-PHASE2 — Export Contract Hardening

Decision authority: `docs/product/hardening-architecture-review.md` (Q18–Q26).
Same operating rules, do-not-stage list, canonical commands, rollback model, and
RULINGS format as `CODEX-TASKS-PHASE1.md` — read that file first; only differences are
stated here. Phase 1's Q1/Q4 ruling principles apply: verbatim mandated content controls
over derived checks, and gates measure added source, not specification prose.

> **Pre-execution amendments (owner + architect, 2026-07-03):** the secret grep gate is
> scoped to JSON payloads (the original whole-directory form matched mandated README
> prose), and Task 2's socket guard is specified as an autouse function-scoped fixture
> (a session-scoped fixture cannot inspect per-test markers). Task 0 commits this
> amended spec so the branch carries the text it was executed against.

## Task 0 — Commit this amended spec

Allowlist: `CODEX-TASKS-PHASE2.md`

Commit the pre-amended file exactly as found in the working tree.

Commit: `docs: amend phase 2 spec (grep gate scope, socket guard mechanism)`

## Purpose

Prove the mosaic snapshot export contract from committed, synthetic, offline inputs:
file fixture, golden outputs, byte-identical reproducibility, complete verify-failure
coverage, and a repo-wide no-network guarantee.

## Non-goals

Schema changes (v2 is a separate gated effort); touching the provider report script;
modifying the existing inline-fixture tests (they are retained as-is, review Q21);
temp-dir atomicity machinery (rejected, review Q25).

## Preconditions

Phase 1 merged to `main`; tag `pre-phase-2`; environment acceptance re-run (Phase 1
contract); all Phase 1 gates green at start.

Branch: `git switch -c phase-2-export-contract pre-phase-2`

---

## Task 1 — Committed synthetic fixture + provenance README

Allowlist: `fixtures/unit-color-availability/synthetic_report_v1.json`,
`fixtures/unit-color-availability/README.md`

Construct (do not copy from `data/`) a `unit_color_availability` report with
`fetched_at` `"2026-06-24T04:28:14+00:00"` and rows covering, at minimum (review Q19):

1. available opaque (e.g. Rebrickable name `Black`);
2. available transparent (`Trans-Clear`);
3. available special (`Metallic Silver`);
4. unavailable catalog color: `availability` `"NOT_AVAILABLE"`, `pab_available` false,
   blank PaB price/currency fields — must be EXCLUDED from export output;
5. a row with `element_ids` of length 3 and `available_element_ids` a strict subset;
6. a row with ≥2 `source_part_nums`;
7. distinct `price`/`currency` values across available rows;
8. rows from a second unit family (`cheese_slope_1x1`) placed BEFORE
   `round_plate_1x1` rows in the input array (proves ordering policy reorders);
9. one row where `rebrickable_color_name` == `lego_color_name`, one where they differ.

Field names and shapes must match the inline fixture in
`tests/test_export_mosaic_snapshot.py` exactly. All values invented; RGB values valid
6-hex; element IDs plausible-format but fictitious.

README content: synthetic status (no provider data copied), source schema name, creation
date 2026-07-03, note that PaB image/option fields are intentionally omitted, and the
sentence: "This file contains no credentials, tokens, or personal data; all values are
invented."

Commit: `test: add synthetic unit-color-availability fixture`

## Task 2 — Repo-wide no-network test guard

Allowlist: `tests/conftest.py` (new file)

Autouse **function-scoped** fixture that monkeypatches `socket.socket.connect` and
`socket.create_connection` to raise `RuntimeError("network access blocked in tests")`,
using pytest's `monkeypatch` fixture (automatic per-test restoration). Exemption
mechanism: the fixture takes `request` and returns without patching when
`request.node.get_closest_marker("allow_network")` is present. Register the marker via
`pytest_configure`. No current test uses the marker.

Commit: `test: block network access in the test suite by default`

Acceptance: full suite passes; a scratch test (not committed) making an HTTP call fails
with the RuntimeError.

## Task 3 — `--exported-at` CLI flag

Allowlist: `scripts/export_mosaic_snapshot.py`, `tests/test_export_mosaic_snapshot.py`
(append-only: add new test, change nothing existing)

Add optional `--exported-at <value>` to `main()`; validate it parses as an ISO-8601
timestamp WITH timezone (`datetime.fromisoformat`, reject naive values via
`parser.error`); pass through to `export_snapshot`. Default behavior unchanged.

New test: CLI-level or function-level check that a pinned value lands verbatim in the
manifest and a naive timestamp is rejected.

Commit: `feat: add --exported-at for reproducible snapshot exports`

## Task 4 — File-fixture integration tests: golden outputs + full verify matrix

Allowlist: `tests/test_export_snapshot_fixture.py` (new),
`fixtures/unit-color-availability/expected_unit_palettes.csv` (new)

1. **Golden export**: export from the Task 1 fixture with pinned
   `exported_at="2026-07-03T00:00:00+00:00"`; assert the produced CSV is byte-identical
   to the committed `expected_unit_palettes.csv` (generate that file once from the
   fixture during this task, review its content manually against review Q19
   expectations — exclusion of row 4, ordering, blank-when-equal rebrickable name —
   then commit it).
2. **Byte-identical double export** (review Q22): two exports, same source path, same
   pinned timestamp → `manifest.json` and CSV byte-identical; two exports with different
   pinned timestamps → identical except the `exported_at` manifest field.
3. **Verify-failure matrix** (review Q23) — each case a separate test, built by
   exporting to `tmp_path` then corrupting: missing CSV; missing manifest; manifest
   without the `files` record; file-record `rows` mismatch; `exported_row_count`
   mismatch; `provider_ids` length mismatch; malformed manifest JSON; manifest
   `schema_version` 2.
   (CSV tamper/checksum already covered by the existing test — do not duplicate.)
4. Do NOT add an extra-files rejection test — extras are explicitly allowed
   (review Q24).

Commit: `test: fixture-driven golden export and verify-failure coverage`

## Task 5 — Final gate sweep

As Phase 1 Task 6. Additionally:

```
git diff pre-phase-2 --stat -- tests/test_export_mosaic_snapshot.py
```

must show additions only (no deletions/modifications of existing tests beyond the
appended Task 3 test).

## Grep gates (empty at phase end)

```
git diff pre-phase-2 --name-only | grep -E "^(data|outputs|secrets|docs/research)/"
git diff --unified=0 pre-phase-2 -- '*.py' '*.json' '*.csv' | grep '^+' | grep -n "alanvaughn"   # amended per PHASE2 RULINGS Q1: added source lines only
grep -rn "requests\.|httpx\.|urllib" tests/
grep -rin "api[_-]?key\|token\|secret\|bearer" fixtures/ --include='*.json' --include='*.csv'
```

## Stop-and-ask conditions

Phase 1 additions plus: golden CSV disagrees with your reading of the ordering/finish
policy (do NOT adjust the fixture to make the test pass — the discrepancy is the
finding); any need to modify an existing test; socket guard breaks an existing test
(means a hidden network dependency existed — that is a finding, not a fix-in-place).
