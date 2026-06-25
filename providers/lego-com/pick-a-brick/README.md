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
