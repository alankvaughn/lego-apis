# CODEX-TASKS-SCHEMA-V3 — Dataset Schema v3, Part A Only (`sources = ["pab"]`)

Decision authority: `docs/product/spec-colors-inventory-integration.md` (**APPROVED**
owner 2026-07-07), §3 (Part A — dataset schema v3) and §5 step 4, under
`docs/product/hardening-architecture-review.md` and
`docs/product/spec-dataset-export-interface-v2.md`. This spec is the approval vehicle for
touching `scripts/export_mosaic_snapshot.py` / `tests/test_export_mosaic_snapshot.py`
(CLAUDE.md dataset-contract rule) for exactly the changes it defines in §3. Operating
rules, do-not-stage list, canonical commands, rollback, and RULINGS format
(`CODEX-TASKS-SCHEMA-V3-RULINGS.md`): as `docs/archive/codex-tasks/CODEX-TASKS-PHASE1.md`.
Phase 1 Q1/Q4 and Phase 2 Q1 standing principles apply.

Step-4 gate ("one full promoted v2 cycle") is satisfied: `DECISIONS.md` 2026-07-09 records
the first complete v2 promotion to mosaic-studio. Step 5 (activating the `bricklink`
source) stays blocked on OPEN-1/OPEN-2 and is explicitly out of scope here — this file
ships schema v3 with `sources = ["pab"]` only, so the emitted row set is identical to v2's
(spec §3.1: "the schema expands before the data does, deliberately").

## Purpose

Add dataset schema v3 to the existing v1/v2 exporter as a third additive, version-dispatched
path: `unit_palettes.csv` gains `buyable_sources` and narrows `price_cents`/`currency`
semantics; a new `color_source_availability.csv` file is emitted (populated from the `pab`
source only); `color_id_crosswalk.csv` — already shipping as an advisory v2 sibling since
the crosswalk-exporter track — becomes a canonical v3 bundle file; the manifest gains
`sources`, `source_fetched_at`, and `availability_policy_version: 2`. `--verify` and
`--diff-against` extend to cover the new file and the `sources_changed` bucket.

## Non-goals

Any `bricklink` availability data path or rows (OPEN-1/OPEN-2 unruled — schema only, no
data); any change to OPEN-3 (inventory condition aggregation — Part B, not this file);
edits to the v1 or v2 export/verify/diff functions or their golden tests (additive
discipline — new `_v3` functions and a new dispatch branch only); edits to
`scripts/export_color_crosswalk.py` (Task 2 reads its output, does not regenerate its
logic); any live provider call (never — synthetic fixtures only); any Mosaic Studio Part B
work (separate repo, separate track).

## Preconditions

1. `main` green (pytest, ruff, mypy, bandit, offline pre-commit) at the branch point,
   including the merged wanted-list guardrails MVP (`DECISIONS.md` 2026-07-11).
2. Spec approved 2026-07-07; step-4 gate satisfied 2026-07-09 (both recorded in
   `DECISIONS.md`).
3. Owner tag `pre-schema-v3` on the commit this work branches from.

Branch: `git switch -c schema-v3 pre-schema-v3`

## Global do-not-stage list

As Phase 1. `git add <file>...` with explicit paths only; never `-A`, `-u`, or `.`. No new
dependency: stdlib + existing clients only, so no `uv.lock`/`pyproject.toml` change is
expected; if one seems required, stop and file a RULINGS question.

---

## Task 0 — Commit this task file

Allowlist: `CODEX-TASKS-SCHEMA-V3.md`

Commit exactly as found in the working tree (the DECISIONS.md track-selection entry is
committed separately by the owner before handoff, same pattern as prior tracks).

Commit: `docs: add schema v3 execution plan`

## Task 1 — v3 palette export (pure builders)

Allowlist: `scripts/export_mosaic_snapshot.py`

1. Add `export_rows_v3(report, ...) -> tuple[list[dict], list[dict], int]` beside
   `export_rows_v2`, reusing its row-classification helpers unchanged. With only `pab`
   tracked, a color is buyable iff the existing v2 predicate passes (`pab_available and
   availability=="AVAILABLE"`) — the row set is identical to v2's by construction.
2. `unit_palettes.csv` v3 columns = v2 columns + `buyable_sources` (always `"pab"` in this
   slice — the `;`-joined format is defined now so `sources=["pab","bricklink"]` is a pure
   data change later, not a schema change). `price_cents`/`currency` semantics unchanged in
   this slice (pab is always in `buyable_sources` when the row exists).
3. `unit_color_elements.csv` v3: unchanged schema and coverage from v2 (spec §3.2.2 — the
   "pab-only colors have zero element rows" rule is a no-op until `bricklink` exists).
4. Do not modify `export_rows` or `export_rows_v2`.

Commit: `feat: add schema v3 palette and elements export`

## Task 2 — `color_source_availability.csv` (NEW file)

Allowlist: `scripts/export_mosaic_snapshot.py`

1. Add `build_source_availability_rows(report, ...) -> list[dict]`: one row per palette
   color for the `pab` source (spec §3.2.3 columns: `unit_type`, `rebrickable_color_id`,
   `color_name`, `source`, `available`, `price_cents`, `currency`, `region`,
   `observed_at`). `available` is the same predicate as Task 1; `region` is the fixed
   `"en-us"`; `observed_at` = the source report's `fetched_at`.
2. Invariant to enforce in code (not just tests): every palette row has ≥ 1 row here with
   `available == true`; every row here resolves to a palette row.
3. Sort per spec §3.2.6: unit order, `color_name` casefold, `rebrickable_color_id`, fixed
   source order (`pab` before `bricklink` — trivial with one source now, but lock the
   comparator in so a later `bricklink` addition doesn't need a resort rule change).
4. Reuse `write_csv_v2`'s CRLF/UTF-8/trailing-newline discipline; add the new file name as
   a module-level constant beside `CSV_NAME`/`ELEMENTS_CSV_NAME`.

Commit: `feat: add color source availability export`

## Task 3 — Crosswalk promotion to canonical v3 file

Allowlist: `scripts/export_mosaic_snapshot.py`

1. `export_snapshot_v3` copies the existing `color_id_crosswalk.csv` (produced by
   `scripts/export_color_crosswalk.py`, unchanged) from its configured source path into the
   v3 bundle directory as a canonical file — do not regenerate its rows here; import and
   call, or read-and-copy the bytes verbatim (whichever keeps this file free of a
   dependency on `export_color_crosswalk.py`'s internals — prefer reading the already-
   exported CSV file by path, matching how the crosswalk already ships as an "advisory
   sibling" today).
2. New CLI flag `--crosswalk-source` (default:
   `outputs/mosaic-dataset-v2/color_id_crosswalk.csv`, the existing sibling location) so
   the v3 export can pick up the already-generated file without re-running the Rebrickable
   fetch.
3. Fail closed if the crosswalk file is missing or its checksum can't be computed — v3
   requires it as a canonical file, unlike v2's optional-sibling treatment.

Commit: `feat: promote color id crosswalk to canonical v3 file`

## Task 4 — v3 manifest, `--verify`, `--diff-against`

Allowlist: `scripts/export_mosaic_snapshot.py`

1. `build_manifest_v3`: `schema_version: 3`; `sources: ["pab"]`; `source_fetched_at:
   {"pab": <report fetched_at>}` (replaces `provider_fetched_at`, per spec §3.2.5 — v3 does
   not carry the v2 single-source field); `availability_policy` prose updated per spec;
   `availability_policy_version: 2`; `ordering_policy_version: 3`; `files` covering all four
   CSVs with `{sha256, rows}`.
2. `verify_bundle_v3`: all v2 checks (adapted to the four-file set) plus — `buyable_sources`
   non-empty and members of manifest `sources`; every palette row has ≥ 1
   `color_source_availability` row with `available == true`; crosswalk file checksum/row
   count matches the manifest. Wire into `verify_bundle_by_schema`'s existing
   schema-version dispatch (do not change its v1/v2 branches).
3. `build_diff_summary` gains a `sources_changed` bucket (spec §3.3): one record per
   palette key present in both bundles whose `buyable_sources` string differs, with
   `before`/`after`. Existing buckets and sort order unchanged; only compute this bucket
   when both bundles are schema v3 (v2-vs-v2 diffing keeps working exactly as today).
4. `main()`: extend `--schema-version` to `choices=(1, 2, 3)`; `--diff-against` becomes
   valid for schema 2 or 3 (update the existing `parser.error` guard rather than
   duplicating it); output dir pattern `outputs/mosaic-dataset-v3/`
   (`DEFAULT_OUTPUT_DIR_V3` beside the existing constants).

Commit: `feat: dispatch schema v3 for export, verify, and diff`

## Task 5 — Fixtures and tests

Allowlist: `fixtures/unit-color-availability-v3/README.md`,
`fixtures/unit-color-availability-v3/*` (synthetic source report + expected v3 CSVs/manifest,
named following the existing `fixtures/unit-color-availability-v2/` convention),
`tests/test_export_mosaic_snapshot_v3.py`

1. Reuse (do not copy-diverge) the v2 fixture's underlying source report where the row
   shapes are unchanged; add a fixture-local `color_id_crosswalk.csv` input for Task 3.
2. Golden tests: v3 `unit_palettes.csv`, `unit_color_elements.csv`,
   `color_source_availability.csv`, and `manifest.json` match expected files byte-for-byte
   (CRLF included) given the fixture inputs.
3. **v1/v2 identity check**: with `sources=["pab"]` only, the v3 palette/element row sets
   must be identical in content to the v2 export from the same source report (spec §3.1's
   "row set is identical to v2's" claim, enforced as a test, not just documentation).
4. `--verify` failure cases: missing `color_source_availability.csv`; a palette row with no
   `available==true` availability row; a crosswalk checksum mismatch; unsupported
   `schema_version`.
5. `--diff-against` test: two v3 bundles with a changed `buyable_sources` value produce the
   expected `sources_changed` record; two v3 bundles with no source changes produce an
   empty bucket; a v2-vs-v2 diff (unrelated to this task) still passes unchanged.
6. Determinism: two runs of the v3 export over the same fixture produce identical bytes.

Commit: `test: schema v3 golden, identity, verify, and diff coverage`

## Task 6 — Runbook section

Allowlist: `docs/product/mosaic-snapshot-runbook.md`

Add a "Schema v3 export and promotion" section after the existing v2 section, same style
and **UNVERIFIED** live-status checkbox pattern:

1. Confirm a current `color_id_crosswalk.csv` exists at the sibling path (regenerate per
   the existing "Crosswalk refresh" section if stale).
2. `uv run python scripts/export_mosaic_snapshot.py --schema-version 3 ...`.
3. `--verify` the v3 bundle; `--diff-against` the previous v3 bundle once one exists (first
   cycle has nothing to diff against, same as the v2 runbook's first-cycle note).
4. Promotion into `mosaic-studio/data/` stays a separate, owner-run step — this runbook
   section only covers producing and verifying the bundle in this repo; consumer wiring for
   `color_source_availability.csv`/`buyable_sources` is out of scope until mosaic-studio
   specs it (this is the "schema before consumer" sequencing point, same shape as the v2
   promotion history).

Commit: `docs: add schema v3 export and promotion runbook section`

## Closeout

Canonical gates as Phase 1 (pytest, ruff check, ruff format --check, mypy, bandit, offline
pre-commit with pip-audit network-optional), plus:

```bash
git diff pre-schema-v3 --name-only | grep -E "^(data|outputs|secrets|docs/research)/" | grep -vE "^(data|secrets)/README\.md$"   # must be empty
git diff pre-schema-v3 -- tests/test_export_mosaic_snapshot.py tests/test_export_mosaic_snapshot_v2.py providers/lego-com/pick-a-brick/report_unit_color_availability.py   # must be empty (v1/v2 golden tests untouched)
git diff --unified=0 pre-schema-v3 -- '*.py' '*.json' '*.csv' | grep '^+' | grep -iE "api[_-]?key=|token=|secret="   # must be empty
git diff --check
```

Session summary records: gates output; confirmation that the v3 palette/element row set is
byte-identical in content to v2 given the same source (Task 5.3); that `--verify` and
`--diff-against` cover all four v3 files; and that step 5 (activating `bricklink`) remains
blocked on OPEN-1/OPEN-2 and is untouched by this work. Follow-up to record in
`DECISIONS.md` at closeout: schema v3 is now the promotable dataset; mosaic-studio
consumption of `buyable_sources`/`color_source_availability.csv` is unspecified and not
triggered by this closeout.
