# Unit Color Availability Handoff

## Goal

Build and maintain a LEGO 1x1 unit color availability dataset for mosaic and planning work.

The dataset should answer:

- Which colors are known for each target unit family in Rebrickable?
- Which LEGO element IDs exist for each part/color?
- Which of those element IDs are currently available on LEGO Pick a Brick?
- Which colors were considered but are not currently Pick a Brick available?

## Target Unit Families

Use these primary item numbers and alternate item numbers.

| Unit type | Item no. | Alternate item nos. |
| --- | --- | --- |
| `round_plate_1x1` | `4073` | `6141`, `15570`, `30057`, `34823`, `39799`, `44325`, `51809`, `54003` |
| `square_plate_1x1` | `3024` | `28554`, `30008`, `63326` |
| `square_tile_1x1` | `3070` | `3070b`, `30039`, `35403`, `39727`, `53836`, `112412`, `113480` |
| `round_tile_1x1` | `98138` | `35380`, `35381`, `39797` |
| `cheese_slope_1x1` | `54200` | `18862`, `33847`, `35338`, `50746`, `63290`, `113476` |

## Current Implementation

The current script is:

```text
providers/lego-com/pick-a-brick/report_unit_color_availability.py
```

It performs this flow:

1. Query Rebrickable `parts/{part_num}/colors/` for each primary and alternate item number.
2. Aggregate and dedupe rows by unit family and Rebrickable color ID.
3. Extract LEGO element IDs from Rebrickable color rows.
4. Query LEGO Pick a Brick `searchElements` by element ID.
5. Output JSON and CSV artifacts.

Generated output paths:

```text
data/processed/lego-com/pick-a-brick/unit-color-availability.json
data/processed/lego-com/pick-a-brick/unit-color-availability.csv
```

Rows not available on Pick a Brick are included by default. Those rows retain Rebrickable
color, source part, and element information where present, but Pick a Brick-specific fields
are blank and `availability` is `NOT_AVAILABLE`.

## How Availability Is Determined

Availability is determined via LEGO Pick a Brick.

The script first uses Rebrickable for catalog mapping:

- part/color rows
- Rebrickable color IDs and names
- LEGO element IDs attached to those part/color rows

Then it queries LEGO Pick a Brick for each LEGO element ID. A row is counted as Pick a Brick
available only when LEGO returns:

```text
exact_match == true
availability == AVAILABLE
```

This means the final report is not just "exists in Rebrickable." It distinguishes:

- known in Rebrickable and currently direct-buyable from LEGO
- known in Rebrickable but not currently direct-buyable from LEGO
- known in Rebrickable but lacking a usable LEGO element ID

## Latest Generated Dataset

Latest run summary:

```text
334 considered Rebrickable color rows
262 Pick a Brick available rows
72 not Pick a Brick available rows
```

Pick a Brick available rows by unit:

```text
square_tile_1x1: 51
round_tile_1x1: 57
cheese_slope_1x1: 53
square_plate_1x1: 52
round_plate_1x1: 49
```

## Alternate Item Number Finding

The alternate item numbers were added to the query list, but most did not expand the generated
dataset because Rebrickable returned zero color rows for them from `parts/{part}/colors/`.

Only these queried item numbers returned color rows:

```text
6141: 67
3024: 76
3070b: 66
98138: 64
54200: 61
```

All other supplied primary or alternate item numbers returned `0` color rows from that
Rebrickable endpoint in the latest run. They were considered, but they did not appear in
`source_part_nums` because they contributed no source color rows.

## How To Run

From the repo root:

```bash
python3 providers/lego-com/pick-a-brick/report_unit_color_availability.py
```

To output only exact currently available Pick a Brick rows:

```bash
python3 providers/lego-com/pick-a-brick/report_unit_color_availability.py --available-only
```

To fetch one unit type:

```bash
python3 providers/lego-com/pick-a-brick/report_unit_color_availability.py \
  --unit-type cheese_slope_1x1
```

Tests:

```bash
uv run pytest tests/test_normalization.py -q
```

## Suggested Next Improvement

Make zero-result alternates auditable in the generated artifacts.

Recommended JSON summary fields:

```text
queried_item_nos
item_nos_with_rebrickable_colors
item_nos_with_no_rebrickable_colors
```

Recommended additional CSV:

```text
data/processed/lego-com/pick-a-brick/unit-color-availability-source-audit.csv
```

Suggested columns:

```text
unit_type,item_no,role,rebrickable_color_count,rebrickable_element_count,used_in_output
```

This would make it clear that the alternate item numbers were checked even when they returned
zero Rebrickable color rows.

## Caveats

LEGO Pick a Brick data comes from LEGO's internal/public GraphQL endpoint used by the website,
not from an official stable public API. Treat the endpoint and fields as subject to change.

Rebrickable is used for catalog color and element mapping. LEGO Pick a Brick is used for
current direct-buy availability and price.
