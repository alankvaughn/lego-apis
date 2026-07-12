# Scripts

Repeatable local commands for fetching, transforming, validating, or exporting data.

## Mosaic Studio Dataset Snapshot

Transform the existing processed unit-color availability report into a deterministic,
reviewable Mosaic Studio bundle without contacting providers:

```bash
uv run python scripts/export_mosaic_snapshot.py
```

The default output is `outputs/mosaic-dataset/`, containing `unit_palettes.csv` and
`manifest.json`. Refreshing provider data remains a separate explicit step.

Verify an exported or promoted bundle:

```bash
uv run python scripts/export_mosaic_snapshot.py --verify outputs/mosaic-dataset
```

## Wanted-List Price Guardrails

Suggest BrickLink wanted-list max-price updates from offline provider reports —
deterministic, zero network, fail-closed. The source XML is opened read-only and never
written; refreshing the provider inputs is a separate, owner-run live step
(`docs/product/wanted-list-runbook.md`).

```bash
uv run python scripts/wanted_list_guardrails.py \
  --wanted-list path/to/wanted-list.xml \
  --part-mapping data/processed/bricklink/default-wanted-list.rebrickable-mapping.json \
  --crosswalk outputs/mosaic-dataset-v2/color_id_crosswalk.csv \
  --watched-report data/processed/lego-com/pick-a-brick/watched-elements/watch.report.json
```

Stages: import (reuses `providers/bricklink/import_wanted_list.py` normalization), map
(part mapping + color crosswalk → confidence enum `exact`/`assumed`/`ambiguous`/
`unmapped`; crosswalk fan-out is ambiguous), price (join `exact` rows against the
watched-element report: `priced`/`not_buyable`/`element_not_in_report`), suggest
(policy from `config/wanted-list-policy.json`, integer cents only), emit.

Output directory (default `outputs/wanted-list-guardrails/<source-stem>/`, gitignored):

- `review.csv` — every input row exactly once, with confidence, change
  (`lower`/`raise`/`no_change`, or `set` when the source row had no max price), and a
  one-line explanation.
- `updated-wanted-list.xml` — complete BrickLink-importable wanted list; suggested rows
  carry the new MAXPRICE and CONDITION `N` with quantity left blank; all other rows are
  emitted unchanged.
- `mapping-audit.json` — per-row mapping outcome plus which lookup keys hit and which
  returned nothing.
- `run-summary.json` — input paths and sha256s, policy version, provider provenance,
  and row accounting.

Any stage error exits non-zero and leaves no partial output directory behind.
