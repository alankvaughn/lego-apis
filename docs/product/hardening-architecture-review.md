# Hardening Architecture Review

Status: complete 2026-07-03. Answers `CLAUDE-HANDOFF.md` question-by-question.
Owner rulings collected 2026-07-03 (see §Owner rulings). Executable task files:
`CODEX-TASKS-PHASE1.md`, `CODEX-TASKS-PHASE2.md`, `CODEX-TASKS-PHASE3.md`.

## 1. Current-state assessment

Verified 2026-07-03 against source (independently of the handoff):

- `main` @ `3b80e20`; untracked: plan docs, `.claude/`, `docs/research/ecosystem-survey/`,
  `docs/research/lego-data-reference.md`.
- Tests pass (20); ruff reports 13 E501 + 1 SIM102; pre-commit additionally fails on
  3 mypy variable annotations, Bandit B405/B314 (BrickLink XML via `xml.etree`), and
  pip-audit (network).
- `.venv` is healthy (Python 3.14.6 per `.python-version`). **Correction to CODEX-PLAN.md:**
  "repair `.venv`" was wrong; replaced by an environment acceptance contract (Q7).
- `tests/test_export_mosaic_snapshot.py` already covers most of the planned Phase 2
  contract via an inline fixture. **Correction:** Phase 2 is a gap-fill (committed file
  fixture, golden output, byte-identical semantics, remaining verify cases, no-network
  proof), not a from-scratch test build.
- `report_unit_color_availability.py` already separates pure builders
  (`build_report`, `aggregate_unit_colors`, `build_color_row`, `normalize_option`,
  `choose_best_option`) from fetching — the Phase 3 fixture seam exists (Q32).
- `scripts/consolidate_pab_parts.py` hard-codes 16 personal machine paths.
- `CLAUDE.md` is stale Mosaic Studio context and hazardous as the repo's Claude entry
  point (already flagged in DECISIONS.md 2026-06-26).

## 2. Owner rulings (2026-07-03)

1. **Track 2 trigger: FIRED.** A real parts purchase has happened. v2 schema *design*
   is unblocked; *implementation* remains gated on an approved v2 spec (Q35).
2. **Baseline commit: plan docs only.** Research files stay untracked, on the global
   do-not-stage list.
3. **defusedxml: adopt.** Own dependency commit + own code commit, labeled behavior
   change, with regression tests.
4. **pip-audit: network-optional.** Authoritative offline gate = ruff + format-check +
   mypy + bandit + pytest. `SKIP=pip-audit` is legitimate offline; owner runs the full
   gate with network periodically.

### Owner rulings addendum (2026-07-04) — Phase 4 v2 design

5. **v2 excludes non-buyable colors — supersedes Q36.** The owner prioritizes
   obtainability and does not require backward compatibility. v2 emits only buyable colors
   (`pab_available and availability=="AVAILABLE"`, the v1 predicate); the three-state
   availability badge of Q36 is dropped. Non-buyable, zero-row, no-exact-match, and error
   states are excluded from the dataset and remain visible only in the Phase 3 audit
   artifact. Consequence for the open RGB question: buyable rows always carry `color_hex`,
   so no catalog RGB map is needed. `unit_color_elements.csv` lists a color's **available**
   elements only. See `docs/product/spec-dataset-export-interface-v2.md` §3, §10.
6. **v2 output path — pattern-driven (Q40 clarified).** `outputs/mosaic-dataset-v<n>/` as
   a pattern, with v1's legacy default `outputs/mosaic-dataset/` retained; v2 uses
   `outputs/mosaic-dataset-v2/`.

## 3. Decision table

Each answer is **D** (decision, Codex-executable), **O** (owner input — now resolved),
or **DEF** (deferred to a named trigger).

### A. Plan truth and scope

| # | Ruling |
|---|---|
| 1 | **D+O.** Owner makes one planning baseline commit before Phase 1 containing exactly: `CODEX-PLAN.md`, `CLAUDE-HANDOFF.md`, `docs/product/plan-shared-dataset-hardening.md`, this review, `CODEX-TASKS-PHASE{1,2,3}.md`. Nothing else. Codex sessions start from the tag created on that commit. |
| 2 | **D.** Phases 1–3 remain the spendable sequence. Phase 4 design work (a v2 spec) is now additionally unblocked but is architect work, not a Codex phase. |
| 3 | **D.** One phase = one Codex session = one branch, containing multiple commits, one commit per task. A task is the smallest independently reviewable change; dependency changes, behavior changes, docs, and fixtures never share a commit. |
| 4 | **D.** Tag `pre-phase-<n>` on `main` at the session's starting commit, created by the owner immediately before the session. Branch `phase-<n>-<slug>` from that tag (`phase-1-green-baseline`, `phase-2-export-contract`, `phase-3-runbook-audit`). Merge to `main` only after diff review. |
| 5 | **D.** Global do-not-stage list (every phase): `docs/research/ecosystem-survey/`, `docs/research/lego-data-reference.md`, `.claude/`, `secrets/`, `data/raw/`, `data/processed/`, `outputs/`, `.venv/`, caches. Codex must stage with explicit paths (`git add <file>...`); `git add -A`/`-u`/`.` are forbidden. Each task lists its own allowlist. |
| 6 | **D.** `CLAUDE.md` replacement is Phase 1 Task 1 (docs-only commit; exact replacement text in the task file). It becomes a short lego-apis entry point deferring to `AGENTS.md` + `CODEX-PLAN.md`. Old content is preserved by git history only. |

### B. Phase 1 — trustworthy green baseline

| # | Ruling |
|---|---|
| 7 | **D.** Environment acceptance contract (precondition, not a repair task): (a) `UV_CACHE_DIR=.uv-cache uv run python -c 'import sys; print(sys.version)'` reports 3.14.6; (b) canonical pytest passes 20 tests. Recreation (`uv venv` + `uv sync --locked`) is permitted only if (a) or (b) fails for environment (not source) reasons, and is its own no-allowlist stop-and-report event, not a silent step. |
| 8 | **D.** Fix all 14 ruff findings mechanically. No `pyproject.toml` lint-config changes, no `noqa`. If any fix would change behavior, stop-and-ask. |
| 9 | **D.** Phase 1 only wraps the long lines in `consolidate_pab_parts.py` (mechanical). Removing the personal paths is real behavior change: Phase 3 Task 2 parameterizes inputs via a `--inputs-manifest` JSON file (example committed, real one gitignored). The personal-path grep gate applies to new/changed code in Phases 1–2 and to the whole file after Phase 3. |
| 10 | **D.** The SIM102 collapse is accepted as behavior-preserving mechanical cleanup. |
| 11 | **D.** Precise annotations for the three mypy-flagged variables — narrowest container type consistent with usage. `Any` and `type: ignore` forbidden; if the precise type is genuinely ambiguous, stop-and-ask with the candidate types. |
| 12 | **O→D.** Adopt `defusedxml` (owner-approved). Dependency goes in the `api` group. All `xml.etree.ElementTree` imports under `providers/bricklink/` switch to `defusedxml.ElementTree`. Expected error behavior: defusedxml exceptions propagate (no catch-and-continue); regression test feeds an entity-expansion payload and asserts the defusedxml exception. |
| 13 | **D.** Yes — `pyproject.toml` + `uv.lock` change is its own commit, preceding the code-change commit. |
| 14 | **O→D.** pip-audit is network-optional. Authoritative offline gate: ruff check, ruff format --check, mypy, bandit, pytest. Offline pre-commit runs use `SKIP=pip-audit`. The Phase 3 runbook documents the owner's periodic full run. pre-commit config is unchanged. |
| 15 | **D.** Hooks stay as configured (no config churn). Codex gates use direct `--check` commands, never rely on hook mutation; after any pre-commit run, `git status --short` must show no unexpected modifications before staging. |
| 16 | **D.** Canonical commands, all from repo root, all prefixed `UV_CACHE_DIR=.uv-cache`: tests `uv run pytest tests/ -q`; lint `uv run ruff check .`; format `uv run ruff format --check .`; types `uv run mypy`; security `uv run bandit -c pyproject.toml -r .`; audit (network) `uv run pip-audit --strict`; full gate `SKIP=pip-audit uv run pre-commit run --all-files` offline, unskipped with network. |
| 17 | **D.** "Phase 1 green" = offline gate fully green, plus pip-audit either green or skipped with the reason recorded as environment network restriction. A pip-audit skip for any source-related reason blocks closure. |

### C. Phase 2 — fixture-backed export contract

| # | Ruling |
|---|---|
| 18 | **D.** Purely synthetic fixture — constructed values following the provider schema, copied from nothing. No sanitization question exists. Path: `fixtures/unit-color-availability/synthetic_report_v1.json`. |
| 19 | **D.** Minimum row matrix (each a distinct row): available opaque; available transparent (`Trans-`); available special (`Metallic `); unavailable catalog color (`NOT_AVAILABLE`, blank PaB fields); multiple `element_ids` with a strict subset available; ≥2 `source_part_nums`; distinct price/currency values across rows; a second unit family out of input order (proves ordering policy); one row where `rebrickable_color_name` equals `lego_color_name` and one where it differs (proves the blank-when-equal CSV rule). |
| 20 | **D.** Companion `fixtures/unit-color-availability/README.md`: synthetic status, source schema (`unit_color_availability`), creation date, fields intentionally omitted, and the explicit assertion it contains no credentials or personal data. |
| 21 | **D.** Existing inline-fixture tests are retained untouched — they are the unit-level contract. Phase 2 adds only: file-fixture integration test with checked-in golden CSV + golden manifest (modulo volatile fields), byte-identical double export, and the missing verify cases (Q23). Already complete and NOT re-implemented: missing-field, invalid-RGB, duplicate-key, unknown-finish, unsupported-schema, tamper-checksum, finish categories, CSV schema/order/CRLF. |
| 22 | **D.** Determinism contract: with caller-pinned `exported_at` and identical source path + git state, both bundle files are byte-identical. Without a pin, identical modulo the `exported_at` manifest field only. To make promotion reproducible, add an optional `--exported-at <ISO-8601 UTC>` CLI flag (small behavior addition, own task). |
| 23 | **D.** Required verify cases: CSV tamper (exists); missing CSV; missing manifest; missing `files` record; CSV-rows vs file-record mismatch; CSV-rows vs `exported_row_count` mismatch; `provider_ids` count mismatch; malformed manifest JSON; unsupported `schema_version`. Optional: none. |
| 24 | **D.** `verify_bundle` does NOT reject extra files — the bundle lives inside `mosaic-studio/data/` beside unrelated files; rejection would break the real consumer. File names are fixed constants, never read from the manifest, so no traversal/symlink defense is needed; a code comment records this reasoning. |
| 25 | **D.** No temp-dir atomicity machinery. `outputs/` is gitignored staging; the atomicity boundary is the manual promotion step, which requires a passing `--verify` before any copy. A partial bundle in staging after a failed export is acceptable and documented. |
| 26 | **D.** `tests/conftest.py` gains an autouse socket guard: all tests fail loudly on any socket connection attempt. Future network-requiring tests must opt out via an explicit marker. This converts "happens to pass offline" into "proven offline." |

### D. Phase 3 — runbook and source audit

| # | Ruling |
|---|---|
| 27 | **D.** `docs/product/mosaic-snapshot-runbook.md`. Audience: owner with credentials. Sections: prerequisites (secrets keys), refresh command, export command (with `--exported-at`), verify, diff review checkpoints (row-count delta, finish reclassifications, checksum), copy target `mosaic-studio/data/`, mosaic-studio test run, dual-repo commit, rollback (git revert the consumer commit; prior bundle in history). Locale fixed `en-us`. |
| 28 | **D.** The runbook labels live refresh **UNVERIFIED** until the owner performs one smoke test; a checklist item flips the label with date + evidence. Codex never exercises the live path. |
| 29 | **D.** Companion artifact `data/processed/lego-com/pick-a-brick/unit-color-availability-audit.json`: `document_type` `unit_color_availability_audit`, `schema_version` 1, `fetched_at`, `locale`, reference to the main report (path + sha256), per-query records `{provider, query_kind, queried_id, result, row_count, error}` in stable (provider, query_kind, queried_id) order, plus summary counts. |
| 30 | **D.** `result` taxonomy: `rows` (usable results); `zero_rows` (provider returned empty); `no_exact_match` (results, but no exact element match); `not_available` (exact match, availability ≠ AVAILABLE); `error` (request failure or malformed payload — detail in `error`). |
| 31 | **D.** The companion audit file is canonical. The main report is unchanged in v1 (no schema churn). |
| 32 | **D.** Test the existing pure builders directly with synthetic payloads; add `build_audit()` as a pure function beside them. The CLI fetch path stays offline-untested and is covered by the runbook smoke test. No CLI fixture options in Phase 3. |
| 33 | **D.** Keep overwrite semantics for processed artifacts (gitignored workflow state; `fetched_at` provides run identity). Partial-write risk on local crash is an accepted, documented risk. No timestamped filenames in v1. |
| 34 | **D.** Ownership rules land as edits to the existing `data/README.md`, `fixtures/README.md`, `secrets/README.md`, plus a short "Data ownership" section in `CONTEXT.md` that closes the outstanding follow-up. No new governance document. |

### E. Phase 4 — parked decisions (design unblocked, implementation gated)

| # | Ruling |
|---|---|
| 35 | **O→D.** Design trigger: FIRED (owner confirmed a real parts purchase, 2026-07-03). Implementation trigger: an approved v2 amendment to `mosaic-studio/docs/spec-dataset-export-interface.md` plus this review updated with the final schema. Recorded here as the auditable signal. |
| 36 | **SUPERSEDED by owner ruling 2026-07-04 (§2 addendum #5).** Original DEF was a three-state badge over inclusive rows; the owner instead excludes non-buyable colors entirely, so v2 emits only `pab_available && availability=="AVAILABLE"` rows with no badge. Non-buyable/error states appear only in the audit artifact. |
| 37 | **DEF (to v2 spec).** `unit_palettes.csv` keeps key (unit_type, color_name). `unit_color_elements.csv`: one row per (unit_type, rebrickable_color_id, element_id); locale is not a key (canonical `en-us` only). |
| 38 | **DEF (to v2 spec).** Money as integer minor units (`price_cents`) + ISO-4217 `currency`; formatted strings display-only; price taken from the same best-element choice as today; null when not buyable; staleness governed at bundle level. |
| 39 | **DEF (to v2 spec).** Bundle-level `provider_fetched_at` only; per-row timestamps deferred until multiple fetches actually mix. |
| 40 | **DEF (to v2 spec).** One command, `--schema-version {1,2}`, default 1 until mosaic-studio migrates; output dirs `outputs/mosaic-dataset-v<n>/`; v1 byte-identity guaranteed by the Phase 2 golden test; v1 removal no earlier than one full promoted v2 cycle. |
| 41 | **DEF (to v2 spec).** `--diff-against <bundle-dir>` (the consumer's committed copy, supplied explicitly) emits `diff-summary.json`: added/removed/reclassified/price-changed, keyed by (unit_type, color_name) for palettes and (unit_type, rebrickable_color_id, element_id) for elements. Reviewing it becomes a mandatory runbook checkpoint. |
| 42 | **D (applies now).** Finish policy stays fail-closed. Triage: export error lists every unknown name; runbook step: owner classifies additions to the versioned name mapping, bumping `finish_policy_version`. No silent `unknown` category. |
| 43 | **DEF (to v2 spec).** Contract validation = copy bundle → run `export_mosaic_snapshot.py --verify` → run mosaic-studio's pytest suite. Runbook-orchestrated, no code coupling. |

### F. Phase 5 — promotion

| # | Ruling |
|---|---|
| 44 | **D.** A real contract consumer reads the versioned bundle files and validates the manifest (checksum/schema) in its own tests or runtime. `lego-moc-backlog`'s readiness flag in `integrations.json` does not qualify. |
| 45 | **DEF.** Candidates: lego-moc-backlog dashboard (pricing/elements) or the wanted-list guardrails tool (identity mapping). Evidence: a committed bundle plus passing verification in that repo. Named at promotion time, not before. |
| 46 | **D.** `Projects/shared-assets/` is workspace-scope, outside this repo's write boundary. Promotion is a separately authorized workspace operation recorded in the workspace `DECISIONS.md`; lego-apis remains owner of contract content. |
| 47 | **D.** Moves: contract/schema documentation, manifest format, finish/ordering policy definitions. Stays here: generation code, fixtures, raw/processed data. Consumers keep their committed bundle copies. |
| 48 | **DEF.** Integer `schema_version`; additive-only within a version; breaking change = new version + migration note; post-promotion changes approved via workspace DECISIONS.md entry. |

## 4. Revised phase / trigger table

| Phase | Content | Executor | Trigger / gate | Status |
|---|---|---|---|---|
| 0 (baseline) | Planning baseline commit + tag `pre-phase-1` | Owner | Owner approval of this review | Ready |
| 1 | Green baseline: CLAUDE.md, ruff, mypy, defusedxml, gate definition | Codex | Baseline commit exists | Ready |
| 2 | Export contract: fixture, socket guard, `--exported-at`, golden + verify tests | Codex | Phase 1 merged | Ready after P1 |
| 3 | Runbook (live path UNVERIFIED), audit artifact, path parameterization, ownership rules | Codex | Phase 2 merged | Ready after P2 |
| 4-design | v2 schema spec (amend mosaic-studio spec + this review) | Fable + owner | FIRED 2026-07-03 | Can start anytime |
| 4-impl | Schema v2 export | Codex | Approved v2 spec | Blocked |
| 5 | Shared-assets promotion | Owner + Codex | v2 stable + second verified consumer (Q44) | Blocked |

## 5. Risks and stop conditions

- **Mutating hooks during gates**: any pre-commit run may modify files; unexpected diffs
  after a hook run are a stop condition (inspect before staging).
- **Untracked research files**: staging anything on the do-not-stage list is a hard stop
  and rollback of the staging operation.
- **Ambiguous mypy types** (Q11) and **behavior-changing lint fixes** (Q8): stop-and-ask,
  recorded in the phase RULINGS file.
- **Live provider path**: any task that appears to require credentials or network is
  mis-specified — stop, do not improvise a mock of the live path.
- **`uv.lock` drift**: lockfile changes outside the designated dependency task are a stop
  condition.
- **Environment recreation** (Q7): allowed only on evidence, always reported.

## 6. Recommended edits to existing plans (applied at baseline)

- `CODEX-PLAN.md`: strike "repair `.venv`" (environment is healthy — acceptance contract
  instead); note Phase 2 is gap-fill; record Track 2 trigger FIRED; point to this review
  as the decision authority.
- `docs/product/plan-shared-dataset-hardening.md`: Workstream B (v2 design) may start —
  its gating event happened; sequencing text updated accordingly.
- `DECISIONS.md`, `CONTEXT.md`, `CLAUDE.md`: patch-ready text lives in
  `CODEX-TASKS-PHASE1.md` Task 1 (applied by Codex, not silently rewritten here).

## 7. Execution readiness summary

| Phase | Ready? | Remaining blocker | Owner | First Codex command after approval |
|---|---|---|---|---|
| 1 | Yes | Owner baseline commit + tag `pre-phase-1` | Alan | `git switch -c phase-1-green-baseline pre-phase-1` |
| 2 | After P1 | Phase 1 merged to main; tag `pre-phase-2` | Alan | `git switch -c phase-2-export-contract pre-phase-2` |
| 3 | After P2 | Phase 2 merged to main; tag `pre-phase-3` | Alan | `git switch -c phase-3-runbook-audit pre-phase-3` |
| 4-design | Yes (Fable work) | None — trigger fired | Alan + Fable | n/a (spec drafting, not Codex) |
| 4-impl | No | Approved v2 spec | Alan | n/a |
| 5 | No | v2 stable + second verified consumer | Alan | n/a |
