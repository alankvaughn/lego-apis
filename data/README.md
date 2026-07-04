# Data

Local data workspace.

- `raw/` - original downloaded/exported payloads.
- `processed/` - normalized or transformed data.

Large data files should remain local unless intentionally added.

## Ownership

- `raw/` is owned by refresh scripts. Scripts may append or overwrite provider
  payloads; people do not edit them by hand, and raw data is never committed.
- `processed/` is owned by report scripts. Its contents are regenerable, are not
  hand-edited, and are never committed.
- Retain raw and processed data until a newer verified run supersedes it.
