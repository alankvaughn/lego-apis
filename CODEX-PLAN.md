# Codex Execution Plan — lego-apis Hardening

Status: reconciled 2026-07-03. Companion to `docs/product/plan-shared-dataset-hardening.md`
(the "why"); this file owns the "how" for Codex-executed phases. Borrows the proven
operating model from mosaic-studio and the CODEX-TASKS pattern from lego-moc-backlog.

> **Reconciliation note (2026-07-03):** `docs/product/hardening-architecture-review.md`
> is now the decision authority; where this file disagrees, the review wins. Corrections:
> `.venv` is healthy (Phase 1 uses an acceptance contract, not a repair); Phase 2 is a
> gap-fill on already-strong tests; the Track 2 trigger has FIRED (owner, 2026-07-03) —
> v2 design is unblocked, implementation still gated on an approved spec. Executable
> specs: `CODEX-TASKS-PHASE1.md`, `-PHASE2.md`, `-PHASE3.md`.

## Division of labor

- **Fable (architect)**: writes each phase's task file with exact acceptance criteria,
  makes all schema/policy decisions BEFORE handoff, reviews diffs after, records rulings.
  Fable never types the mechanical code.
- **Codex (executor)**: executes numbered tasks exactly as written; grep-gated,
  fixture-driven, no live network, no credentials, no judgment calls. Anything ambiguous
  stops and returns a question instead of improvising.

## Phase structure (each phase = one Codex session, one task file)

### Phase 1 — Green baseline
Repair `.venv` per `.python-version` + `uv.lock`; resolve or explicitly waive every ruff
finding; pre-commit green; pytest green. Gate: no behavior changes — moves/config only.
*Nothing else starts until this is green; otherwise every later diff is polluted.*

### Phase 2 — Fixture-backed export tests
Commit a sanitized provider-report fixture (subset of `unit-color-availability.json`);
extend `tests/test_export_mosaic_snapshot.py` to cover determinism (byte-identical
double export), checksum verification, and required failures (unknown finish, duplicate
keys, bad RGB). Gate: full export test run with zero credentials and zero network.

### Phase 3 — Refresh→promote workflow doc + audit output
Write the operational checklist (refresh, export, diff review, copy, commit) as a doc;
add the source-audit output (queried IDs that returned zero rows) to the report script.
Gate: checklist executable by a person with credentials; audit file emitted in fixture run.

### Phase 4 — Dataset interface v2 (BLOCKED on Fable spec + mosaic-studio Track 2 trigger)
Implement schema v2 per a spec Fable writes first: availability badges (three-state),
companion `unit_color_elements.csv`, price/locale/fetched-at metadata, manifest diff
summary, v1 compatibility. Gate: v1 snapshot re-exports byte-identical under v1 mode;
v2 verified against fixtures; mosaic-studio contract tests still pass.

### Phase 5 — Shared-asset promotion (BLOCKED on v2 stable + second consumer)
Move contract docs (schemas, policies, manifest format) to workspace `shared-assets/`;
ownership rules recorded. Mostly file moves + doc edits — cheap Codex batch.

## Standing rules (every phase)

Tag before, branch during, one commit per task, moves-vs-behavior split, explicit file
allowlist per session, pytest + ruff green to close, rulings recorded in a
`CODEX-TASKS-PHASE<n>-RULINGS.md` when Codex had to stop and ask.

## Known gaps / information needed before each phase can be specced

1. **Fixture provenance (blocks Phase 2)**: is the checked-in
   `data/processed/.../unit-color-availability.json` safe to commit as a sanitized
   fixture (no credentials/PII embedded)? Owner confirms.
2. **Ruff waiver policy (blocks Phase 1)**: fix-all vs waive-with-comment for legacy
   findings — one ruling up front so Codex doesn't decide per-finding.
3. **Finish policy for new colors (blocks Phase 4)**: v1 fails export on unknown color
   names by design; a fresh provider fetch WILL contain new names. Need finish-policy v2
   rules (or an explicit triage step) before any refresh.
4. **Provider endpoint health (blocks Phase 3 validation, not authoring)**: the PaB
   endpoint is unofficial; confirm a live refresh still works before writing the
   checklist as fact rather than intent.
5. **v2 availability policy (blocks Phase 4)**: confirm the reversal from "AVAILABLE
   rows only" to inclusive-with-badges, and whether price belongs in CSV or manifest.
   These are Fable/owner decisions, not Codex tasks.
6. **Track 2 trigger status**: has a real parts purchase happened yet? If not, Phases
   4–5 stay parked and only 1–3 are spendable work.
