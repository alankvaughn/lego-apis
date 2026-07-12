# CODEX-TASKS-WANTED-LIST — Wanted-List Price Guardrails MVP

Decision authority: `docs/product/spec-wanted-list-guardrails-mvp.md` (**APPROVED**
owner 2026-07-11, all §5 points ruled — see `DECISIONS.md` 2026-07-11), under
`docs/product/hardening-architecture-review.md` and the roadmap's "Wanted List Update
Rules To Preserve". Operating rules, do-not-stage list, canonical commands, rollback,
and RULINGS format (`CODEX-TASKS-WANTED-LIST-RULINGS.md`): as
`docs/archive/codex-tasks/CODEX-TASKS-PHASE1.md`. Phase 1 Q1/Q4 and Phase 2 Q1 standing
principles apply.

## Purpose

Ship the repo's first buying decision output (roadmap "Early MVP Shape"): given a
BrickLink wanted-list XML export plus owner-refreshed offline provider reports, emit
suggested max-price updates with explanations — a review CSV, a BrickLink-importable
updated XML, and a mapping-audit artifact — deterministically and with zero network.

The prototype chain in `providers/bricklink/` (import → map → compare → report) is
**reference material** (spec §8): behavior to learn from, not code to ship. It stays
untouched except where a task explicitly imports from it.

## Non-goals

BrickLink API write-back or automated purchasing; marketplace price history; the
localhost review UI (deferred, requirements preserved in roadmap); clearance-set
evaluation (next consumer of the same stages); any live provider call by Codex (never —
the runbook owns the live path; work from committed synthetic fixtures only); any edit
to `scripts/export_mosaic_snapshot.py` or its tests (CLAUDE.md dataset-contract rule);
any edit to `providers/lego-com/pick-a-brick/report_unit_color_availability.py` (the
watched-element script is a sibling, not a refactor of it); any colors-inventory v3
work.

## Preconditions

1. `main` green (pytest, ruff, mypy, bandit, offline pre-commit) at the branch point.
2. Spec promoted + rulings recorded in `DECISIONS.md` — done 2026-07-11.
3. Owner tag `pre-wanted-list` on the commit this work branches from.

Branch: `git switch -c wanted-list-guardrails pre-wanted-list`

## Global do-not-stage list

As Phase 1. `git add <file>...` with explicit paths only; never `-A`, `-u`, or `.`.
No new dependency: stdlib + defusedxml + existing clients only, so no
`uv.lock`/`pyproject.toml` change is expected; if one seems required, stop and file a
RULINGS question.

---

## Task 1 — Watched-element PaB report script (OPEN-1; live path, never executed by Codex)

Allowlist: `providers/lego-com/pick-a-brick/report_watched_elements.py`,
`providers/lego-com/pick-a-brick/README.md`

New sibling script modeled on `report_unit_color_availability.py`'s decomposition (pure
builders separated from fetching) and on `search_elements.py`'s element search + 
normalization helpers (import them via the same mechanism
`tests/test_unit_color_availability_audit.py` uses for this dashed directory).

1. Input: a watch-list JSON file — `{"element_ids": ["300126", ...]}` — path via
   `--watch-list`. This shape is deliberately the element-enrichment interface's watch
   list (that spec's §3): one report serves both consumers.
2. For each watched element: PaB search via the existing element-search path; classify
   with the established result taxonomy (review Q29/Q30 pattern: ok / zero-row /
   error, with the queried ID always visible).
3. Output A — processed report JSON (`--output`, default under
   `data/processed/lego-com/pick-a-brick/watched-elements/`): one record per watched
   element: `element_id`, `pab_available` (v1 predicate: exact match and
   `availability == "AVAILABLE"`), `price_cents` (integer minor units) + `currency`
   (ISO-4217) when available else null, `region`/locale, and record-level provenance;
   report-level `provider_fetched_at`, `locale`, and the input watch-list sha256.
   **Every watched element gets a record** — "not buyable" and "zero rows" are answers,
   not omissions (enrichment-sketch inclusion rule).
4. Output B — audit artifact JSON beside it: per-query taxonomy result, so misses are
   auditable (which IDs returned rows, which returned zero, which errored).
5. Pure builders (`build_watched_report`, `build_watched_audit`) take fetched payloads
   as arguments; the fetch function is the only network-touching code and is exercised
   by humans via the runbook only.
6. Typed money per Q38; fail-closed on malformed watch list (non-string/empty IDs,
   duplicate IDs → error listing them, exit non-zero, no partial file).

Commit: `feat: add watched-element pick a brick report (live path)`

## Task 2 — Pipeline: import + map stages (pure)

Allowlist: `scripts/wanted_list_guardrails.py`, `scripts/README.md`

New single-file pipeline CLI, `export_mosaic_snapshot.py` discipline: pure stage
builders, explicit fail-closed error type, deterministic output, version-dispatched
CLI kept trivial.

1. **Import stage.** Reuse `providers.bricklink.import_wanted_list.normalize_wanted_list`
   (defusedxml path, Phase 1 Q12) by import — do not reimplement XML parsing and do not
   edit that module. Normalized row: `item_id`, `item_type`, `bricklink_color_id`,
   `condition`, `max_price_cents` + `currency` (convert the prototype's decimal-string
   price; BrickLink `-1.0000` sentinel → unset), `min_quantity`, `remarks`. The source
   file is opened read-only and never written.
2. **Map stage.** Offline inputs, passed as paths: a Rebrickable part-mapping report
   (the shape `map_wanted_list_rebrickable.py` writes — its `rows` records are the
   reference) and `color_id_crosswalk.csv` (shipped 2026-07-09; consumed with the
   fan-out/ambiguity semantics of colors-inventory spec §3.2.4).
3. Confidence enum per spec §5 OPEN-2 ruling: `exact` (single unambiguous
   part+color → element resolution), `assumed` (resolution used a documented
   fallback, e.g. unique part with single candidate color), `ambiguous` (multiple
   candidates — includes crosswalk fan-out), `unmapped` (no resolution). Keep
   `item_id`, `design_id`, `element_id`, `bricklink_color_id`,
   `rebrickable_color_id` as separate fields always (roadmap identity rule).
4. Every input row appears in the map output exactly once with a mapping outcome;
   unmapped/ambiguous rows carry a `review_reason`. Emit a **mapping-audit artifact**
   (JSON): per-row outcome taxonomy plus which lookup keys hit and which returned
   nothing (Q29/Q30 pattern).
5. Non-`P` item types are preserved rows marked `review_reason: skipped_non_part`
   (consistent with colors-inventory §4.4 taxonomy).

Commit: `feat: wanted-list pipeline import and map stages`

## Task 3 — Pipeline: price + suggest stages (pure) and policy config

Allowlist: `scripts/wanted_list_guardrails.py`, `config/wanted-list-policy.json`,
`config/README.md`

1. `config/wanted-list-policy.json` (committed, non-secret — OPEN-3 ruling):
   `{"policy_version": 1, "mode": "minus_cents", "value": 1, "currency": "USD"}`.
   `minus_percent` is a recognized-but-unimplemented mode name reserved in validation
   (named future policy, roadmap). Fail closed on unknown mode/malformed file.
2. **Price stage.** Join mapped rows (only `confidence == "exact"` rows are priceable —
   OPEN-2 ruling) against the Task 1 watched-element report by `element_id`. Outcomes:
   `priced`, `not_buyable`, `element_not_in_report` (the report is evidence; a missing
   element is a visible gap, not a silent skip).
3. **Suggest stage.** Suggested max = PaB direct price − 1 cent (policy applied in
   integer cents; no floats anywhere — Q38). Per-row output: current max, suggested
   max, LEGO direct price, availability, confidence, `change` ∈ `lower` / `raise` /
   `no_change` (include `no_change` — OPEN-4 ruling), and a one-line explanation
   string. Rows not priceable carry their reason instead of a suggestion.
4. Provenance: suggestion rows carry the watched-report `provider_fetched_at` and
   locale; the run summary records input paths + sha256s and the policy version.

Commit: `feat: wanted-list price and suggest stages with policy config`

## Task 4 — Pipeline: emit stage (review CSV + BrickLink-importable XML)

Allowlist: `scripts/wanted_list_guardrails.py`

1. Output directory: `outputs/wanted-list-guardrails/<source-stem>/` (gitignored):
   `review.csv`, `updated-wanted-list.xml`, `mapping-audit.json`, `run-summary.json`.
2. `review.csv`: every input row exactly once (spec §7); columns follow the prototype
   report's column set extended with `confidence`, `change`, `explanation`; quantity
   column left blank in suggestion rows (roadmap rule). CRLF, UTF-8, trailing newline
   (repo CSV discipline).
3. `updated-wanted-list.xml`: BrickLink-importable `INVENTORY`/`ITEM` document.
   Suggested rows: `MAXPRICE` = suggested max, `CONDITION` = `N`; `MINQTY` preserved
   only where required for valid XML (roadmap rule). Rows without an accepted
   suggestion are emitted **unchanged** so the file remains a complete, importable
   wanted list. Deterministic serialization (fixed element order, fixed formatting).
4. Dry-run semantics are the only semantics: the source XML is never written; assert
   (test-verified) source bytes identical before/after a full run.
5. Fail-closed: any stage error → non-zero exit, no partial output directory left
   behind (write to temp dir, rename on success).

Commit: `feat: wanted-list emit stage with review csv and importable xml`

## Task 5 — Fixtures and tests

Allowlist: `fixtures/wanted-list-guardrails/README.md`,
`fixtures/wanted-list-guardrails/synthetic_wanted_list.xml`,
`fixtures/wanted-list-guardrails/synthetic_part_mapping.json`,
`fixtures/wanted-list-guardrails/synthetic_crosswalk.csv`,
`fixtures/wanted-list-guardrails/synthetic_watched_elements.json`,
`fixtures/wanted-list-guardrails/expected_review.csv`,
`fixtures/wanted-list-guardrails/expected_updated_wanted_list.xml`,
`tests/test_wanted_list_guardrails.py`,
`tests/test_report_watched_elements.py`

1. Synthetic-only fixtures (Q18 — no live-captured data, no real credentials, no real
   personal wanted list). Wanted-list XML covers at minimum: an `exact` priced row
   (lower); an `exact` `no_change` row; an `exact` raise row; a `not_buyable` element;
   an `element_not_in_report` element; an `ambiguous` crosswalk fan-out color; an
   `unmapped` part; a missing `COLOR`; a non-`P` item; a `-1.0000` unset max price.
2. Golden tests: `review.csv` and `updated-wanted-list.xml` match expected files
   **byte-for-byte** (CRLF included).
3. Determinism: two runs → identical bytes; shuffled mapping/crosswalk input order →
   identical bytes.
4. Round-trip: emitted XML re-parses through `normalize_wanted_list` with row count
   preserved. Source-immutability: source fixture bytes identical after a run.
5. Accounting invariant: every input row appears exactly once across the review output
   (spec §7).
6. Failure tests: malformed XML entity (defusedxml rejection); unknown policy mode;
   malformed watch list; conflicting/duplicate element rows in the watched report.
7. Task 1 builders: watch-list payload fixture → report + audit projection, no network;
   every watched ID present in both outputs.

Commit: `test: wanted-list guardrails golden, determinism, and failure coverage`

## Task 6 — Runbook

Allowlist: `docs/product/wanted-list-runbook.md`

New runbook, `mosaic-snapshot-runbook.md` style, UNVERIFIED checkbox discipline for
every live step:

1. Export wanted list from BrickLink (owner, manual download).
2. Refresh the Rebrickable part-mapping report
   (`providers/bricklink/map_wanted_list_rebrickable.py`, requires
   `REBRICKABLE_API_KEY`).
3. Refresh the watched-element PaB report
   (`report_watched_elements.py --watch-list ...`) — watch list derived from the
   mapping report's element IDs.
4. Run `uv run python scripts/wanted_list_guardrails.py` with explicit input paths.
5. Review `review.csv`; import `updated-wanted-list.xml` into BrickLink **manually**
   (spec §7 acceptance: one owner-verified live round-trip, recorded here as a smoke
   test with date + result).

Commit: `docs: add wanted-list guardrails runbook`

## Closeout

Canonical gates as Phase 1 (pytest, ruff check, ruff format --check, mypy, bandit,
offline pre-commit with pip-audit network-optional), plus:

```bash
git diff pre-wanted-list --name-only | grep -E "^(data|outputs|secrets|docs/research)/" | grep -vE "^(data|secrets)/README\.md$"   # must be empty
git diff pre-wanted-list -- scripts/export_mosaic_snapshot.py tests/test_export_mosaic_snapshot.py tests/test_export_mosaic_snapshot_v2.py providers/lego-com/pick-a-brick/report_unit_color_availability.py   # must be empty
git diff --unified=0 pre-wanted-list -- '*.py' '*.json' '*.csv' '*.xml' | grep '^+' | grep -iE "api[_-]?key=|token=|secret="   # must be empty
git diff --check
```

Session summary records: gates output; confirmation that the four §5 rulings were
implemented as ruled; the spec §7 fixture-based acceptance signals all demonstrated by
tests; and that the remaining acceptance signal — the live BrickLink import round-trip —
is owner-owned and stays **UNVERIFIED** in the runbook until performed. Follow-up to
record in `DECISIONS.md` at closeout: the element-enrichment interface should consume
the Task 1 report shape when specced.
