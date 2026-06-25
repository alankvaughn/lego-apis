# Provider Data Reporting Principles

## Context

LEGO workflows in this workspace depend on combining data from multiple providers. A single
useful row may involve Rebrickable catalog data, LEGO Pick a Brick availability, BrickLink
wanted-list IDs, and local project concepts such as mosaic unit families.

Recent unit-color availability work showed two recurring risks:

- Provider IDs that look interchangeable are often not interchangeable.
- Reports that only show successful rows hide important evidence about what was queried,
  missing, or unavailable.

These principles should guide provider scripts, normalized outputs, and future UI data models.

## Identity Fields Must Stay Separate

Do not collapse distinct identifiers into one generic `part_id` field.

Prefer explicit fields such as:

```text
unit_type
item_no
alternate_item_nos
provider_fetch_id
lego_design_id
lego_element_id
rebrickable_part_num
rebrickable_color_id
bricklink_item_no
bricklink_color_id
```

Example: `3070` is the general square 1x1 tile item number, but Rebrickable color rows were
found under `3070b`. `4073` is a familiar round 1x1 plate item number, but Rebrickable color
rows were found under `6141`.

## Model Variant Families Explicitly

Planning tools often care about a conceptual part family, not one catalog row.

For example, `round_plate_1x1` may have a primary item number and multiple alternate item
numbers. Keep the family as a first-class object and preserve which source item numbers
contributed each row.

Useful fields:

```text
unit_type
item_no
alternate_item_nos
queried_item_nos
source_part_nums
```

## Separate Known, Mapped, And Buyable

Avoid treating "available" as one overloaded status.

Use separate state for:

```text
known_in_catalog
has_element_id
pab_available
pab_not_available
provider_missing
```

For planning and diagnostics, default to inclusive datasets: show all known candidates with
availability badges. Filtering to currently buyable rows should be an option, not the only
artifact.

## Require Exact Matches For Availability

LEGO Pick a Brick search can return nearby or fallback results. Only count a row as Pick a
Brick available when the returned element ID exactly matches the searched element ID and the
availability field is `AVAILABLE`.

Search fallback results may be useful diagnostics, but they are not proof that the searched
element is buyable.

## Preserve Provider Provenance

Every provider-derived row should carry enough metadata to explain where it came from and when
it was fetched.

Recommended fields:

```text
catalog_source
availability_source
fetched_at
locale
region
currency
source_part_nums
source_element_ids
raw_response_path
```

This matters because availability, price, region, and even provider response shape can change.

## Audit What Was Tried

Every provider report should make both successes and misses visible.

Main reports should show useful business rows, while source audit reports should show one row
per queried provider ID.

Recommended source audit columns:

```text
unit_type
item_no
role
provider
query_path
rebrickable_color_count
rebrickable_element_count
used_in_output
status
notes
```

This prevents ambiguity such as "was this alternate item number ignored, or did the provider
return zero rows?"

## Keep Raw Provider Responses

When practical, save raw provider responses alongside processed outputs. Raw responses make it
possible to inspect provider behavior later, rebuild normalized outputs, and debug changes in
API shape or catalog mappings.

Processed outputs should reference raw response paths when useful.

## Isolate Unstable Endpoints

LEGO Pick a Brick is accessed through LEGO's website GraphQL endpoint, not an official stable
public API. Keep this integration isolated, read-only by default, and easy to refresh or repair.

Do not put live provider calls inside tight UI or generation loops. Prefer a refresh script that
writes normalized artifacts for tools to consume.

## Report Shape Recommendation

For each provider-backed report, prefer at least two artifacts:

```text
<report-name>.json
<report-name>.csv
<report-name>-source-audit.csv
```

The JSON should retain nested details and provenance. The main CSV should be easy to inspect.
The source audit CSV should explain queried IDs, zero-result IDs, and provider misses.
