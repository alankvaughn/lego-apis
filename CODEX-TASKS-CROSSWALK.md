# CODEX-TASKS-CROSSWALK — Color ID Crosswalk Exporter (Colors & Inventory Step 2)

Decision authority: `docs/product/spec-colors-inventory-integration.md` (**APPROVED**
owner 2026-07-07), §3.2.4 (crosswalk schema + early-ship rule) and §5 step 2, under
`docs/product/hardening-architecture-review.md` and the v2 spec. Operating rules,
do-not-stage list, canonical commands, rollback, and RULINGS format
(`CODEX-TASKS-CROSSWALK-RULINGS.md`): as `CODEX-TASKS-PHASE1.md`. Phase 1 Q1/Q4 and
Phase 2 Q1 standing principles apply.

This is **not** Phase 5 (shared-asset promotion stays reserved and blocked per
`CODEX-PLAN.md`). It is the first implementation slice of the colors & inventory track,
deliberately independent of schema v3 (spec §5: "Steps 2–3 deliberately do not wait on
v3").

## Purpose

Ship `color_id_crosswalk.csv` — the Rebrickable ↔ BrickLink color-identity fan-out table
(spec §3.2.4) — as an **extra sibling file in a v2 bundle** under the Q24 sibling-file
allowance. This unblocks mosaic-studio's Part B (BrickLink XML import), whose COLOR →
`rebrickable_color_id` mapping requires this file. The consumer amendment was accepted
2026-07-07 (`mosaic-studio/DECISIONS.md`), so both step-0 gates are recorded.

## Non-goals

Schema v3 (spec §5 step 4 — waits for a full promoted v2 cycle); any
`color_source_availability.csv` work; any BrickLink availability data path (OPEN-1
untouched); any live provider call (never — the runbook owns the live path; Codex works
from committed synthetic fixtures only); any edit to `scripts/export_mosaic_snapshot.py`
or its tests (spec §3.4 and the CLAUDE.md dataset contract rule — the crosswalk is a NEW
script precisely so the v1/v2 paths stay untouched); tie-breaking ambiguous fan-out
(spec §3.2.4 — the table stays a plain fan-out; ambiguity handling is the consumer's).

## Preconditions

1. Phase 4 closeout green on `main` (validated 2026-07-07: 56 tests, ruff, mypy, bandit,
   offline pre-commit, grep gates all pass).
2. Spec approved + consumer amendment accepted — both recorded 2026-07-07 (lego-apis
   `DECISIONS.md`; mosaic-studio `DECISIONS.md`). Satisfied.
3. Owner tag `pre-crosswalk` on the commit this work branches from.

Branch: `git switch -c crosswalk-exporter pre-crosswalk`

## Global do-not-stage list

As Phase 1. `git add <file>...` with explicit paths only; never `-A`, `-u`, or `.`.
No `uv.lock`/`pyproject.toml` change (no new dependency — stdlib + existing client only).

---

## Task 0 — Commit approved spec + companion docs + this file

Allowlist: `docs/product/spec-colors-inventory-integration.md`,
`docs/product/mosaic-studio-colors-inventory-amendment.md`, `DECISIONS.md`,
`CODEX-TASKS-CROSSWALK.md`

Commit these exactly as found in the working tree (the owner's approval edits and the
DECISIONS entry are already applied before handoff).

Commit: `docs: add approved colors & inventory spec and crosswalk tasks`

## Task 1 — Rebrickable colors fetch script (live path, never executed by Codex)

Allowlist: `providers/rebrickable/client.py`, `providers/rebrickable/fetch_colors.py`

1. Add `RebrickableClient.get_colors(page_size: int = 1000) -> dict` beside the existing
   methods: GET `/colors/` with `page_size`, following `next` pagination until exhausted,
   returning `{"results": [...]}` with all pages concatenated. Reuse the existing header
   and error behavior; do not modify existing methods.
2. Add `providers/rebrickable/fetch_colors.py` modeled on `fetch_set_inventory.py`
   (same env loading, error handling, and exit-code conventions):
   - writes raw payload to `data/raw/rebrickable/colors.json`;
   - writes processed projection to `data/processed/rebrickable/colors.json`: a JSON
     object `{"fetched_at": <ISO-8601 UTC>, "colors": [...]}` where each color keeps
     exactly `id`, `name`, `rgb`, `is_trans`, and `external_ids` verbatim;
   - `json.dumps(indent=2, sort_keys=True)` + trailing newline for the processed file.
3. No test executes this script's network path. A `main()`-level unit test is not
   required; the pure projection helper (raw payload → processed shape) must be a
   separate function and covered by a fixture test in Task 3.

Commit: `feat: add rebrickable colors fetch script`

## Task 2 — Crosswalk exporter script

Allowlist: `scripts/export_color_crosswalk.py`

New standalone script (do NOT touch `export_mosaic_snapshot.py`). CLI:
`--source` (default `data/processed/rebrickable/colors.json`), `--output`
(default `outputs/mosaic-dataset-v2/color_id_crosswalk.csv` — the sibling location).

1. Columns, exactly and in order (spec §3.2.4): `rebrickable_color_id`,
   `rebrickable_color_name`, `rgb`, `bricklink_color_id`, `bricklink_color_name`.
2. Row derivation, per source color:
   - no `external_ids["BrickLink"]` entry or empty `ext_ids` → zero rows (the color
     simply has no BrickLink mapping; not an error);
   - one row per member of `ext_ids`; `bricklink_color_name` = the first string of the
     positionally matching `ext_descrs` entry when present, else blank;
   - `rgb` normalized to 6-hex uppercase, no `#`.
3. Fan-out both directions is expected and emitted as-is — no deduplication beyond exact
   duplicate `(rebrickable_color_id, bricklink_color_id)` pairs (keep first, count
   duplicates) and **no tie-breaking**.
4. Fail-closed (`ExportError`-style, exit non-zero, no partial file): non-integer
   `id` or ext id; `rgb` that does not normalize to exactly 6 hex digits; duplicate pair
   with **conflicting** names.
5. Serialization: CRLF line endings, UTF-8, trailing newline — the v2 bundle CSV
   discipline, inherited (spec §3.2). Sort by `rebrickable_color_id`, then
   `bricklink_color_id` (spec §3.2.6). Output is fully deterministic given a fixed
   source file.
6. The sibling copy is **advisory** in a v2 bundle (spec §3.2.4): do not modify the v2
   manifest, and add the code comment recording that v2 `--verify` ignores extra
   siblings per review Q24.

Commit: `feat: add color id crosswalk exporter`

## Task 3 — Fixtures and tests

Allowlist: `fixtures/rebrickable-colors/README.md`,
`fixtures/rebrickable-colors/synthetic_colors.json`,
`fixtures/rebrickable-colors/expected_color_id_crosswalk.csv`,
`tests/test_export_color_crosswalk.py`

1. Synthetic-only fixture (review fixture policy — no live-captured data). Cover at
   minimum: a 1↔1 color; one Rebrickable → many BrickLink (fan-out); many Rebrickable →
   one BrickLink (the consumer's `ambiguous_color` case); a color with no BrickLink
   mapping (zero rows); a blank `ext_descrs` name; lowercase/`#`-prefixed rgb needing
   normalization.
2. Golden test: exporter over the synthetic fixture matches
   `expected_color_id_crosswalk.csv` **byte-for-byte** (CRLF included).
3. Failure tests: malformed rgb; non-integer ext id; conflicting duplicate pair.
4. Determinism test: two runs produce identical bytes; input order shuffled → same
   output.
5. Fetch-projection test (Task 1 helper): raw colors payload fixture → processed shape,
   no network.

Commit: `test: crosswalk golden, failure, and determinism coverage`

## Task 4 — Runbook section

Allowlist: `docs/product/mosaic-snapshot-runbook.md`

Add a "Crosswalk refresh" section after the existing refresh section, same style and
the same **UNVERIFIED** live-status checkbox pattern:

1. `uv run python providers/rebrickable/fetch_colors.py` (requires
   `REBRICKABLE_API_KEY`);
2. `uv run python scripts/export_color_crosswalk.py`;
3. copy `color_id_crosswalk.csv` into the promoted v2 bundle directory alongside the
   canonical trio; note it is advisory under Q24 until schema v3 makes it canonical,
   and that mosaic-studio's Part B import reads it from the bundle directory.

Commit: `docs: add crosswalk refresh runbook section`

## Closeout

Canonical gates as Phase 1 (pytest, ruff check, ruff format --check, mypy, bandit,
offline pre-commit with pip-audit network-optional), plus:

```bash
git diff pre-crosswalk --name-only | grep -E "^(data|outputs|secrets|docs/research)/" | grep -vE "^(data|secrets)/README\.md$"   # must be empty
git diff pre-crosswalk -- scripts/export_mosaic_snapshot.py tests/test_export_mosaic_snapshot.py tests/test_export_mosaic_snapshot_v2.py   # must be empty (spec §3.4)
git diff --unified=0 pre-crosswalk -- '*.py' '*.json' '*.csv' | grep '^+' | grep -iE "api[_-]?key=|token=|secret="   # must be empty
git diff --check
```

Session summary records: gates output, the two step-0 acceptance references
(lego-apis `DECISIONS.md` 2026-07-07; mosaic-studio `DECISIONS.md` 2026-07-07), and
that spec §5 step 3 (mosaic-studio Part B) becomes unblocked once this merges and a v2
bundle carrying the sibling crosswalk is promoted.
