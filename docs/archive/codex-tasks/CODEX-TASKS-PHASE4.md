# CODEX-TASKS-PHASE4 — Dataset Interface v2

Decision authority: `docs/product/hardening-architecture-review.md` (Q35, Q37–Q43; Q36
superseded by the owner ruling 2026-07-04) as consolidated in
`docs/product/spec-dataset-export-interface-v2.md` (the v2 spec). Operating rules,
do-not-stage list, canonical commands, rollback, and RULINGS format: as
`CODEX-TASKS-PHASE1.md`. Phase 1 Q1/Q4 and Phase 2 Q1 standing principles apply.

> **BLOCKED until preconditions met (below).** Phase 4-impl is gated. Task 0 commits the
> approved spec + this file. Both OPEN items are resolved (spec §10): buyable-only rows,
> pattern-driven output dirs — so there is no color-map dependency and no per-row RGB
> gap.

## Purpose

Add a version-selected schema v2 to `export_mosaic_snapshot.py`: buyable-only palette rows
(same predicate as v1) reshaped for obtainability — a companion `unit_color_elements.csv`
of available elements, typed `price_cents`/`currency`, `rebrickable_color_id` promoted to
a column, the `notes` blob removed — plus a v2 manifest, bundle diffing, and v2
verification, while the v1 path stays intact.

## Non-goals

Any live provider call (never — runbook only); editing the `unit_color_availability`
source report schema; emitting non-buyable colors (owner ruling — excluded, visible only
in the audit artifact); a catalog RGB map (unnecessary); per-row timestamps (Q39);
removing v1 (Q40 — one full promoted v2 cycle first); promotion to `shared-assets/`
(Phase 5).

## Preconditions

1. Phase 3 merged to `main`; owner tag `pre-phase-4`; environment acceptance; all gates
   green (offline gate per review Q14/Q16).
2. `spec-dataset-export-interface-v2.md` approved by the owner.
3. §4.2 element-grain note resolved if the owner wants all elements (with `is_available`)
   rather than available-only. Default per spec: available-only. If the owner has not said
   otherwise, proceed with available-only; do not improvise the alternative.
4. Mosaic-studio v2 spec amendment accepted in the consumer repo (Q35 implementation
   trigger). Recorded in that repo; note the reference in the session summary.

Branch: `git switch -c phase-4-dataset-v2 pre-phase-4`

## Global do-not-stage list

As Phase 1. `git add <file>...` with explicit paths only; never `-A`, `-u`, or `.`.
No `uv.lock`/`pyproject.toml` change this phase (no new dependency).

---

## Task 0 — Commit approved spec + this file

Allowlist: `docs/product/spec-dataset-export-interface-v2.md`,
`docs/product/mosaic-studio-spec-v2-amendment.md`, `CODEX-TASKS-PHASE4.md`

Commit the approved spec, the amendment draft, and this task file exactly as found in the
working tree (the owner's approval edits are already applied before handoff).

Commit: `docs: add approved v2 dataset interface spec and phase 4 tasks`

## Task 1 — v2 builders (palette + elements + manifest)

Allowlist: `scripts/export_mosaic_snapshot.py`

1. Add **new** functions beside the v1 ones; do NOT edit v1 code:
   `export_rows_v2(report) -> (palette_rows, element_rows, excluded_count)`,
   `build_manifest_v2(...)`. Reuse pure helpers (`classify_finish`, `normalize_rgb`,
   `sha256_path`, `git_commit`, `source_document_name`) unchanged.
2. `export_rows_v2` applies the v1 buyability predicate: keep a source row only if
   `pab_available and availability == "AVAILABLE"`. Count every skipped row into
   `excluded_count`. No availability badge is emitted (spec §3).
3. Palette columns exactly per spec §4.1 (order fixed): `unit_type, unit_label,
   part_name, color_name, rebrickable_name, rebrickable_color_id, rgb, finish,
   available_by_default, price_cents, currency`. No `availability`, no `notes`.
   - `rebrickable_name` blank when equal to `color_name` (v1 rule).
   - `rgb` from source `color_hex` via `normalize_rgb` (always present for buyable rows).
   - `available_by_default` = `true` if `finish=="opaque"` else `false` (v1 rule).
   - `price_cents` = integer minor units parsed from the best element's `price` +
     `currency`; always present. Parsing is exact (`"$0.12"`,`"USD"` → `12`); a price
     string that does not parse to an integer number of minor units → `ExportError`
     (fail-closed, no rounding guesswork).
4. `element_rows`: one row per member of each buyable color's `available_element_ids`,
   columns per spec §4.2: `unit_type, rebrickable_color_id, color_name, element_id,
   design_id, is_best, source_part_nums`. `is_best` = equals the color's chosen best
   `element_id` (the one whose price populated the palette row). `design_id` blank when
   null. Available-only (spec §4.2 note).
5. Ordering per spec §5 (`ordering_policy_version` 2). Palette sort as v1 over the buyable
   set; elements by unit order, `color_name` casefold, `rebrickable_color_id`,
   `element_id`.
6. `build_manifest_v2` emits the field set in spec §4.3 (`schema_version` 2,
   `excluded_row_count`, both exported row counts, `availability_policy` +
   `availability_policy_version` 1, `ordering_policy_version` 2, `files` map for both
   CSVs, no `provider_ids` blob).
7. Duplicate palette key `(unit_type, color_name)` → `ExportError`; unsupported
   `unit_type` among buyable rows → `ExportError` (v1 rules).

Commit: `feat: build schema v2 palette, elements, and manifest`

## Task 2 — v2 writers, verification, CLI dispatch

Allowlist: `scripts/export_mosaic_snapshot.py`

1. Add `ELEMENTS_CSV_NAME`, `CSV_FIELDS_V2`, `ELEMENTS_FIELDS`, and the v2 default output
   dir constant (`outputs/mosaic-dataset-v2/`). Do not change v1 constants.
2. Add `verify_bundle_v2(bundle_dir)`: both CSVs + manifest present; `schema_version==2`;
   each file's sha256 matches its manifest record; palette/element row counts match the
   manifest counts; CSV field tuples match `CSV_FIELDS_V2`/`ELEMENTS_FIELDS`; every
   element `(unit_type, rebrickable_color_id)` resolves to a palette row; each palette
   color has exactly one `is_best` element. Extra sibling files NOT rejected (Q24, with
   the same code comment recording the reasoning).
3. `--verify` dispatches on the target bundle's `schema_version` (1 → existing
   `verify_bundle`; 2 → `verify_bundle_v2`; anything else → `ExportError`).
4. Add `--schema-version {1,2}` (default 1). `export_snapshot` dispatches: 1 → untouched
   v1 flow; 2 → write both CSVs + v2 manifest, then `verify_bundle_v2`. `--output-dir`
   default is version-derived (v1 unchanged; v2 → the v2 default). `--exported-at`
   applies to both.

Commit: `feat: dispatch schema version for export and verify`

## Task 3 — bundle diff (`--diff-against`)

> **Pre-execution amendment (architect, 2026-07-04, RULINGS Q1):** the consumer-visible
> `diff-summary.json` bucket shape is now specified normatively in spec **§6.1** (nested
> typed buckets; `{key, before, after}` records for `reclassified`/`price_changed`;
> deterministic sort). Codex implements that shape exactly. This amended spec + task file
> are committed as `docs: amend phase 4 spec (diff-summary shape)` before the Task 3 code
> commit (docs/code never share a commit).

Allowlist: `scripts/export_mosaic_snapshot.py`

1. Add `build_diff_summary(new_bundle_dir, old_bundle_dir) -> dict` producing the exact
   structure in spec **§6.1**: `added`/`removed` each `{palettes: [...], elements: [...]}`
   of key arrays; `reclassified` a list of `{key, before, after}` (palette-only, `finish`
   before/after); `price_changed` a list of `{key, before, after}` where before/after are
   `{price_cents, currency}`. Palette keys `(unit_type, color_name)`; element keys
   `(unit_type, rebrickable_color_id, element_id)`. Every list sorted by key using the
   dataset ordering (unit order, then remaining key fields). Reads only the two committed
   bundles; no source report needed.
2. Add `--diff-against <BUNDLE>` (v2 only). When set, after export, write
   `diff-summary.json` (`indent=2, sort_keys=True`, trailing newline) into the output dir
   comparing the just-exported bundle against the supplied one. `--schema-version 1`
   combined with `--diff-against` → `parser.error`.

Commit: `feat: emit v2 bundle diff summary`

## Task 4 — v2 fixture, golden bundle, tests (incl. v1 identity)

Allowlist: `fixtures/unit-color-availability-v2/synthetic_report_v2.json` (new),
`fixtures/unit-color-availability-v2/expected_unit_palettes.csv` (new),
`fixtures/unit-color-availability-v2/expected_unit_color_elements.csv` (new),
`fixtures/unit-color-availability-v2/README.md` (new),
`tests/test_export_mosaic_snapshot_v2.py` (new)

1. Synthetic v2 report — invented values only (no provider data copied). Rows must cover:
   several buyable colors (opaque, transparent, special — finish coverage); a buyable
   color with multiple `available_element_ids` (exercises multi-element rows + one
   `is_best`); at least one **non-buyable** row (`pab_available` false or
   `availability != "AVAILABLE"`, `color_hex` null) that must be **excluded** and counted
   in `excluded_row_count`; a second unit family out of input order (ordering); a row
   where `rebrickable_color_name == lego_color_name` (blank-when-equal). Companion README:
   synthetic status, source schema, date, omitted fields, explicit "no credentials or
   personal data" assertion.
2. Golden `expected_*` CSVs committed; tests assert file-fixture export is byte-identical
   to golden (both CSVs) and manifest-equal modulo `exported_at` and volatile checksums.
3. Drive builders directly with synthetic payloads: assert non-buyable exclusion +
   `excluded_row_count`; `price_cents` parsing (and fail-closed on an unparseable price);
   element rows contain only available elements with exactly one `is_best`; both
   orderings; manifest field set; duplicate-key and unsupported-unit `ExportError`s;
   unknown-finish still fails closed.
4. `verify_bundle_v2` failure cases: checksum tamper (each file); missing file; count
   mismatch; dangling element reference; a color with zero or multiple `is_best`;
   unsupported `schema_version`.
5. `build_diff_summary`: construct two small bundles differing by one palette add, one
   palette remove, one element add, one element remove, one finish reclassify, one price
   change; assert the exact §6.1 shape (nested `palettes`/`elements`; `{key, before,
   after}` records), bucket sort order, and that identical bundles yield empty buckets.
6. **v1 identity re-assertion:** export the existing Phase 2 v1 fixture with
   `--schema-version 1` and assert output equals the committed
   `fixtures/unit-color-availability/expected_unit_palettes.csv` byte-for-byte and the v1
   manifest modulo volatile fields. No network (the autouse socket guard covers this).

Commit: `test: v2 fixture, golden bundle, and v1 identity coverage`

## Task 5 — v2 promotion runbook section

Allowlist: `docs/product/mosaic-snapshot-runbook.md`

Add a "Schema v2 promotion" section (do not disturb the v1 sections): export with
`--schema-version 2 --exported-at <pin> --diff-against <consumer's committed v2 bundle>`;
**mandatory** diff-summary review checkpoint (added/removed/reclassified/price-changed);
note the `excluded_row_count` as a sanity check on the buyable filter; unknown-finish
triage unchanged (Q42 — owner adds the name, bumps `finish_policy_version`); `--verify`
must pass; copy both CSVs + `manifest.json` to `mosaic-studio/data/`; run mosaic-studio
pytest (Q43); dual-repo commit referencing `source_commit`; rollback = revert the consumer
commit, prior bundle in history. Note v1 stays the default emit until one full v2 cycle is
promoted (Q40).

Commit: `docs: add v2 promotion runbook section`

## Task 6 — Final gate sweep

As Phase 1 Task 6 (offline gate + evidence in session summary; pip-audit skipped-with-
reason or green per Q14).

## Grep gates (empty at phase end)

```
git diff pre-phase-4 --name-only | grep -E "^(data|outputs|secrets|docs/research)/" | grep -vE "^(data|secrets)/README\.md$"
grep -rn --exclude-dir=__pycache__ --exclude='*.pyc' "alanvaughn" scripts/ providers/ tests/ fixtures/ docs/product/
git diff --unified=0 pre-phase-4 -- '*.py' '*.json' '*.csv' | grep '^+' | grep -iE "api[_-]?key=|token=|secret="
grep -rnE "requests\.|httpx\." tests/
git diff pre-phase-4 -- scripts/export_mosaic_snapshot.py | grep -E '^-' | grep -E 'def (export_rows|build_manifest|verify_bundle)\b'   # v1 functions must not be deleted/renamed
```

## Stop-and-ask conditions

Phase 1 set, plus: a price string that will not parse to exact minor units (report it, do
not round); the §4.2 element-grain choice unresolved and the owner appears to want all
elements; any change that would touch the v1 code path or break the v1 golden test;
mosaic-studio amendment not yet accepted; any temptation to exercise the live CLI/network
path.

## RULINGS

Record any stop-and-ask resolution in `CODEX-TASKS-PHASE4-RULINGS.md` (format as
Phase 1). One commit per task; docs, code, and fixtures never share a commit.
