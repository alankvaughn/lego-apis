# Mosaic Snapshot Refresh and Promotion Runbook

## 1. Audience & Scope

This runbook is for the repository owner operating with local provider credentials. It
refreshes the LEGO unit-color report, exports the reviewed Mosaic Studio snapshot, and
promotes that snapshot to the standalone consumer repository.

Live refresh status: **UNVERIFIED**. The commands document intended operation; Codex
does not run live provider calls.

- [ ] After the first successful owner smoke test, replace **UNVERIFIED** above with
      **VERIFIED YYYY-MM-DD** and record evidence (terminal log or reviewed artifact
      path) in the same commit.

## 2. Prerequisites

Run from the `lego-apis` repository root on a clean, reviewed commit. Confirm Python
3.14.6 and the offline gates are green.

Create `secrets/.env` locally with:

```dotenv
REBRICKABLE_API_KEY=
```

The Rebrickable client requires `REBRICKABLE_API_KEY`. The Pick a Brick client uses an
unofficial, unauthenticated LEGO.com endpoint and requires no credential. Never print or
commit the key. This workflow uses the fixed locale `en-us`.

Confirm the standalone consumer exists at `../mosaic-studio/` and its tests pass before
replacing data.

## 3. Refresh (Live, UNVERIFIED)

This step contacts Rebrickable and the unofficial LEGO.com Pick a Brick GraphQL
endpoint:

```bash
UV_CACHE_DIR=.uv-cache uv run python \
  providers/lego-com/pick-a-brick/report_unit_color_availability.py \
  --locale en-us
```

Expected processed outputs:

```text
data/processed/lego-com/pick-a-brick/unit-color-availability.json
data/processed/lego-com/pick-a-brick/unit-color-availability.csv
data/processed/lego-com/pick-a-brick/unit-color-availability-audit.json
```

Request and network exceptions are fail-fast. An aborted refresh emits no main report
or audit file for that run; a missing audit file means the run failed, not that nothing
was queried. Do not promote after an error.

## Crosswalk Refresh (Live, VERIFIED 2026-07-09)

This step contacts Rebrickable to refresh the color catalog used for
`color_id_crosswalk.csv`. It is independent of schema v3 and may be promoted as an
advisory sibling file in a schema v2 bundle under review Q24.

- [x] Owner smoke test passed 2026-07-09 (Alan Vaughn, local machine). Evidence:

  ```text
  alanvaughn@Alans-MacBook-Pro lego-apis % UV_CACHE_DIR=.uv-cache uv run python providers/rebrickable/fetch_colors.py
  UV_CACHE_DIR=.uv-cache uv run python scripts/export_color_crosswalk.py
  Fetched colors: 275
  Raw colors: /Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Projects/active/lego-apis/data/raw/rebrickable/colors.json
  Processed colors: /Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Projects/active/lego-apis/data/processed/rebrickable/colors.json
  Exported 216 color crosswalk rows to /Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Projects/active/lego-apis/outputs/mosaic-dataset-v2/color_id_crosswalk.csv
  ```

  Artifact path: `outputs/mosaic-dataset-v2/color_id_crosswalk.csv` (216 data rows,
  header + 217 lines total; local-only, not committed per `secrets/`, `data/`,
  `outputs/` being ignored).

```bash
UV_CACHE_DIR=.uv-cache uv run python providers/rebrickable/fetch_colors.py
```

Expected outputs:

```text
data/raw/rebrickable/colors.json
data/processed/rebrickable/colors.json
```

Export the crosswalk into the staged v2 bundle directory:

```bash
UV_CACHE_DIR=.uv-cache uv run python scripts/export_color_crosswalk.py
```

Expected output:

```text
outputs/mosaic-dataset-v2/color_id_crosswalk.csv
```

When promoting a v2 bundle for Mosaic Studio Part B, copy the crosswalk beside the
canonical trio:

```bash
cp outputs/mosaic-dataset-v2/color_id_crosswalk.csv \
  ../mosaic-studio/data/color_id_crosswalk.csv
```

Until schema v3 makes `color_id_crosswalk.csv` canonical, it is advisory: do not edit
the v2 manifest to include it, and do not treat its presence as changing v2
`--verify`. Mosaic Studio's BrickLink XML import reads the file from the promoted
bundle directory when available.

## 4. Export

Choose and record one timezone-aware UTC timestamp. Reuse the exact value for every
rerun of this promotion:

```bash
EXPORTED_AT="YYYY-MM-DDTHH:MM:SS+00:00"
UV_CACHE_DIR=.uv-cache uv run python scripts/export_mosaic_snapshot.py \
  --source data/processed/lego-com/pick-a-brick/unit-color-availability.json \
  --output-dir outputs/mosaic-dataset \
  --exported-at "$EXPORTED_AT"
```

With the same source file, Git state, and `--exported-at` value,
`unit_palettes.csv` and `manifest.json` must be byte-identical across exports.

## 5. Review Checkpoints

Do not promote until each checkpoint passes:

- Compare `source_row_count` and `exported_row_count` in the new manifest with the
  previously committed Mosaic Studio manifest. Explain every material delta.
- Review added, removed, and reordered palette rows.
- Review every finish classification and any change to `available_by_default`.
- If export fails on an unknown finish, stop. Classify the new Rebrickable name in the
  producer's versioned finish mapping, add tests, and bump `finish_policy_version`
  through a separately reviewed change. Never assign a silent default.
- Inspect the audit summary. Investigate every `zero_rows` or `error` entry and confirm
  the per-query records explain the count.
- Confirm the audit's `source_report.sha256` matches the refreshed report and the
  manifest's `source_sha256`.
- Confirm the manifest `source_commit` is the clean producer commit intended for
  promotion.

## 6. Verify & Promote

Verify the staging bundle before copying:

```bash
UV_CACHE_DIR=.uv-cache uv run python scripts/export_mosaic_snapshot.py \
  --verify outputs/mosaic-dataset
```

Copy only the reviewed contract files:

```bash
cp outputs/mosaic-dataset/unit_palettes.csv ../mosaic-studio/data/unit_palettes.csv
cp outputs/mosaic-dataset/manifest.json ../mosaic-studio/data/manifest.json
```

Review the consumer diff, then run its full suite:

```bash
cd ../mosaic-studio
UV_CACHE_DIR=.uv-cache uv run pytest tests/ -q
```

Commit the producer workflow change and the consumer snapshot in their respective
repositories. The Mosaic Studio commit message or body must reference the manifest's
`source_commit`; the producer-side review must reference the consumer commit. Do not
create runtime imports or links between repositories.

## Schema v2 Promotion

Schema v1 remains the default export until one complete schema v2 promotion cycle has
passed review. For a v2 promotion, pin the timestamp as above and compare against the
consumer's currently committed v2 bundle:

```bash
UV_CACHE_DIR=.uv-cache uv run python scripts/export_mosaic_snapshot.py \
  --schema-version 2 \
  --source data/processed/lego-com/pick-a-brick/unit-color-availability.json \
  --output-dir outputs/mosaic-dataset-v2 \
  --exported-at "$EXPORTED_AT" \
  --diff-against ../mosaic-studio/data
```

Review `diff-summary.json` before promotion. Every palette and element addition or
removal, finish reclassification, and price change must be understood and accepted.
Check the manifest's `excluded_row_count` against the expected non-buyable population
as a sanity check on the buyable-only filter.

Unknown-finish handling is unchanged: stop, have the owner add the Rebrickable name to
the producer's classification, add coverage, and bump `finish_policy_version`. Do not
promote a guessed classification.

Verify the v2 staging bundle:

```bash
UV_CACHE_DIR=.uv-cache uv run python scripts/export_mosaic_snapshot.py \
  --verify outputs/mosaic-dataset-v2
```

Copy both CSVs and the manifest to the consumer; `diff-summary.json` is a review
artifact, not part of the promoted bundle:

```bash
cp outputs/mosaic-dataset-v2/unit_palettes.csv ../mosaic-studio/data/unit_palettes.csv
cp outputs/mosaic-dataset-v2/unit_color_elements.csv \
  ../mosaic-studio/data/unit_color_elements.csv
cp outputs/mosaic-dataset-v2/manifest.json ../mosaic-studio/data/manifest.json
cd ../mosaic-studio
UV_CACHE_DIR=.uv-cache uv run pytest tests/ -q
```

Commit the producer and consumer changes in their respective repositories. The
consumer commit must reference the manifest's `source_commit`, and the producer review
must reference the consumer commit. To roll back, revert the consumer snapshot commit;
the prior two CSVs and manifest remain together in Git history. Re-run the Mosaic
Studio tests after reverting.

## 7. Rollback

If the promoted snapshot is rejected or causes a regression, revert the Mosaic Studio
snapshot commit. The prior `unit_palettes.csv` and `manifest.json` remain recoverable
from that repository's Git history. Re-run Mosaic Studio tests after the revert. Do not
repair a promoted bundle by editing generated files manually.

## 8. Known Risks

- The Pick a Brick endpoint is unofficial and may change or disappear without notice.
- Processed reports and staging outputs use overwrite semantics.
- A local crash can leave partial raw, processed, or staging files; this accepted v1
  risk makes verification mandatory before promotion.
- Request failures are fail-fast. No main report or audit is emitted for the failed
  run, so absence of an audit is a failure signal rather than a zero-query result.
- `pip-audit` requires network access and is optional in the authoritative offline
  gate. Run the full dependency audit periodically from an owner-controlled networked
  environment.
