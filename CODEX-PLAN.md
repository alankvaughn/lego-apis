# Codex Execution Plan — lego-apis Hardening

> **Status update (2026-07-10): this hardening effort is complete.** Phases 1–4 and the
> crosswalk exporter shipped; closeouts are recorded in `DECISIONS.md` (crosswalk closeout
> `c472280`; schema v2 bundle promotion `de0e74e`). This file is retained as the historical
> "how"; the executed task files live in `docs/archive/codex-tasks/`. For current work,
> start from `docs/product/roadmap.md`.

Status: reconciled 2026-07-03. Companion to `docs/product/plan-shared-dataset-hardening.md`
(the "why"); this file owns the "how" for Codex-executed phases. Borrows the proven
operating model from mosaic-studio and the CODEX-TASKS pattern from lego-moc-backlog.

> **Reconciliation note (2026-07-03):** `docs/product/hardening-architecture-review.md`
> is now the decision authority; where this file disagrees, the review wins. Corrections:
> `.venv` is healthy (Phase 1 uses an acceptance contract, not a repair); Phase 2 is a
> gap-fill on already-strong tests; the Track 2 trigger has FIRED (owner, 2026-07-03) —
> v2 design is unblocked, implementation still gated on an approved spec. Executable
> specs: `CODEX-TASKS-PHASE1.md`, `-PHASE2.md`, `-PHASE3.md`, `-PHASE4.md`.
>
> **Phase 4 update (2026-07-04):** Phases 1–3 are complete and merged-for-review. The v2
> design spec `docs/product/spec-dataset-export-interface-v2.md` is written and
> owner-approved; `CODEX-TASKS-PHASE4.md` is ready. Owner rulings 2026-07-04 (review §2
> addendum) **superseded Q36**: v2 excludes non-buyable colors (buyable-only rows, no
> availability badge, no RGB map). Phase 4-impl now waits only on the mosaic-studio spec
> amendment being accepted and the `pre-phase-4` tag.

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

### Phase 4 — Dataset interface v2 (spec approved; impl gated on amendment + tag)
Implement schema v2 per `docs/product/spec-dataset-export-interface-v2.md` (approved
2026-07-04) and `CODEX-TASKS-PHASE4.md`: buyable-only palette rows (owner ruling supersedes
the original three-state badge), companion `unit_color_elements.csv` of available elements,
typed `price_cents`/`currency`, bundle-level `provider_fetched_at`, `--schema-version`
dispatch, `--diff-against` diff summary, v1 path kept intact. Gate: v1 snapshot re-exports
byte-identical under `--schema-version 1`; v2 verified against fixtures; mosaic-studio
contract tests still pass. Remaining blockers: mosaic-studio spec amendment accepted; owner
tag `pre-phase-4`.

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
5. **v2 availability policy (blocks Phase 4) — RESOLVED 2026-07-04.** Owner reversed the
   proposed "inclusive-with-badges" direction: v2 stays **buyable-only** (no badge),
   excluding non-buyable colors entirely. Price lives in the CSV as `price_cents` +
   `currency`. See review §2 addendum #5 and the v2 spec.
6. **Track 2 trigger status — FIRED 2026-07-03.** A real parts purchase happened; v2
   design proceeded. Phase 4-impl is now the spendable-after-tag work; Phase 5 stays
   parked on a second verified consumer.
