# mosaic-studio spec amendment — dataset interface v2 (paste-ready)

This file is **not part of the lego-apis contract**. It is draft text for the consumer
repo, staged here because `mosaic-studio/docs/spec-dataset-export-interface.md` is outside
this connected folder. The review's v2 **implementation** trigger (Q35) requires an
approved v2 amendment to that consumer spec *plus* this review's schema being final. Apply
the block below to the mosaic-studio spec, adjust to that repo's voice, and record
acceptance; then Phase 4-impl is unblocked.

Producer-side authority is `lego-apis/docs/product/spec-dataset-export-interface-v2.md`
(owner-amended 2026-07-04 to exclude non-buyable colors). Keep the two in sync; if they
diverge, the producer spec wins.

---

## Insert as a new top-level section: "Schema v2 (buyable palette + elements)"

> ### Schema v2
>
> Schema v2 supersedes v1 as the format Mosaic Studio reads once the producer promotes a
> v2 bundle. Backward compatibility is not a requirement; v1 remains available
> (producer default) only until Mosaic Studio has migrated.
>
> A v2 bundle is a directory of three canonical files: `unit_palettes.csv`,
> `unit_color_elements.csv`, and `manifest.json`. Extra sibling files may exist and are
> ignored. File names are fixed constants and are never read from the manifest.
>
> **What changed from v1 that Mosaic Studio must handle:**
>
> 1. **Buyable-only rows.** `unit_palettes.csv` contains only colors currently buyable on
>    Pick a Brick — the same row set v1 produced. Non-buyable colors are excluded from the
>    dataset (they appear only in the producer's audit artifact). There is **no**
>    `availability` column; every row is buyable.
> 2. **Typed price.** The freeform `notes` column is gone. Price is now `price_cents`
>    (integer minor units) plus `currency` (ISO-4217), populated on every row. Format for
>    display on the consumer side.
> 3. **`rebrickable_color_id` is a real column** on `unit_palettes.csv`.
> 4. **`available_by_default` is unchanged** (opaque → `true`; a default-swatch hint).
> 5. **Element fan-out moved to `unit_color_elements.csv`**, keyed by
>    `(unit_type, rebrickable_color_id, element_id)`, listing the **available** elements of
>    each buyable color with `is_best`, `design_id`, and `source_part_nums`. Join to
>    palettes on `(unit_type, rebrickable_color_id)`; exactly one element per color is
>    `is_best` (the one whose price is on the palette row).
>
> **`unit_palettes.csv` v2 columns:** `unit_type`, `unit_label`, `part_name`,
> `color_name`, `rebrickable_name`, `rebrickable_color_id`, `rgb`, `finish`,
> `available_by_default`, `price_cents`, `currency`.
>
> **`unit_color_elements.csv` v2 columns:** `unit_type`, `rebrickable_color_id`,
> `color_name`, `element_id`, `design_id`, `is_best`, `source_part_nums`.
>
> **`manifest.json` v2:** `schema_version` is `2`. New/renamed fields:
> `exported_palette_row_count`, `exported_element_row_count`, `excluded_row_count`,
> `availability_policy`, `availability_policy_version`, and a `files` map covering both
> CSVs. The v1 `provider_ids` blob is removed — provenance now lives in
> `unit_color_elements.csv`. `provider_fetched_at`, `provider_locale` (`en-us`),
> `source_commit`, `source_sha256`, and the policy-version counters remain.
>
> **Verification contract:** Mosaic Studio validates a received bundle by checking
> `schema_version == 2`, both CSV checksums against the manifest, the two row counts, the
> fixed column tuples, that every element `(unit_type, rebrickable_color_id)` resolves to a
> palette row, and that each color has exactly one `is_best` element. The producer ships
> `export_mosaic_snapshot.py --verify <bundle>`; the consumer's own test suite is the
> second gate (producer runbook step Q43).

## Migration note to add near the spec's version history

> Mosaic Studio reads v1 until a v2 bundle is promoted and the consumer parser is updated
> to (a) read `price_cents`/`currency` instead of parsing `notes`, and (b) source element
> IDs from `unit_color_elements.csv` instead of the `notes` blob. The v2 row set matches
> what v1 already exposed (buyable colors), so no row-filtering change is needed on
> migration. Until the parser is updated, the producer keeps emitting v1
> (`--schema-version 1`, the default).
