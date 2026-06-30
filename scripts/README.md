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
