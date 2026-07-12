# Wanted-List Price Guardrails Runbook

## 1. Audience & Scope

This runbook is for the repository owner operating with local provider credentials. It
refreshes the offline provider inputs for the wanted-list guardrails pipeline, runs the
pipeline, and imports the resulting updated wanted list into BrickLink manually.

Spec: `docs/product/spec-wanted-list-guardrails-mvp.md` (APPROVED 2026-07-11).
Execution plan: `CODEX-TASKS-WANTED-LIST.md`.

Live path status: **UNVERIFIED**. The commands document intended operation; agents do
not run live provider calls. There is no BrickLink API write-back anywhere in this
workflow — the final import is a manual upload of a generated XML file.

- [ ] After the first successful owner run of each live step below, replace its
      **UNVERIFIED** marker with **VERIFIED YYYY-MM-DD** and record evidence (terminal
      log or reviewed artifact path) in the same commit.

## 2. Prerequisites

Run from the `lego-apis` repository root on a clean, reviewed commit. Confirm Python
3.14.6 and the offline gates are green.

Create `secrets/.env` locally with:

```dotenv
REBRICKABLE_API_KEY=
```

The Rebrickable client requires `REBRICKABLE_API_KEY`. The Pick a Brick path uses an
unofficial, unauthenticated LEGO.com endpoint and requires no credential. Never print
or commit the key. This workflow uses the fixed locale `en-us` and the committed policy
`config/wanted-list-policy.json` (USD).

## 3. Export the wanted list from BrickLink (manual, UNVERIFIED)

- [ ] **UNVERIFIED**

In BrickLink: Want → wanted list → Download. Save the XML outside the repository or
under a gitignored path (it is personal data — never commit it). The pipeline opens it
read-only and never writes it.

## 4. Refresh the Rebrickable part-mapping report (live, UNVERIFIED)

- [ ] **UNVERIFIED**

Normalize the export, then map it (contacts Rebrickable):

```bash
UV_CACHE_DIR=.uv-cache uv run python providers/bricklink/import_wanted_list.py \
  path/to/wanted-list.xml
UV_CACHE_DIR=.uv-cache uv run python providers/bricklink/map_wanted_list_rebrickable.py \
  data/processed/bricklink/<stem>.normalized.json \
  --output data/processed/bricklink/<stem>.rebrickable-mapping.json
```

## 5. Refresh the watched-element Pick a Brick report (live, UNVERIFIED)

- [ ] **UNVERIFIED**

Derive the watch list from the mapping report's element IDs, then fetch (contacts the
unofficial LEGO.com endpoint):

```bash
UV_CACHE_DIR=.uv-cache uv run python - <<'PY'
import json, pathlib
report = json.loads(pathlib.Path(
    "data/processed/bricklink/<stem>.rebrickable-mapping.json").read_text(encoding="utf-8"))
watch = {"element_ids": report["summary"]["element_ids"]}
out = pathlib.Path("data/processed/bricklink/<stem>.watch-list.json")
out.write_text(json.dumps(watch, indent=2) + "\n", encoding="utf-8")
print(f"{len(watch['element_ids'])} watched elements -> {out}")
PY
UV_CACHE_DIR=.uv-cache uv run python providers/lego-com/pick-a-brick/report_watched_elements.py \
  --watch-list data/processed/bricklink/<stem>.watch-list.json
```

The report and audit land under
`data/processed/lego-com/pick-a-brick/watched-elements/`. Check the audit: every
watched ID should be `rows`, `zero_rows`, `not_available`, or `no_exact_match`;
investigate any `error` before proceeding.

## 6. Run the guardrails pipeline (offline, deterministic)

```bash
UV_CACHE_DIR=.uv-cache uv run python scripts/wanted_list_guardrails.py \
  --wanted-list path/to/wanted-list.xml \
  --part-mapping data/processed/bricklink/<stem>.rebrickable-mapping.json \
  --crosswalk outputs/mosaic-dataset-v2/color_id_crosswalk.csv \
  --watched-report data/processed/lego-com/pick-a-brick/watched-elements/<stem>.watch-list.report.json
```

Zero network. Outputs land in `outputs/wanted-list-guardrails/<source-stem>/`
(gitignored): `review.csv`, `updated-wanted-list.xml`, `mapping-audit.json`,
`run-summary.json`. Any stage error exits non-zero with no partial output directory.

If `outputs/mosaic-dataset-v2/color_id_crosswalk.csv` is absent locally, regenerate it
per the crosswalk section of `docs/product/mosaic-snapshot-runbook.md`.

## 7. Review and import into BrickLink (manual, UNVERIFIED)

- [ ] **UNVERIFIED** — spec §7 acceptance: one owner-verified live round-trip,
      recorded here with date + result.

1. Review `review.csv` row by row: every source row appears exactly once; check the
   `confidence`, `change`, and `explanation` columns; `ambiguous`/`unmapped`/`assumed`
   rows carry no suggestion and stay flagged for manual review.
2. Spot-check `mapping-audit.json` for lookup keys that returned nothing.
3. Import `updated-wanted-list.xml` into BrickLink **manually** (Want → Upload →
   Upload BrickLink XML format). Suggested rows carry the new `MAXPRICE` and
   `CONDITION` `N` with quantity left blank; all other rows are emitted unchanged, so
   the file is a complete replacement wanted list.
4. Confirm the source XML export was not modified (compare checksums if desired).

## 8. Failure handling

- Pipeline exit non-zero: read the `Guardrails pipeline failed:` message; fix the
  offending input and re-run. The pipeline fails closed — no partial outputs.
- Watched report and policy currency must agree; a mismatch is an input error, not a
  conversion opportunity.
- Elements missing from the watched report surface as `element_not_in_report` rows:
  regenerate the watch list from the current mapping report and re-fetch (§5).
