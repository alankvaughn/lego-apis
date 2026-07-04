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
