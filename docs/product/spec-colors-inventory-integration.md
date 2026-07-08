# Spec: Colors & Inventory Integration — lego-apis ↔ Mosaic Studio

Status: **APPROVED** (owner, 2026-07-07; Fable/architect). Approved as written; OPEN-1,
OPEN-2, and OPEN-3 (§8) are deferred by owner ruling 2026-07-07 — they block only step 5
of the sequencing table (§5). The companion consumer amendment
(`docs/product/mosaic-studio-colors-inventory-amendment.md`) was accepted into the
mosaic-studio repo the same day, completing the two-gate pattern that governed schema v2.
Steps 2–4 are unblocked in sequence order.

Decision authority: `docs/product/hardening-architecture-review.md`, as amended by owner
rulings recorded there, then `docs/product/spec-dataset-export-interface-v2.md` (approved
2026-07-04), then this document. Where this spec extends v2 it says so explicitly and
never edits v2 retroactively. The dataset contract rule in `CLAUDE.md` applies: changes to
`scripts/export_mosaic_snapshot.py` or `tests/test_export_mosaic_snapshot.py` require an
approved spec — this document is that approval vehicle for the changes it defines.

Owner intent (2026-07-07, verbatim in effect): for colors, the bar is *"this is what you
can definitely buy from some source"*, not a single source of truth. For inventory, do not
depend on the seller-gated BrickLink API; support a small set of generalized acquisition
methods. Scope choices confirmed by the owner: expand "buyable" with a per-color source
flag; normalized format owned by lego-apis with file parsers implemented in mosaic-studio;
first-class inventory sources are **manual CSV (existing V1)** and **BrickLink XML file
import**. Rebrickable files/API and Brick Owl API are explicitly out of scope for
inventory import in this pass (Rebrickable remains the catalog identity backbone).

## 1. Why this spec exists

Two consumer needs have outgrown the current contracts:

1. **Colors.** Schema v2 (owner ruling 2026-07-04, superseding Q36) defines *buyable* as
   Pick a Brick `AVAILABLE` only. That makes LEGO.com the sole availability oracle: a
   color abundantly purchasable on the BrickLink marketplace but rotated off Pick a Brick
   vanishes from the palette. The owner's bar is now "buyable from some source", which
   requires a multi-source availability model. This spec defines **dataset schema v3** —
   additive on v2, exactly as v2 was additive on v1.
2. **Inventory.** Mosaic Studio's V1 inventory CSV keys on `(color_name, rgb)` — a
   display-identity key that is fragile and inconsistent with v2's promotion of
   `rebrickable_color_id` to a real column. Track 2 stage 1 in
   `mosaic-studio/docs/roadmap.md` (import formats beyond V1 CSV) is triggered but
   unspecified. This spec defines **inventory interchange v2** and the BrickLink XML
   import contract.

## 2. Definitions

- **Buyable (v3):** a `(unit_type, color)` is buyable when at least one tracked source's
  availability predicate passes. Tracked sources and predicates are versioned in the
  manifest (`availability_policy_version`).
- **Source `pab`:** predicate unchanged from v1/v2 — `pab_available` true **and** provider
  `availability == "AVAILABLE"`.
- **Source `bricklink`:** schema-defined in this spec; data path **not yet ruled**
  (OPEN-1, §8). No `bricklink` availability rows are emitted until OPEN-1 is resolved.
- **Catalog identity:** `rebrickable_color_id` is the canonical color key across both
  projects. Display names (`color_name`) and RGB are presentation attributes.

## 3. Part A — dataset schema v3 (multi-source buyable colors)

### 3.1 Row inclusion rule

A palette row is emitted when it is buyable from **≥ 1 tracked source**. The excluded
states (known-in-catalog only, has-element-only, zero-row, error) still surface solely in
the Phase 3 audit artifact. With only `pab` active, the v3 row set is identical to v2's —
the schema expands before the data does, deliberately.

### 3.2 Bundle files

A v3 bundle is a directory of exactly five canonical files (extra siblings permitted and
ignored — review Q24): `unit_palettes.csv`, `unit_color_elements.csv`,
`color_source_availability.csv`, `color_id_crosswalk.csv`, `manifest.json`. File names are
fixed constants, never read from the manifest. Serialization discipline (CRLF CSVs, UTF-8,
manifest `indent=2, sort_keys=True`, trailing newline) is inherited from v2 unchanged.

#### 3.2.1 `unit_palettes.csv` — key `(unit_type, color_name)`

All v2 columns retained, plus one, with two semantic changes:

| Column | v3 rule |
|---|---|
| *(all v2 columns)* | Unchanged unless listed below |
| `buyable_sources` | **New.** `;`-joined tracked sources whose predicate passes, in the fixed source order `pab;bricklink`. Never empty. |
| `price_cents` | **Semantics narrowed:** the PaB direct price of the best element. **Blank when `pab` ∉ `buyable_sources`.** Per-source price detail lives in `color_source_availability.csv`. |
| `currency` | Present iff `price_cents` is present. |

#### 3.2.2 `unit_color_elements.csv` — key `(unit_type, rebrickable_color_id, element_id)`

Schema unchanged from v2. Coverage rule adjusted: element rows exist **only for colors
with `pab` in `buyable_sources`** (element availability is a PaB concept). A color buyable
only via marketplace sources legitimately has zero element rows.

#### 3.2.3 `color_source_availability.csv` — key `(unit_type, rebrickable_color_id, source)` — NEW

One row per palette color per tracked source **that was checked**, whether or not the
predicate passed. This is where "which source can I actually buy this from, and at
roughly what price" lives.

| Column | Rule |
|---|---|
| `unit_type` | provider `unit_type` |
| `rebrickable_color_id` | canonical color key |
| `color_name` | denormalized for join-free reads (v2 elements-table convention) |
| `source` | one of the manifest `sources` list (`pab`, `bricklink`) |
| `available` | `true`/`false` — the source predicate result |
| `price_cents` | integer minor units; source-defined meaning: for `pab` the best-element direct price; for `bricklink` a distribution summary (OPEN-2 picks the statistic). Blank when unavailable or unknown. |
| `currency` | ISO-4217; present iff `price_cents` present |
| `region` | source region/locale checked (`en-us` for `pab`; OPEN-2 for `bricklink`) |
| `observed_at` | ISO-8601 UTC per-source observation timestamp |

Rows with `available == false` are permitted here (unlike the palette) because this table
is evidence, not the palette contract: it lets the consumer show *why* a color is in the
palette and what the alternatives cost. Every `(unit_type, rebrickable_color_id)` in this
file must resolve to a palette row, and every palette row must have ≥ 1 row here with
`available == true` (that is what made it buyable).

#### 3.2.4 `color_id_crosswalk.csv` — key `(rebrickable_color_id, bricklink_color_id)` — NEW

The provider color-identity crosswalk, generated from Rebrickable `/colors/`
`external_ids`. Required by Part B's BrickLink XML import; useful to any future consumer.

| Column | Rule |
|---|---|
| `rebrickable_color_id` | canonical key |
| `rebrickable_color_name` | Rebrickable display name |
| `rgb` | 6-hex uppercase, no `#` |
| `bricklink_color_id` | integer BrickLink color ID |
| `bricklink_color_name` | BrickLink display name where Rebrickable provides it; else blank |

Fan-out is expected (one Rebrickable color ↔ several BrickLink IDs and vice versa). The
mapping direction consumers need is BrickLink → Rebrickable; when one `bricklink_color_id`
maps to multiple `rebrickable_color_id`s, the consumer must treat it as **ambiguous** and
route affected rows to manual review (§4.4) — the crosswalk itself stays a plain fan-out
table with no tie-breaking.

**Early-ship rule:** because v2 tolerates extra sibling files (Q24), the crosswalk may be
generated and shipped alongside a **v2** bundle before v3 exists. This unblocks Part B
without waiting for Part A. The sibling copy is advisory until v3 makes it canonical.

#### 3.2.5 `manifest.json` (v3)

v2 fields retained except where noted:

| Field | v3 value |
|---|---|
| `schema_version` | `3` |
| `sources` | **New.** Ordered list of tracked sources, e.g. `["pab"]` or `["pab", "bricklink"]` |
| `source_fetched_at` | **New.** Map of source → ISO-8601 UTC fetch time. Replaces the single `provider_fetched_at` (which is removed in v3; it described a one-source world) |
| `availability_policy` | updated prose: `"buyable from >=1 tracked source; per-source evidence in color_source_availability.csv"` |
| `availability_policy_version` | `2` |
| `files` | map covering all four CSVs with `{sha256, rows}` |
| *(everything else)* | unchanged from v2 |

#### 3.2.6 Ordering (`ordering_policy_version` 3)

The v2 sorts for palettes and elements are unchanged. New files:
`color_source_availability.csv` sorts by unit order, then `color_name` casefold, then
`rebrickable_color_id`, then the fixed source order; `color_id_crosswalk.csv` sorts by
`rebrickable_color_id`, then `bricklink_color_id`. All four files are fully deterministic
given a fixed source report + Git state; the manifest carries `ordering_policy_version: 3`.

### 3.3 CLI and verification

- `--schema-version {1,2,3}`; output dir pattern `outputs/mosaic-dataset-v<n>/` (owner
  ruling OPEN-2 of the v2 spec, reused). v1 and v2 code paths are **not edited**; v3
  lands as new functions dispatched by version, the same additive discipline as §7 of the
  v2 spec.
- `--diff-against` (v3): `diff-summary.json` gains one bucket, `sources_changed` — one
  record per palette key present in both bundles whose `buyable_sources` differs, with
  `before`/`after` strings. All v2 buckets and sorting rules unchanged.
- `--verify` (v3 dispatch): all v2 checks, plus — `buyable_sources` non-empty and members
  of manifest `sources`; palette rows with `pab` have `price_cents` + `currency` and ≥ 1
  element row with exactly one `is_best`; palette rows without `pab` have blank price and
  zero element rows; every palette row has ≥ 1 `available == true` availability row; every
  availability/crosswalk checksum and row count matches the manifest.

### 3.4 What Part A must NOT do

No live provider calls in tests or Codex-executed tasks (fixtures only — the runbook owns
the live path). No edits to the v1/v2 export paths or their golden tests. No scraping data
path may be implemented for `bricklink` unless OPEN-1 is ruled that way — schema first,
data path second.

## 4. Part B — inventory interchange v2

### 4.1 Ownership split (owner-confirmed)

lego-apis owns the **format contract** (this section plus the crosswalk); mosaic-studio
owns the **file-import parsers and UI** because source exports are offline files a user
drags in — no credentials, no provider modules. API-backed inventory pulls, if ever wanted,
would live in lego-apis and emit this same format. This keeps the existing boundary rule
(consumer never imports provider code) intact.

### 4.2 Normalized inventory record v2

Grain: one row per `(unit_type, rebrickable_color_id, source, source_ref)`. Consumers
aggregate to `(unit_type, rebrickable_color_id)` for comparison.

CSV columns (header sentinel: presence of `rebrickable_color_id` marks a v2 file; absence
marks a V1 file):

| Column | Required | Rule |
|---|---|---|
| `unit_type` | yes | must be one of the fixed unit families |
| `rebrickable_color_id` | yes | canonical color key |
| `color_name` | no | display only; when present and mismatching the palette name for that ID, the consumer warns but does not fail |
| `rgb` | no | display only; same advisory rule |
| `quantity` | yes | integer ≥ 0 |
| `condition` | no | `new`, `used`, `any`; blank → `any`. Aggregation counts all conditions together (OPEN-3 default) |
| `source` | yes | `manual`, `bricklink_xml`, or a future registered source |
| `source_ref` | no | provenance: file stem, list name, etc. |
| `notes` | no | freeform |

The richer JSON shape in `shared/schemas/normalized-inventory-item.schema.json` remains
the provider-side normalization schema (per-part, not per-unit-family); this CSV is the
**consumer interchange** projection of it. They are related, not competing: anything that
can fill the JSON schema can be projected to this CSV once part → `unit_type` mapping is
applied.

### 4.3 V1 compatibility and migration

The existing V1 CSV (`unit_type, color_name, rgb, quantity, source, notes`) remains
accepted indefinitely this pass. The consumer resolves V1 rows to `rebrickable_color_id`
by exact `color_name` match within `unit_type` against the loaded palette; unresolved rows
are routed to the import report (§4.4), never silently dropped and never fuzzily matched.
Comparison (`compare_inventory`) migrates its key from `(color_name, rgb)` to
`(unit_type, rebrickable_color_id)`.

### 4.4 BrickLink XML import contract (consumer-implemented)

Input: a BrickLink wanted-list/inventory XML export (`INVENTORY` root, `ITEM` children) —
the format `providers/bricklink/import_wanted_list.py` already normalizes; its field
semantics (ITEMTYPE/ITEMID/COLOR/MINQTY/CONDITION, defusedxml parsing) are the reference
implementation for the parser mosaic-studio writes.

Mapping rules:

1. Only `ITEMTYPE == "P"` rows are candidates; all others go to the report as
   `skipped_non_part`.
2. `ITEMID` → `unit_type` via the unit part-number table: the primary and alternate item
   numbers in `docs/product/unit-color-availability-handoff.md` plus the
   `source_part_nums` present in the promoted bundle. No match → report as
   `unmapped_part`.
3. `COLOR` → `rebrickable_color_id` via `color_id_crosswalk.csv`. Missing `COLOR` →
   `missing_color`; no crosswalk row → `unmapped_color`; multiple candidate Rebrickable
   IDs → `ambiguous_color`. All three go to the report.
4. `quantity` = `MINQTY` (blank → report as `missing_quantity`); `condition` maps
   N→`new`, U→`used`, X→`any`.
5. Output: normalized v2 rows with `source = bricklink_xml`, `source_ref` = XML file
   stem, plus an **import report** (counts and per-row reasons for every skipped/unmapped
   row). Unmapped rows are preserved for manual review — the roadmap's "auditable misses"
   principle applied to inventory.

### 4.5 Comparison and UI semantics

`compare_inventory` output keys on `(unit_type, rebrickable_color_id)`; display fields come
from the palette, not the inventory file. The existing needs statuses (`ok`/`missing`)
are unchanged. Inventory-only palette mode and "report missing pieces" behavior are
consumer concerns and are not constrained by this spec beyond the key change.

## 5. Sequencing and gates

| Step | Content | Gate |
|---|---|---|
| 0 | Owner approves this spec; consumer amendment accepted in mosaic-studio | Both recorded, like v2's Q35 |
| 1 | **Phase 4-impl (schema v2)** — unchanged, proceeds first | `pre-phase-4` tag (already the plan of record) |
| 2 | Crosswalk exporter (`color_id_crosswalk.csv` as v2 sibling file, fixture-tested) | Step 0; independent of v3 |
| 3 | **Part B in mosaic-studio**: inventory v2 loader, V1 resolution, BL XML import + report, comparison key migration | Steps 0 and 2 (needs the crosswalk); v2 bundle promoted |
| 4 | **Part A (schema v3)** with `sources = ["pab"]` only | One full promoted v2 cycle (v2 spec §7 discipline) |
| 5 | Activate `bricklink` source rows | OPEN-1 and OPEN-2 ruled by owner |

Steps 2–3 deliberately do not wait on v3: the crosswalk ships under the Q24 sibling-file
allowance, so inventory value lands while the colors schema matures.

## 6. Contract validation

Unchanged in kind from v2 §9, extended in scope: copy bundle → `--verify` → consumer
pytest suite. Part B adds consumer-side fixture tests: a committed sample BrickLink XML
(sanitized), a golden import report, and V1-resolution cases including at least one
unresolved and one ambiguous row.

## 7. Traceability

| Prior decision | Disposition here |
|---|---|
| Owner ruling 2026-07-04 (buyable = PaB only, no badge) | **Extended, not reverted**: buyable-from-≥1-source with `buyable_sources`; PaB-only remains the shipped reality until OPEN-1 |
| v2 spec §4 (files, keys, serialization) | Inherited; v3 additive |
| Q24 (extra sibling files ignored) | Load-bearing for the crosswalk early-ship rule (§3.2.4, §5 step 2) |
| Q37–Q43 | Unchanged; v3 verification extends Q43's pattern |
| Roadmap "Provider Data Provenance" / auditable misses | Applied to availability evidence (§3.2.3) and inventory import reports (§4.4) |
| mosaic-studio Track 2 stages 1–2 | Stage 1 = Part B; stage 2 = Part A metadata via snapshot |
| `inventory-and-color-strategy.md` layers (color_catalog/inventory/availability) | `color_id_crosswalk` ≈ color_catalog seed; interchange v2 = inventory; `color_source_availability` = availability |

## 8. Open items requiring owner ruling (block only step 5)

**OPEN-1 — BrickLink availability data path.** The BrickLink API is seller-gated and
scraping is a roadmap non-goal. Candidates: (a) obtain API access if/when the account
qualifies; (b) respectful, cached fetch of public catalog "known colors" pages as
*catalog* evidence only (weaker than listings evidence — arguably fails "definitely
buyable"); (c) Brick Owl API as the marketplace availability proxy instead (buyer-
accessible key; out of scope for inventory but not necessarily for availability);
(d) defer marketplace sources entirely. Schema is identical under all four.

**OPEN-2 — marketplace availability predicate and price statistic.** Proposal to accept
or amend: `available == (current listings in region ≥ N, N=3)` and
`price_cents = median current-listing price`, region default `US`, both versioned under
`availability_policy_version`.

**OPEN-3 — condition in aggregation.** Default written into §4.2: aggregate all
conditions together. Alternative: new-only counting for build planning. One-line change
either way.

## 9. Executor boundaries (restating the non-negotiables)

No live provider calls or credentials in tests or Codex-executed tasks. `secrets/`,
`data/raw/`, `data/processed/`, `outputs/` never committed. Stage files by explicit path
only. v1/v2 export code paths and golden tests untouched. Consumer never imports provider
or generation code from this repo.
