# BrickLink

Workspace for BrickLink API and marketplace integration.

Likely areas:

- Catalog items
- Color and part mappings
- Wanted lists
- Store inventory and pricing
- Orders and seller data, if needed

## Credentials

BrickLink uses four credential values:

- `BRICKLINK_CONSUMER_KEY`
- `BRICKLINK_CONSUMER_SECRET`
- `BRICKLINK_TOKEN_VALUE`
- `BRICKLINK_TOKEN_SECRET`

Real values belong in `secrets/.env`.

The BrickLink credential setup page may be seller-only. If your account is not registered as a seller, keep these values blank and use Rebrickable's `external_ids.BrickLink` data for part-number mapping until API access is available.

## Scripts

After credentials are set, run:

```bash
python3 providers/bricklink/smoke_test.py
```

The first smoke test fetches catalog item `PART 30377`.

To import a BrickLink wanted-list XML export:

```bash
python3 providers/bricklink/import_wanted_list.py "/path/to/Default Wanted List.xml"
```

This writes normalized JSON under `data/processed/bricklink/` by default. BrickLink max
prices of `-1.0000` are treated as unset and become `null`.

To map wanted-list part/color rows through Rebrickable to LEGO element IDs:

```bash
python3 providers/bricklink/map_wanted_list_rebrickable.py
```

The mapper reads `data/processed/bricklink/default-wanted-list.normalized.json`, fetches
Rebrickable color and part/color data, saves raw evidence under
`data/raw/rebrickable/wanted-list-mapping/`, and writes a mapping report under
`data/processed/bricklink/`.

After checking mapped LEGO element IDs against Pick a Brick, compare wanted-list max
prices to direct LEGO prices:

```bash
python3 providers/bricklink/compare_wanted_list_pick_a_brick.py
```

To generate readable CSV and Markdown reports:

```bash
python3 providers/bricklink/report_wanted_list_pick_a_brick.py
```

The report previews a configurable pricing policy without modifying the BrickLink XML.
By default, suggested max price is LEGO direct price minus one cent.
