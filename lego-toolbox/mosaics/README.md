# LEGO Mosaics

Tools for turning source images into LEGO mosaic build assets.

This folder is a fresh implementation based on the older `lego_mosaic_app` prototype. The old Flask app is treated as reference material only; this version centers the reusable mosaic engine, a command-line workflow, and a local private web studio.

## What It Generates

- `mosaic_numbered.png` - stud-by-stud mosaic with palette numbers.
- `mosaic_clean.png` - the same mosaic without numbers.
- `palette.png` - numbered color key.
- `parts_list.csv` - color quantity list.
- `chunk_XX_YY.png` - numbered build chunks, usually 16x16.
- color-quality diagnostics CSVs and heatmaps for match error and source-cell noise.
- `manifest.json` - machine-readable output summary.

Generated files should go under `lego-toolbox/output/mosaics/`, which is local output and should not be committed.

## Quick Start

Run the local private web app:

Double-click `Launch Mosaic Studio.command`, or run:

```bash
uv run python lego-toolbox/mosaics/serve.py
```

Then open:

```text
http://127.0.0.1:8765
```

If that port is busy:

```bash
MOSAIC_STUDIO_PORT=8766 uv run python lego-toolbox/mosaics/serve.py
```

The app serves a static frontend and a small FastAPI backend from your machine. Generated files are written under `lego-toolbox/output/mosaics/app/`.

Projects can be saved from the header as `.mosaic.json` files. A project captures the source image data, current settings, selected colors, and latest generated result links. Load the project file later to restore the workspace, then generate again if you want fresh output files.

Use `Preview` for faster iteration; it renders smaller stud images while keeping your full settings intact. Use `Generate` when you want export-quality output. The Composition controls let you zoom into the source image and choose the horizontal/vertical focus before the mosaic is resized.

Each generated mosaic includes `build_sheets.pdf`, a printable packet with overview, palette, parts list, and chunk pages.

The Mosaic Unit control filters the available palette by part type. The default unit palette is generated from the Pick a Brick availability handoff for 1x1 round plates, 1x1 square plates, 1x1 round tiles, 1x1 square tiles, and 1x1 cheese slopes. Opaque Pick a Brick-available colors are included by default; transparent and special-finish colors are opt-in.

Color matching defaults to perceptual CIE Lab Delta E 76 distance. RGB distance is still available in the UI and CLI for comparison when a generated choice looks surprising. The Color Quality tab and diagnostics CSVs report the active model plus RGB comparison fields, near misses, tiny color counts, noisy source cells, and advisory recommendations for colors worth reviewing.

Palette-space maps are an exploratory diagnostic rather than a first-class app feature. The current local experiments use a Lab `a*`/`b*` projection to show where LEGO colors are dense, where selected unit types have sparse coverage, and where nearest-neighbor matching can get sticky around important anchors such as Sand Blue, dark blues, dark greens, and purple-adjacent colors. Generated map images live under `lego-toolbox/output/mosaics/app/color_space/` and should stay local output, not source-controlled documentation assets.

You can optionally load a local inventory CSV before generating. The first supported shape is intentionally small:

```csv
unit_type,color_name,rgb,quantity,source,notes
round_plate_1x1,Bright Red,C91A09,250,manual,
cheese_slope_1x1,White,FFFFFF,400,manual,
```

After generation, the Inventory tab compares needed colors against that CSV for the selected unit type. A sample is available at `data/sample_inventory.csv`.

Project mode can be set to Lenticular planning. This currently supports two source-view images with pre-distorted view-grid previews, returns striping estimates, angle-based horizontal pre-distortion guidance, and warnings for the selected output size. The current build output stitches two independently mapped view grids into one physical build grid.

The next UX priority is guided crop and composition. Real-card test images showed that full-card text, borders, and small printed details can dominate the palette and build map unless the app helps choose a subject-focused crop, shows expected output height, and warns when the source has too much fine detail for the selected size.

## Lenticular Vocabulary

Use these terms when thinking about or describing the lenticular workflow:

- Source view: one input image intended to be seen from one viewing angle.
- Target view grid: the normal grid for one view, such as 32 x 32 cells.
- Pre-distorted view grid: a source view that has been horizontally resampled into the target view grid before LEGO color matching. It is still 32 x 32 in the app, but its source sampling is not square.
- Horizontal scale: the numeric calibration value for that pre-distortion. A 75% horizontal scale means the source is sampled as if it were narrowed before being spread across the full target view grid.
- Stitched physical build: the final LEGO build made by alternating strips from each mapped view grid.
- Physical build grid: the actual LEGO grid you build. Two vertical 32 x 32 source views become a 64 x 32 physical build grid.

Avoid using "padding" or "fill columns" for the intended lenticular workflow. If side columns appear after pre-distortion, that means the app has produced a source-prep artifact, not a correct target view grid. "Compression" can still be a useful casual shorthand, but the more precise term here is horizontal pre-distortion.

Run the CLI directly:

```bash
python lego-toolbox/mosaics/cli.py path/to/image.jpg --width 48 --max-colors 12
```

Useful options:

```bash
python lego-toolbox/mosaics/cli.py path/to/image.jpg \
  --output-dir lego-toolbox/output/mosaics \
  --width 64 \
  --max-colors 16 \
  --selected-color Black \
  --selected-color White \
  --selected-color Bright Red
```

## Current Color Source

`data/available_colors.csv` is a small legacy seed catalog copied from the old prototype. The active unit-aware app palette is `data/unit_palettes.csv`, generated from `data/processed/lego-com/pick-a-brick/unit-color-availability.csv`.

The legacy seed catalog is intentionally simple:

- `lego_name`
- `rebrickable_name`
- `rgb`

The current unit palette uses Pick a Brick availability rows from the handoff in `docs/product/unit-color-availability-handoff.md`. A later normalized color source should preserve the same unit-aware behavior while adding richer provider IDs, availability history, and inventory integration.

## Design Notes

The core API is in `mosaic.py`:

- `MosaicOptions` defines generation settings.
- `load_color_catalog()` reads the color catalog.
- `generate_mosaic()` creates all build assets and returns a structured `MosaicResult`.

The implementation keeps file paths explicit. It does not write inside the source app directory, and it does not depend on Flask.

## Local App Architecture

- `serve.py` starts the private local server on `127.0.0.1:8765`.
- `api.py` exposes health, color catalog, and mosaic generation endpoints.
- `static/` contains the no-build frontend.
- The browser sends images to the local API as base64 JSON, so the app does not need multipart upload dependencies.
- Outputs are served from the ignored `lego-toolbox/output/mosaics/app/` directory.

## Roadmap

See `docs/best-in-class-assessment.md` for the larger product and architecture assessment. See `docs/inventory-and-color-strategy.md` for the palette/inventory default and color matching recommendations.
