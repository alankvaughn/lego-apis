# Rebrickable Colors Fixture

This fixture is synthetic test data for the color crosswalk exporter. It was authored
by hand for repository tests and is not copied from Rebrickable, BrickLink, or any other
provider response.

## Shape

`synthetic_colors.json` uses the processed colors shape produced by
`providers/rebrickable/fetch_colors.py`:

```json
{
  "fetched_at": "2026-07-07T00:00:00Z",
  "colors": []
}
```

Each color keeps only `id`, `name`, `rgb`, `is_trans`, and `external_ids`.

## Coverage

- one-to-one Rebrickable to BrickLink color mapping;
- one Rebrickable color mapped to multiple BrickLink IDs;
- multiple Rebrickable colors mapped to the same BrickLink ID;
- a color with no BrickLink mapping;
- blank BrickLink description handling;
- lowercase and `#`-prefixed RGB normalization;
- exact duplicate pair de-duplication.

The fixture contains no credentials, tokens, personal data, or live provider payloads.
