# Identifier Mapping Observations

Last updated: 2026-06-16

This file should be updated from actual saved outputs, not inferred from documentation alone.

Current status: scaffold created, but no local LEGO image has been tested yet.

| Field | Direct Brickognize | Brickscope CLI | Useful for PAB/XML? | Notes |
|---|---:|---:|---:|---|
| BrickLink part ID | unknown | unknown | yes | Confirm with `data/raw/brickognize/brickognize_raw_response.json` and any future Brickscope CLI output. |
| BrickOwl link | unknown | unknown | maybe | Direct schema exposes `external_sites`; confirm real names and URL formats. BrickOwl API key is available for follow-up enrichment. |
| BrickOwl item ID | unknown | unknown | maybe | Do not infer from links until real Brickognize/Brickscope output is inspected. |
| Brickset set ID | unknown | unknown | maybe | Brickset details are available for follow-up set enrichment; only relevant when recognition yields set candidates. |
| BrickEconomy set/minifig number | n/a | n/a | no | Paid API is not planned; use only as optional manual valuation reference. |
| BrickAssist fields | unknown | unknown | unknown | Access model and output format are TBD; keep separate until real sample output exists. |
| Rebrickable part ID | unknown | unknown | yes | May require Rebrickable lookup; do not assume recognition response includes it. |
| LEGO element ID | unknown | unknown | yes | Likely needs enrichment beyond recognition output; confirm from real JSON. |
| Color | unknown | unknown | yes | OpenAPI has candidate color schema, but actual response placement needs confirmation. |
| Confidence score | unknown | unknown | no | Useful for review thresholds. Direct schema exposes item and bounding-box scores. |
| Bounding box | unknown | unknown | no | Direct schema exposes one `bounding_box`; confirm whether CLI preserves it in `--json`. |
| Multiple candidates | unknown | unknown | maybe | Direct schema exposes `items` array; confirm candidate count from real image. |

## Initial Recommendation

No final recommendation yet. The next decision should be made after one real image is tested both ways:

- Prefer direct Brickognize if raw output already contains useful identifiers and Brickscope hides detail.
- Prefer Brickscope CLI if `--json` is stable, sufficient, and easier to script.
- Prefer Brickscope MCP only when an agent needs callable tools over local images.
- Use BrickOwl enrichment if recognition output has useful BrickOwl links or IDs and BrickLink API access remains awkward.
- Use Brickset enrichment for recognized set candidates when set metadata, reviews, themes, or collection status matter.
- Do not build BrickEconomy enrichment unless paid API access becomes an intentional project decision.
- Keep BrickAssist experimental until its API/tool/export shape is known.
- Fork Brickscope only if a missing raw export, batch format, cache behavior, or enrichment hook blocks progress.
