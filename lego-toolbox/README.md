# LEGO Recognition Toolbox

Small local toolbox for testing LEGO part, set, and minifigure recognition with:

- Brickognize API as the direct recognition service.
- Brickscope CLI as a local wrapper around Brickognize/Rebrickable.
- Brickscope MCP as an optional tool adapter for agents.
- Rebrickable API only when structured catalog enrichment is needed.
- Mosaic generation tools for image-to-LEGO build planning.

This directory is intentionally small. The current milestone is to test one local image through both direct Brickognize and Brickscope CLI, save raw outputs, then decide which layer is worth building on.

## Layout

```text
docs/
  brickognize-brickscope-notes.md
  identifier_mapping_observations.md
mosaics/
  cli.py
  mosaic.py
  data/available_colors.csv
  docs/best-in-class-assessment.md
scripts/
  test_brickognize_direct.py
  test_brickscope_cli.sh
samples/
  README.md
  images/
output/
  brickognize_raw_response.json
  brickscope_cli_output.txt
  normalized_candidates.jsonl
```

## Quick Start

Put a LEGO image in `samples/images/`, then run:

```bash
python3 lego-toolbox/scripts/test_brickognize_direct.py lego-toolbox/samples/images/YOUR_IMAGE.jpg
lego-toolbox/scripts/test_brickscope_cli.sh lego-toolbox/samples/images/YOUR_IMAGE.jpg part
```

Use `part`, `set`, `fig`, or `general` as the Brickscope type.

Brickscope CLI testing requires Node.js/npm because it runs through `npx`.

## Mosaics

Generate mosaic build assets from an image:

```bash
python lego-toolbox/mosaics/cli.py path/to/image.jpg --width 48 --max-colors 12
```

See `mosaics/README.md` for the full workflow and roadmap.
