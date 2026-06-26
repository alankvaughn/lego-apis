# Brickognize / Brickscope Notes

Last updated: 2026-06-16

## Source References

- Brickognize API docs: https://api.brickognize.com/docs
- Brickognize OpenAPI schema: https://api.brickognize.com/openapi.json
- Brickscope GitHub repo: https://github.com/NazarLysyi/brickscope
- Brickscope CLI docs: https://github.com/NazarLysyi/brickscope/blob/main/docs/cli.md
- Brickscope MCP listing: https://glama.ai/mcp/servers/NazarLysyi/brickscope
- Brickognize identify tool schema: https://glama.ai/mcp/servers/NazarLysyi/brickscope/tools/brickognize_identify

## Layer Distinction

```text
Brickognize API = direct recognition service
Brickscope CLI = local command-line wrapper around Brickognize/Rebrickable
Brickscope MCP = adapter that lets AI agents call LEGO recognition/catalog tools
Rebrickable API = structured catalog enrichment, requiring an API key for lookup tools
BrickOwl API = marketplace/catalog enrichment, requiring BRICKOWL_API_KEY
Brickset API = set metadata/collection enrichment, requiring BRICKSET_API_KEY and sometimes user auth
BrickEconomy = optional valuation reference; paid API not planned
BrickAssist = experimental assistant/tooling layer; access model TBD
```

MCP is a protocol/tool adapter. It exposes callable tools to agents; it is not a recognition model or a catalog database by itself.

## Brickognize API Observations

Observed from the OpenAPI schema:

- `GET /health/` checks API availability.
- `POST /predict/` identifies general LEGO items.
- `POST /predict/parts/` identifies parts.
- `POST /predict/sets/` identifies sets.
- `POST /predict/figs/` identifies minifigures.
- Recognition endpoints accept multipart form data with field name `query_image`.
- Response schema includes:
  - `listing_id`
  - `bounding_box`
  - `items`
  - item `id`
  - item `name`
  - item `img_url`
  - item `external_sites`
  - item `category`
  - item `type`
  - item `score`
- Bounding boxes include `left`, `upper`, `right`, `lower`, `image_width`, `image_height`, and `score`.
- Candidate colors are present in the OpenAPI component schemas, but actual placement in recognition responses needs confirmation with real output.
- The OpenAPI docs mark these recognition paths as legacy and deprecated, but still usable.

## Brickscope CLI Observations

Observed from Brickscope README and CLI docs:

```bash
npm install -g brickscope
npx brickscope --help
npx brickscope identify photo.jpg
npx brickscope identify photo.jpg --type part
npx brickscope identify box.jpg --type set
npx brickscope identify photo.jpg --type fig
npx brickscope identify photo.jpg --json
```

Known CLI commands:

- `brickscope health`
- `brickscope identify <images...>`
- `brickscope part <ids...>`
- `brickscope set <ids...>`
- `brickscope minifig <ids...>`
- `brickscope mcp`
- `brickscope config init`
- `brickscope config show`
- `brickscope config path`
- `brickscope config set <key> <value>`

Known identify options:

- `-t, --type <type>`: `general`, `part`, `set`, or `fig`
- `--json`: output raw JSON

Rebrickable API key appears required for lookup tools such as `part`, `set`, and `minifig`, but not for basic Brickognize recognition.

## BrickOwl API Notes

- 2026-06-16: User reported that a BrickOwl API key is now available locally.
- Expected local environment variable: `BRICKOWL_API_KEY`.
- Do not write the real key into notes, scripts, tracked config, or output files.
- Treat BrickOwl as an enrichment layer after recognition, not as the image recognizer.
- Brickognize may return BrickOwl external links in candidate `external_sites`; verify with real raw output before assuming URL or ID formats.
- BrickOwl may be useful as a BrickLink alternative for marketplace/catalog cross-reference if BrickLink API credentials remain unavailable.

## Brickset API Notes

- 2026-06-17: User reported that Brickset details are now available locally.
- Expected local environment variables:
  - `BRICKSET_API_KEY`
  - `BRICKSET_USERNAME`
  - `BRICKSET_PASSWORD`
- Do not write real Brickset credentials into notes, scripts, tracked config, or output files.
- Treat Brickset as a set-focused enrichment layer after recognition, not as an image recognizer.
- Brickset is likely useful after Brickognize returns a set candidate, especially for set metadata, themes, years, reviews, collection status, and related set database context.
- Brickset is probably less relevant for loose part identification unless it helps connect a recognized part to sets or collection workflows later.

## BrickEconomy Notes

- API reference: https://www.brickeconomy.com/api-reference
- User clarified on 2026-06-17 that they are not paying for BrickEconomy API access.
- Do not add BrickEconomy API credentials, smoke tests, or automated enrichment scripts unless this decision changes.
- Treat BrickEconomy as optional human-readable valuation context after recognition, not as an image recognizer or automated data dependency.
- Potentially useful manually after Brickognize returns a set or minifig candidate and the workflow needs current value, used/new estimates, forecast values, or market context.
- Poor fit for the first-pass PAB/XML path because it does not solve LEGO element IDs, loose part matching, or Pick a Brick availability.

## BrickAssist Notes

- Current repo status: `providers/brickassist/` exists as a workspace for notes and experiments.
- Current access model: TBD.
- Treat BrickAssist as experimental until there is a concrete API, data export, local tool, or documented workflow to test.
- Do not make BrickAssist part of the recognition baseline yet.
- Useful next evidence would be one of:
  - official docs or repository URL
  - credential/API key requirements
  - sample request/response
  - exported catalog/matching data
  - a local CLI or MCP server command
- If BrickAssist provides matching logic, it may become a comparison layer after Brickognize/Brickscope output is captured.
- If it provides catalog data, compare it against Rebrickable, BrickOwl, and Brickset rather than replacing them prematurely.

## Brickscope MCP Tool Names

Observed from Glama listing:

- `brickognize_health`
- `brickognize_identify`
- `brickognize_identify_part`
- `brickognize_identify_set`
- `brickognize_identify_fig`

The general MCP `brickognize_identify` tool accepts:

- `imagePath`: absolute path to a local JPEG, PNG, or WebP image.
- `includeRaw`: include the raw Brickognize API response for debugging.

## Local Test Image Paths Used

No local LEGO image has been tested yet. Put candidate images under:

```text
fixtures/images/
```

Then record exact paths here after running tests.

## Local Environment Checks

- 2026-06-16: `python3 -m py_compile lego-toolbox/scripts/test_brickognize_direct.py` passed before toolbox retirement.
- 2026-06-16: Direct script missing-image check failed clearly with `ERROR: image does not exist`.
- 2026-06-16: Brickscope wrapper missing-image check failed clearly with `ERROR: image does not exist`.
- 2026-06-16: `npx -y brickscope --help` could not run because `npx` was not found on PATH.
- 2026-06-16: `node` and `npm` were also not found on PATH.

## Raw JSON Response Examples

No raw recognition response captured yet. Expected direct API output path:

```text
data/raw/brickognize/brickognize_raw_response.json
```

Former Brickscope CLI output path before toolbox retirement:

```text
lego-toolbox/output/brickscope_cli_output.txt
```
