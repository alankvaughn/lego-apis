# Pick a Brick

Research and implementation area for LEGO Pick a Brick.

Useful notes to capture here:

- Endpoints and request examples
- Region, language, and currency parameters
- Element IDs, design IDs, color IDs, and names
- Availability and shipping behavior
- Rate limits or access constraints observed during testing

## Unit Color Availability

Generate a current color report for common 1x1 mosaic units:

```bash
python3 providers/lego-com/pick-a-brick/report_unit_color_availability.py
```

The report uses Rebrickable to map part/color rows to LEGO element IDs, then checks LEGO
Pick a Brick availability for each element ID. Rows are included even when Pick a Brick has
no exact available match, so the output shows both what was considered and what is currently
direct-buyable from LEGO. It writes:

- `data/processed/lego-com/pick-a-brick/unit-color-availability.json`
- `data/processed/lego-com/pick-a-brick/unit-color-availability.csv`

Default units:

| Unit | Item no. | Alternate item nos. |
| --- | --- | --- |
| 1x1 round plate | `4073` | `6141`, `15570`, `30057`, `34823`, `39799`, `44325`, `51809`, `54003` |
| 1x1 square plate | `3024` | `28554`, `30008`, `63326` |
| 1x1 square tile | `3070` | `3070b`, `30039`, `35403`, `39727`, `53836`, `112412`, `113480` |
| 1x1 round tile | `98138` | `35380`, `35381`, `39797` |
| 1x1 cheese slope, Slope 30 1 x 1 x 2/3 | `54200` | `18862`, `33847`, `35338`, `50746`, `63290`, `113476` |

To fetch one unit type:

```bash
python3 providers/lego-com/pick-a-brick/report_unit_color_availability.py \
  --unit-type cheese_slope_1x1
```

To output only exact currently available Pick a Brick rows:

```bash
python3 providers/lego-com/pick-a-brick/report_unit_color_availability.py \
  --available-only
```

## Watched Elements

Report current Pick a Brick availability and price for an explicit watch list of LEGO
element IDs. This is the shared PaB price source for the wanted-list guardrails pipeline
(`scripts/wanted_list_guardrails.py`) and the element-enrichment interface; both consume
the processed report offline.

```bash
python3 providers/lego-com/pick-a-brick/report_watched_elements.py \
  --watch-list path/to/watch-list.json
```

The watch list is a JSON object: `{"element_ids": ["300126", "4211436"]}`. Malformed
watch lists (non-string, empty, padded, or duplicate IDs) fail closed with no output
written. Every watched element gets a record in the report — "not buyable" and
"zero rows" are answers, not omissions. It writes, by default under
`data/processed/lego-com/pick-a-brick/watched-elements/`:

- `<stem>.report.json` — one record per watched element: `element_id`, `pab_available`
  (exact match and currently `AVAILABLE`), `price_cents` + `currency` when the provider
  returned typed money, locale, and record-level provenance; report-level
  `provider_fetched_at`, locale, and the watch-list sha256.
- `<stem>.audit.json` — per-query result taxonomy (`rows`, `zero_rows`,
  `no_exact_match`, `not_available`, `error`), so misses are auditable.

This is a live-path script: it is operated by a human via
`docs/product/wanted-list-runbook.md`, never by agent-executed tasks or tests. The
report/audit builders are pure and covered by `tests/test_report_watched_elements.py`
from synthetic payloads.
