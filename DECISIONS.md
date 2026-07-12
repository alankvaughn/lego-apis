# Decision Log

## 2026-06-25: Migrate To Canonical Active Workspace

Canonical project path:

`Projects/active/lego-apis/`

The project was moved from:

`Documents/Lego APIs`

Rationale:

- `lego-apis` is a real project and belongs in the canonical `Projects/active/` workspace.
- The workspace contains provider integrations, scripts, docs, data, tests, secrets, and local outputs.
- Moving the whole folder preserves current behavior and local state before deeper cleanup.

## 2026-06-25: Preserve Mosaic Studio In Place During Migration

Rationale:

- The migration should preserve existing behavior first.
- Mosaic Studio extraction is real work and should be planned separately.
- Shared LEGO color and element data ownership is not settled yet.

Status: superseded by the 2026-06-26 retirement of the transitional toolbox directory.

## 2026-06-25: Do Not Treat The Transitional Toolbox As Canonical

The nested toolbox directory was transitional and should not become the long-term architecture.

Intended future state:

`Projects/active/mosaic-studio/`

Mosaic Studio should become a standalone app. Shared LEGO color or element data should eventually be exposed through a stable dataset or interface, not by making Mosaic Studio depend directly on generation scripts.

Status: superseded by the 2026-06-26 retirement of the transitional toolbox directory.

## 2026-06-26: Retire The Transitional Toolbox Directory

The transitional toolbox directory was evaluated and removed from `lego-apis`.

Rationale:

- The nested toolbox was a transitional structure, not canonical architecture.
- Mosaic Studio is now the standalone canonical app at `Projects/active/mosaic-studio/`.
- `lego-apis` should remain focused on provider research, API clients, scripts, schemas, and local data workflows.

Assessment:

- `mosaics/`: deleted. It was an older, now-diverged Mosaic Studio copy superseded by `Projects/active/mosaic-studio/`; no code or data was migrated from it.
- `docs/brickognize-brickscope-notes.md`: migrated to `docs/research/brickognize-brickscope-notes.md` because it contains unique recognition-provider notes and command observations.
- `docs/identifier_mapping_observations.md`: migrated to `docs/research/identifier-mapping-observations.md` because it captures unresolved identifier-mapping questions for future Brickognize/Brickscope output.
- `scripts/test_brickognize_direct.py`: migrated to `scripts/test_brickognize_direct.py` because it is a small functional direct Brickognize smoke-test script. Its default output path now uses ignored raw data under `data/raw/brickognize/`.
- `scripts/test_brickscope_cli.sh`: deleted. It was an experimental `npx` wrapper, local checks showed Node/npm were not available, and no active workflow depends on it.
- `samples/`: deleted. No active lego-apis tests depend on the sample image location.
- `output/`: deleted. It contained generated historical artifacts, including Mosaic Studio outputs, with no specific file requiring preservation.
- `tests/test_mosaics.py`: deleted from `lego-apis` because it only exercised the retired Mosaic Studio copy. Mosaic Studio validation now belongs to the standalone `mosaic-studio` project.

Scope: project

Status: active

## 2026-06-26: Flag `CLAUDE.md` For Dedicated Review

`CLAUDE.md` was updated only where it referenced the retired transitional toolbox location.

Rationale:

- The file still describes Mosaic Studio implementation details, task queues, and broken-state notes that now belong to the standalone Mosaic Studio project context.
- Rewriting those sections during this retirement would exceed the cleanup scope.

Scope: project

Status: active

## 2026-07-03: Adopt Hardening Plan And Architecture Review

`CODEX-PLAN.md` defines the phase plan; `docs/product/hardening-architecture-review.md`
answers all open policy questions and is the decision authority for Phases 1-3.

Key rulings: environment acceptance instead of blind `.venv` repair; fix-all ruff policy
with no config changes; defusedxml adopted for BrickLink XML (owner-approved behavior
change); pip-audit network-optional with an authoritative offline gate; synthetic-only
test fixtures; fail-closed finish policy retained with an owner triage workflow.

Owner ruling 2026-07-03: the Track 2 entry trigger (first real parts purchase) has
fired. Dataset schema v2 design is unblocked; implementation stays gated on an approved
v2 spec amendment in mosaic-studio.

Scope: project. Status: active.

## 2026-07-03: Replace Stale CLAUDE.md

`CLAUDE.md` was rewritten as a lego-apis entry point (it previously carried Mosaic
Studio implementation context flagged 2026-06-26). Historical content remains in git
history. Scope: project. Status: active.

## 2026-07-07: Approve Colors & Inventory Integration Spec

`docs/product/spec-colors-inventory-integration.md` is approved as written (owner,
2026-07-07). The companion consumer amendment
(`docs/product/mosaic-studio-colors-inventory-amendment.md`) was accepted into the
mosaic-studio repo the same day, satisfying both gates of step 0.

Key rulings folded in:

- Buyable (v3) = buyable from >=1 tracked source, evidenced per-source in
  `color_source_availability.csv`; PaB-only remains the shipped reality until OPEN-1.
- Inventory interchange v2 keys on `(unit_type, rebrickable_color_id)`; first-class
  sources are manual CSV (V1, accepted indefinitely) and BrickLink XML file import.
- lego-apis owns the format contract and the `color_id_crosswalk.csv` exporter;
  mosaic-studio owns file-import parsers and UI.
- OPEN-1 (BrickLink availability data path), OPEN-2 (marketplace predicate/price
  statistic), and OPEN-3 (condition aggregation) are deferred; they block only step 5.

Sequencing: steps 2-4 unblocked in order — crosswalk exporter as v2 sibling file first.

Scope: project. Status: active.

## 2026-07-08: Crosswalk Exporter Merged (Colors & Inventory Step 2)

Branch `crosswalk-exporter` (from tag `pre-crosswalk`) implemented spec
`docs/product/spec-colors-inventory-integration.md` §3.2.4 and §5 step 2 per
`CODEX-TASKS-CROSSWALK.md`. Closeout gates all passed: pytest, ruff check,
ruff format --check, mypy, bandit, offline pre-commit (pip-audit
network-optional per review Q14), the restricted-paths grep, the
export_mosaic_snapshot no-touch diff, the secret-leak grep, and
`git diff --check`. Fable diff review clean; two accepted deviations recorded
in the session summary (no duplicate-pair count reported; conflicting-duplicate
check compares full rows).

Step-0 gates referenced: spec approval in lego-apis `DECISIONS.md`
(2026-07-07) and consumer amendment acceptance in mosaic-studio `DECISIONS.md`
(2026-07-07).

Consequences:

- `color_id_crosswalk.csv` ships as an advisory sibling in a v2 bundle under
  review Q24; the v2 manifest and `--verify` are unchanged.
- Spec §5 step 3 (Part B in mosaic-studio: inventory v2 loader, BrickLink XML
  import, comparison-key migration) is unblocked once the owner promotes a v2
  bundle carrying the sibling crosswalk (live crosswalk refresh is UNVERIFIED
  until the owner smoke test).
- lego-apis is correctly idle after this merge and that promotion, pending
  mosaic-studio Part B.
- Spec §5 step 4 (schema v3) remains gated on one full promoted v2 cycle; no
  v3 task files exist or are scoped.

Scope: project. Status: active.

## 2026-07-09: Schema v2 Bundle Promoted to Mosaic Studio

Owner promoted the first schema v2 bundle (`unit_palettes.csv`,
`unit_color_elements.csv`, `manifest.json`) plus the advisory
`color_id_crosswalk.csv` sibling to `mosaic-studio/data/`. Consumer commit:
`3a4e97d` (references producer `source_commit` `634f8fe8`).

Gates passed:

- Crosswalk refresh smoke test verified 2026-07-09 (runbook "Crosswalk
  Refresh" section), evidence recorded in
  `docs/product/mosaic-snapshot-runbook.md`.
- v2 export + `--verify` run by owner locally (sandbox toolchain couldn't run
  the pinned Python 3.14 interpreter, so export/verify/promotion mechanics
  ran on the owner's machine).
- Manifest review: `source_sha256`, both CSV `sha256` values, and
  `source_commit` all independently recomputed/confirmed against the
  exported files and repo HEAD. `exported_palette_row_count` (262) matches
  the prior committed v1 `exported_row_count` exactly, and
  `provider_fetched_at` is unchanged from v1 -- this promotion is a schema
  reformat of the already-reviewed v1 source, not a new data refresh.
- No `--diff-against` comparison was possible: this is the first v2 cycle,
  so `mosaic-studio/data/` had no prior v2 bundle to diff against.
- Known gap: no local `unit-color-availability-audit.json` exists to
  independently re-check the audit trail for this source file (the file
  predates this session and the audit output is gitignored local state).
  Accepted since the underlying report is byte-identical to the
  already-promoted v1 source.
- Consumer `pytest tests/ -q`: 50 passed, 5 skipped (e2e browser smoke,
  gated behind `MOSAIC_E2E=1`), run with `PYTHONPATH=.` set locally.

Consequences:

- Schema v1 promotion history remains recoverable in Git; this is the first
  complete v2 promotion cycle, per `CODEX-PLAN.md` Phase 4 gate ("v1
  snapshot re-exports byte-identical... v2 verified against fixtures;
  mosaic-studio contract tests still pass").
- Spec §5 step 3 is now unblocked: Mosaic Studio Part B (inventory v2
  loader, BrickLink XML import, comparison-key migration) may proceed.
- Spec §5 step 4 (schema v3) is now eligible per the "one full promoted v2
  cycle" gate; no v3 task files exist or are scoped yet.

Scope: project. Status: active.

## 2026-07-11: Wanted-List Guardrails MVP Selected as Next Track; Spec Promoted

With lego-apis idle after the v2 promotion, two tracks were eligible: schema v3
(colors-inventory spec §5 step 4) and the wanted-list guardrails MVP. Owner
selected the **wanted-list MVP** (this session). Rationale: v3's step-4 slice
ships schema without new data (`sources = ["pab"]` keeps the row set identical
to v2) and its payoff is gated on the still-deferred colors-inventory OPEN-1/
OPEN-2; the wanted-list MVP is the roadmap's first named use case and first
decision output, and its shared PaB layer also serves the element-enrichment
interface and later clearance-set evaluation.

`docs/product/spec-wanted-list-guardrails-mvp.md` promoted DRAFT →
**APPROVED, implementation-ready**, with all §5 points ruled by owner:

- OPEN-1: generic watched-element PaB report
  (`providers/lego-com/pick-a-brick/report_watched_elements.py`), shared with
  the element-enrichment interface; wanted-list pipeline and future enrichment
  exporter are both offline consumers.
- OPEN-2: coarse confidence enum (`exact`/`assumed`/`ambiguous`/`unmapped`);
  only `exact` rows get auto-suggested prices.
- OPEN-3: policy in committed `config/wanted-list-policy.json` with
  `policy_version`.
- OPEN-4: include `no_change` rows in suggestion output.

Spec §8 (added at promotion) grounds the design in the existing
`providers/bricklink/` prototype chain, which is reference material to be
superseded, not the deliverable.

Consequences:

- Execution plan: `CODEX-TASKS-WANTED-LIST.md` (repo root, active). Execution
  has NOT started; the owner tag `pre-wanted-list` and branch creation are the
  first execution steps.
- Schema v3 remains eligible and additive; deliberately parked, loses nothing
  by waiting.
- Element-enrichment interface (still DRAFT) should consume the watched-element
  report shape when it is specced; whichever lands second refactors toward
  sharing (spec §3 discipline).

Scope: project. Status: active.

## 2026-07-11: Wanted-List Guardrails MVP Implemented (Tasks 1-6)

Branch `wanted-list-guardrails` (from tag `pre-wanted-list`) implemented
`CODEX-TASKS-WANTED-LIST.md` under the APPROVED spec. Delivered: the
watched-element PaB report script (live path, pure builders); the offline
pipeline `scripts/wanted_list_guardrails.py` (import, map, price, suggest,
emit); `config/wanted-list-policy.json` (policy_version 1, minus_cents 1,
USD); synthetic fixtures + golden/determinism/round-trip/failure tests;
`docs/product/wanted-list-runbook.md` (all live steps UNVERIFIED).

The four §5 rulings were implemented as ruled (OPEN-1 shared watched-element
report; OPEN-2 confidence enum with only `exact` priced; OPEN-3 committed
policy config; OPEN-4 `no_change` rows included). Spec §7 fixture-based
acceptance signals are demonstrated by tests; the live BrickLink import
round-trip is owner-owned and stays UNVERIFIED in the runbook until performed.

Accepted deviations and closeout rulings:

- Tasks 2-4 landed as one pipeline commit instead of three: the file was
  built and verified as a whole; fabricating intermediate states would have
  produced untested history.
- Rows with an unset source max price (`-1.0000` sentinel) receive a
  suggestion with `change: "set"`. Owner confirmed at closeout that this useful
  behavior is retained. `set` is therefore an accepted fourth change value for
  an exact, priced row with no current max; `lower`, `raise`, and `no_change`
  remain the comparisons when a current max exists.
- Golden fixtures were generated by the pipeline itself and reviewed row by
  row against the spec's acceptance cases before being frozen.
- [x] Canonical gates run on Python 3.14.6 at closeout: `pytest -q` (95
      passed), ruff check, ruff format --check, mypy, and bandit passed.
      Pre-commit's code-quality hooks passed; its `pip-audit` hook could not
      reach PyPI from the sandbox and remains network-optional per the
      hardening decision.

Follow-up recorded per plan closeout: the element-enrichment interface
(still DRAFT) should consume the watched-element report shape
(`watched_element_report` schema_version 1) when it is specced; whichever of
the two consumers lands second refactors toward sharing (spec §3 discipline).

Scope: project. Status: active.

## 2026-07-12: Wanted-List Guardrails MVP Merged To Main

Branch `wanted-list-guardrails` (`e7935f5`, `d8e64a7`) fast-forward merged into
`main` after the 2026-07-11 closeout. Working tree clean post-merge; the
branch is fully contained in `main` and may be deleted at any time.

Scope: project. Status: active.

## 2026-07-12: Schema v3 Slice (Part A) Selected As Next Track

With the wanted-list guardrails MVP merged and idle, three tracks were
eligible: element-enrichment interface (DRAFT, 4 unresolved OPENs, needs an
owner ruling pass before any task file can exist), schema v3 slice (parked,
additive, eligible now that one full v2 promotion cycle closed 2026-07-09),
and clearance-set evaluation (named in the roadmap, no spec drafted yet).
Owner selected **schema v3, Part A only** (this session).

`docs/product/spec-colors-inventory-integration.md` §5 step 4 gate is
satisfied. Scope is Part A with `sources = ["pab"]` only, per the spec's own
sequencing: the row set is deliberately identical to v2's until OPEN-1/OPEN-2
are ruled and step 5 (activating `bricklink`) is unblocked. Execution plan:
`CODEX-TASKS-SCHEMA-V3.md` (repo root). Execution has NOT started; the owner
tag `pre-schema-v3` and branch creation are the first execution steps.

Consequences:

- Element-enrichment interface and clearance-set evaluation remain eligible
  and additive; deliberately parked, lose nothing by waiting.
- No change to OPEN-1/OPEN-2/OPEN-3 — all remain unruled and continue to
  block only step 5.

Scope: project. Status: active.
