# mosaic-studio spec amendment — colors & inventory integration (paste-ready)

This file is **not part of the lego-apis contract**. It is draft text for the consumer
repo, staged here because mosaic-studio's docs are outside this connected folder — the
same staging pattern as `mosaic-studio-spec-v2-amendment.md`. Producer-side authority is
`lego-apis/docs/product/spec-colors-inventory-integration.md`; if the two diverge, the
producer spec wins. Apply the blocks below, adjust to the consumer repo's voice, and
record acceptance; producer steps 2–5 of the integration spec's sequencing table are
gated on that acceptance.

Suggested destinations: block 1 → `docs/spec-dataset-export-interface.md` (new section);
block 2 → a new `docs/spec-inventory-import.md` (it specifies consumer-implemented
behavior, so it deserves its own spec file); block 3 → `docs/roadmap.md` Track 2 notes.

---

## Block 1 — insert in the dataset spec: "Schema v3 (multi-source buyable palette)"

> ### Schema v3
>
> Schema v3 extends v2 for a multi-source definition of buyable: a palette row exists
> when the color is buyable from **at least one tracked source** (initially `pab`; later
> `bricklink` once the producer activates it). With only `pab` active, the v3 row set is
> identical to v2's.
>
> A v3 bundle adds two canonical files alongside the v2 trio:
>
> - `color_source_availability.csv` — per-color per-source evidence:
>   `(unit_type, rebrickable_color_id, source)` → `available`, `price_cents`, `currency`,
>   `region`, `observed_at`. Rows with `available == false` are evidence, not palette
>   membership.
> - `color_id_crosswalk.csv` — `(rebrickable_color_id, bricklink_color_id)` fan-out with
>   names and RGB. **May also arrive early as an extra sibling file in a v2 bundle**
>   (extra siblings are ignored by v2 verification); it becomes canonical in v3.
>
> **Palette changes Mosaic Studio must handle:**
>
> 1. New `buyable_sources` column — `;`-joined, fixed order `pab;bricklink`, never empty.
> 2. `price_cents`/`currency` are now **PaB-only and blank** when `pab` is not among
>    `buyable_sources`. Per-source prices live in `color_source_availability.csv`.
> 3. Element rows exist only for colors with `pab` in `buyable_sources`; a
>    marketplace-only color legitimately has zero element rows.
> 4. Manifest: `schema_version == 3`, new `sources` list and `source_fetched_at` map
>    (replacing `provider_fetched_at`), `availability_policy_version == 2`, `files` map
>    covering four CSVs.
>
> **Verification additions:** `buyable_sources` non-empty and ⊆ manifest `sources`;
> pab-rows have price and exactly one `is_best` element; non-pab rows have blank price and
> no element rows; every palette row has ≥ 1 `available == true` evidence row; checksums
> and row counts for all four CSVs.
>
> UI note (non-normative): `buyable_sources` is the intended backing for per-color source
> badges and, with the evidence table, per-source price display; build-cost estimates
> (Track 2 stage 3) should prefer the palette `price_cents` when present.

## Block 2 — new consumer spec: "Inventory import v2"

> ### Inventory interchange v2
>
> Inventory identity migrates from `(color_name, rgb)` to
> `(unit_type, rebrickable_color_id)`. The interchange CSV columns are: `unit_type`,
> `rebrickable_color_id`, `quantity` (required); `color_name`, `rgb` (display-only,
> advisory mismatch warnings), `condition` (`new`/`used`/`any`, blank → `any`, aggregated
> together by default), `source`, `source_ref`, `notes`. A file whose header contains
> `rebrickable_color_id` is v2; otherwise it is V1.
>
> **V1 files remain accepted.** V1 rows resolve to `rebrickable_color_id` by exact
> `color_name` match within `unit_type` against the loaded palette. Unresolved rows go to
> the import report — never dropped silently, never fuzzily matched.
>
> **BrickLink XML import** (consumer-implemented; reference semantics in the producer's
> `providers/bricklink/import_wanted_list.py`):
>
> 1. Parse `INVENTORY`/`ITEM` with a defused XML parser; only `ITEMTYPE == "P"` rows are
>    candidates (others → `skipped_non_part`).
> 2. `ITEMID` → `unit_type` via the unit part-number table (primary + alternate item
>    numbers, plus bundle `source_part_nums`); no match → `unmapped_part`.
> 3. `COLOR` → `rebrickable_color_id` via `color_id_crosswalk.csv`; missing →
>    `missing_color`, no row → `unmapped_color`, multiple candidates → `ambiguous_color`.
> 4. `quantity` = `MINQTY`; condition N→`new`, U→`used`, X→`any`.
> 5. Emit v2 rows (`source = bricklink_xml`, `source_ref` = file stem) plus an **import
>    report** with counts and per-row reasons; unmapped rows stay visible for manual
>    review.
>
> `compare_inventory` keys on `(unit_type, rebrickable_color_id)`; display fields come
> from the palette. Statuses `ok`/`missing` unchanged.
>
> **Tests to add:** committed sanitized BrickLink XML fixture; golden import report; V1
> resolution cases including one unresolved and one ambiguous row; comparison-key
> migration coverage.

## Block 3 — roadmap note (Track 2)

> Track 2 stage 1 is now specified by the producer's colors & inventory integration spec:
> stage 1 = inventory interchange v2 + BrickLink XML import (unblocked once the crosswalk
> ships as a v2 sibling file); stage 2 = schema v3 multi-source availability metadata.
> Rebrickable file/API import and Brick Owl are explicitly out of scope this pass.
> Sequencing and the marketplace data-path open items (OPEN-1/OPEN-2) live in the
> producer spec §5 and §8.
