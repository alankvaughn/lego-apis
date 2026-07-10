# Dataset Export Interface — Schema v2 Spec

Status: **APPROVED** (owner, 2026-07-04; Fable/architect). Owner decisions on the two open
items are folded in (see §10). This is the Phase 4 design artifact named in
`docs/product/hardening-architecture-review.md` §E and the revised phase table (row
`4-design`). It consolidates the deferred rulings Q37–Q43 into one authoritative schema;
**ruling Q36 (three-state availability badge) is superseded by the owner's 2026-07-04
decision** to exclude non-buyable colors (recorded in the review's owner-rulings section).
Nothing in Phase 4-impl (`CODEX-TASKS-PHASE4.md`) may be executed until this document is
approved and the companion mosaic-studio amendment
(`docs/product/mosaic-studio-spec-v2-amendment.md`) is accepted into the consumer repo.

Decision authority remains the hardening architecture review, as amended by the owner
ruling above.

Status update (2026-07-10): implemented and shipped. The v2 snapshot is the live Mosaic Studio dataset contract; the schema v2 bundle was promoted to mosaic-studio (`de0e74e`). Operations: `docs/product/mosaic-snapshot-runbook.md`.

## 1. Why v2 exists

v1 emits buyable Pick-a-Brick rows but flattens element IDs, source part numbers, and
price into a single prose `notes` column. A real parts purchase has happened (Track 2
trigger FIRED, review Q35), and the owner's priority is **obtaining parts**. v2 keeps v1's
buyable-only row set but reshapes it for that purpose: element IDs and source part numbers
move into a companion elements table, price becomes a typed machine-usable field, and
`rebrickable_color_id` is promoted to a real column. Colors that cannot currently be
bought are excluded entirely (owner decision, §10); they remain visible in the Phase 3
audit artifact, which is where non-buyable and error states are already recorded.

v2 is **additive and version-selected**, never a rewrite of v1. The v1 code path, output,
and golden test are left intact (§7).

## 2. Scope

In scope: a second schema version emitted by the existing
`scripts/export_mosaic_snapshot.py`, selected by `--schema-version {1,2}`; two CSV files
plus a v2 manifest; a bundle diff summary; v2 verification; fixtures and tests.

Out of scope: any live provider call (never — the runbook documents the live path);
changing the `unit_color_availability` source report schema; per-row timestamps
(review Q39); removing v1 (review Q40 — no earlier than one full promoted v2 cycle);
promotion to `shared-assets/` (Phase 5); any catalog RGB map (unnecessary once non-buyable
rows are excluded — §10, OPEN-1).

## 3. Row inclusion rule (owner ruling, supersedes Q36)

A color is emitted only if it is **buyable**: `pab_available` is true **and** the provider
`availability == "AVAILABLE"` — the same predicate v1 uses. Every other state
(`has_element_id`, `known_in_catalog`, zero-row, no-exact-match, error) is **excluded** from
the dataset and surfaces only in `unit-color-availability-audit.json`.

Because every emitted color is buyable, there is no three-state availability badge on
palette rows and no ambiguity to encode. Availability nuance that still matters —
*which specific elements of a buyable color are currently sold* — is carried at the
element grain (§4.2), not the color grain.

## 4. Files and schema

A v2 bundle is a directory containing exactly three canonical files (extra sibling files
are permitted and ignored — review Q24): `unit_palettes.csv`, `unit_color_elements.csv`,
`manifest.json`. File names are fixed constants, never read from the manifest.

### 4.1 `unit_palettes.csv` — key `(unit_type, color_name)` (Q37)

One row per buyable `(unit_type, color_name)`. CRLF line terminators, UTF-8, header row,
same discipline as v1.

| Column | Source / rule |
|---|---|
| `unit_type` | provider `unit_type`; must be in the fixed unit order |
| `unit_label` | provider `unit_label` |
| `part_name` | provider `part_name` |
| `color_name` | provider `lego_color_name` (the consumer key) |
| `rebrickable_name` | provider `rebrickable_color_name`; blank when equal to `color_name` (v1 rule retained) |
| `rebrickable_color_id` | provider `rebrickable_color_id` (promoted to a real column in v2) |
| `rgb` | 6-hex uppercase, no `#`, from provider `color_hex` via `normalize_rgb`. Always present — buyable rows always carry `color_hex` |
| `finish` | `classify_finish(rebrickable_color_name)` — fail-closed (Q42) |
| `available_by_default` | `true` if `finish == "opaque"` else `false` (v1 rule retained; a default-swatch hint) |
| `price_cents` | integer minor units of the best element's price. Always present (every row is buyable) (Q38) |
| `currency` | ISO-4217 code. Always present (Q38) |

The freeform v1 `notes` column is **removed** in v2 — element IDs, source part numbers,
and price now have typed homes. No `availability` column (every row is buyable, §3).

### 4.2 `unit_color_elements.csv` — key `(unit_type, rebrickable_color_id, element_id)` (Q37)

The element fan-out v1 flattened into `notes`, restricted to the **available** elements of
each buyable color (applying the "obtainable only" priority at the element grain).
`locale` is **not** a key — canonical `en-us` only (Q37).

| Column | Source / rule |
|---|---|
| `unit_type` | provider `unit_type` |
| `rebrickable_color_id` | provider `rebrickable_color_id` |
| `color_name` | provider `lego_color_name` (denormalized for join-free reads) |
| `element_id` | one member of the row's `available_element_ids` |
| `design_id` | provider `design_id` (blank when null) |
| `is_best` | `true` if `element_id` is the color's chosen best element (the one whose price populates the palette row) else `false` |
| `source_part_nums` | `;`-joined provider `source_part_nums` (stable order) |

Only available elements are listed, so an explicit `is_available` column is unnecessary;
every element in this file is buyable. Every `(unit_type, rebrickable_color_id)` here must
correspond to a palette row, and each palette color has exactly one `is_best` element;
verification enforces both (§6).

> **Note (derived from OPEN-1):** listing available elements only applies the owner's
> "exclude non-buyable" rule at the element grain. If the owner wants *all* element IDs of
> a buyable color (available or not) with an `is_available` flag instead, that is a
> one-line scope change to this table — flag before Task 1.

### 4.3 `manifest.json` (v2)

JSON, `indent=2, sort_keys=True`, trailing newline — identical serialization discipline
to v1. Fields:

| Field | Value |
|---|---|
| `schema_version` | `2` |
| `dataset` | `"mosaic-unit-palettes"` |
| `exported_at` | ISO-8601 UTC; `--exported-at` pin honored (v1 behavior) |
| `provider_fetched_at` | bundle-level only, from report `fetched_at` (Q39) |
| `provider_locale` | `"en-us"` |
| `source_repository` | `"lego-apis"` |
| `source_commit` | resolved Git commit (v1 logic reused) |
| `source_document` | relative source path |
| `source_sha256` | digest of the source report |
| `source_row_count` | count of all source rows |
| `excluded_row_count` | source rows excluded as non-buyable (§3) — a visible drop count |
| `exported_palette_row_count` | rows in `unit_palettes.csv` |
| `exported_element_row_count` | rows in `unit_color_elements.csv` |
| `availability_policy` | `"buyable rows only (pab_available and availability==AVAILABLE); element detail in companion table"` |
| `availability_policy_version` | `1` |
| `finish_policy_version` | current value (Q42 governs bumps) |
| `ordering_policy_version` | `2` (new element ordering + palette columns) |
| `unit_order` | the fixed unit-order list |
| `files` | `{ "unit_palettes.csv": {sha256, rows}, "unit_color_elements.csv": {sha256, rows} }` |

The v1 `provider_ids` blob is **removed** from the v2 manifest — its provenance is now
first-class in `unit_color_elements.csv`.

## 5. Ordering (ordering_policy_version 2)

`unit_palettes.csv` keeps the v1 sort: unit order, then opaque-before-non-opaque, then
`color_name` casefold, then `rebrickable_color_id`, then `rgb`. `unit_color_elements.csv`
sorts by unit order, then `color_name` casefold, then `rebrickable_color_id`, then
`element_id`. Both are fully deterministic given a fixed source report + Git state.

## 6. CLI surface

One command, new flags (Q40, Q41):

- `--schema-version {1,2}` (default `1` until mosaic-studio migrates). `1` runs the
  untouched v1 path.
- `--output-dir` default is version-derived on the pattern `outputs/mosaic-dataset-v<n>/`,
  with v1's legacy default `outputs/mosaic-dataset/` retained for the existing runbook
  (owner: pattern-driven, not literal — §10 OPEN-2). So v1 → `outputs/mosaic-dataset/`,
  v2 → `outputs/mosaic-dataset-v2/`.
- `--exported-at <ISO-8601 UTC>` — unchanged from v1.
- `--verify <BUNDLE>` — validates by the bundle's own `schema_version` (dispatches to v1
  or v2 verification).
- `--diff-against <BUNDLE>` (v2 only) — emits `diff-summary.json` into the output dir
  (shape normatively defined in §6.1). The bundle compared against is the consumer's
  committed copy, supplied explicitly. Reviewing this file is a mandatory runbook
  checkpoint (Q41).

### 6.1 `diff-summary.json` shape (normative)

Serialization discipline matches the manifest: `indent=2, sort_keys=True`, trailing
newline. Palettes are keyed by `(unit_type, color_name)`, elements by
`(unit_type, rebrickable_color_id, element_id)`; keys appear as JSON arrays.

```json
{
  "added":   {"palettes": [["<unit_type>", "<color_name>"], ...],
              "elements": [["<unit_type>", <rebrickable_color_id>, "<element_id>"], ...]},
  "removed": {"palettes": [...], "elements": [...]},
  "reclassified": [
    {"key": ["<unit_type>", "<color_name>"], "before": "<finish>", "after": "<finish>"}
  ],
  "price_changed": [
    {"key": ["<unit_type>", "<color_name>"],
     "before": {"price_cents": <int>, "currency": "<ISO-4217>"},
     "after":  {"price_cents": <int>, "currency": "<ISO-4217>"}}
  ]
}
```

Rules:

- `added` / `removed` each split into a `palettes` list and an `elements` list, so the two
  entity types are never conflated. A row is added/removed by presence of its key in the
  new vs. old bundle.
- `reclassified` is **palette-only**: one record per palette key present in both bundles
  whose `finish` differs. Availability no longer varies among emitted rows, and a change in
  which element is `is_best` surfaces as an element add/remove, so neither needs its own
  bucket.
- `price_changed`: one record per palette key present in both bundles whose `price_cents`
  or `currency` differs; `before`/`after` carry both fields together.
- All four buckets are fully sorted for byte-determinism: the key lists in `added`/`removed`
  and the record lists in `reclassified`/`price_changed` sort by key using the dataset
  ordering (unit order first, then the remaining key fields). Identical bundles yield all
  buckets empty (`{"palettes": [], "elements": []}` for added/removed; `[]` for the other
  two).

### v2 verification (`verify_bundle` dispatch)

For a v2 bundle: both CSVs and the manifest present; `schema_version == 2`; each file's
sha256 matches its manifest record; palette row count == `exported_palette_row_count`;
element row count == `exported_element_row_count`; CSV field tuples match the v2 schemas;
every element `(unit_type, rebrickable_color_id)` resolves to a palette row; each palette
color has exactly one `is_best` element. Extra sibling files are not rejected (Q24).
Missing/mismatched anything raises `ExportError`.

## 7. v1 compatibility (Q40)

The owner has stated backward compatibility is not required. v2 is nonetheless kept
**additive and version-selected** because that is the cheapest safe path: the v1 code path
(`export_rows`, `build_manifest`, `verify_bundle`'s v1 branch, the v1 constants) is not
edited, and v2 lands as new functions (`export_rows_v2`, `build_elements_v2`,
`build_manifest_v2`, `verify_bundle_v2`, `build_diff_summary`) dispatched by
`schema_version`. The Phase 2 v1 golden test is retained as free insurance; a Phase 4 test
re-asserts `--schema-version 1` output is unchanged. v1 removal stays out of scope and is
gated on one full promoted v2 cycle (review Q40); the owner may pull that in once the
consumer has migrated.

## 8. Finish policy stays fail-closed (Q42)

`classify_finish` still raises on an unknown `rebrickable_color_name`; there is no silent
`unknown` finish. Triage is unchanged: the export error lists every unknown name; the
owner adds each to the versioned classification and bumps `finish_policy_version`. This is
a runbook step, not a code decision.

## 9. Contract validation (Q43)

Validation is runbook-orchestrated with no code coupling to the consumer: copy the v2
bundle into `mosaic-studio/data/` → run `export_mosaic_snapshot.py --verify <bundle>` →
run mosaic-studio's pytest suite. The v2 promotion runbook section (a Phase 4 doc task)
adds the `--diff-against` review as a mandatory checkpoint before copy.

## 10. Open sub-decisions — RESOLVED

**OPEN-1 — RGB for non-buyable rows → RESOLVED (owner, 2026-07-04): exclude non-buyable
colors entirely.** The dataset carries only buyable colors, prioritizing obtainability;
backward compatibility is explicitly not required. Consequence: buyable rows always carry
`color_hex`, so no catalog RGB map is needed and `rgb` is never blank. This supersedes the
review's Q36 three-state badge (recorded in the review's owner-rulings section). Excluded
colors remain visible in the Phase 3 audit artifact. (One derived element-grain sub-choice
is flagged as a note under §4.2.)

**OPEN-2 — v1 default output path → RESOLVED (owner, 2026-07-04): pattern-driven, not
literal.** Output dirs follow `outputs/mosaic-dataset-v<n>/`; v1 keeps its legacy default
`outputs/mosaic-dataset/` so the Phase 3 runbook is undisturbed, and v2 uses
`outputs/mosaic-dataset-v2/`.

## 11. Traceability

| Review ruling | Where satisfied |
|---|---|
| Q36 (availability truth table) | **Superseded** by owner ruling 2026-07-04 — buyable-only, no badge (§3) |
| Q37 (keys, elements table, locale) | §4.1, §4.2 |
| Q38 (price_cents + currency) | §4.1 (always present — every row buyable) |
| Q39 (bundle-level provider_fetched_at) | §4.3 |
| Q40 (`--schema-version`, output dirs, v1 identity, removal) | §6, §7 |
| Q41 (`--diff-against`, diff-summary.json) | §6 |
| Q42 (fail-closed finish policy) | §8 |
| Q43 (contract validation) | §9 |
