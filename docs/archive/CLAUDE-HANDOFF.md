# Claude Architecture Handoff — `lego-apis` Hardening

Status: ready for architecture review, 2026-07-03

## Your role

Act as the architect for this workspace. Reconcile the proposed hardening plan with the
repository as it exists now, make or explicitly escalate every policy decision that would
otherwise require Codex to improvise, and produce mechanical, acceptance-testable task files
for execution.

Do not implement the tasks. This pass is intended to spend reasoning once so later execution is
simple, bounded, reversible, and free of architectural judgment calls.

## Read first

Read these files from the repository rather than relying only on this handoff:

1. `AGENTS.md`
2. `CODEX-PLAN.md`
3. `docs/product/plan-shared-dataset-hardening.md`
4. `README.md`
5. `CONTEXT.md`
6. `DECISIONS.md`
7. `docs/product/roadmap.md`
8. `pyproject.toml`
9. `.pre-commit-config.yaml`
10. `.gitignore`
11. `scripts/export_mosaic_snapshot.py`
12. `tests/test_export_mosaic_snapshot.py`
13. `providers/lego-com/pick-a-brick/report_unit_color_availability.py`
14. `fixtures/README.md`
15. `data/README.md`
16. `data/processed/README.md`
17. `CLAUDE.md`

Inspect other source files only where needed to resolve a question below. Verify all claims
against current source.

## Fixed project boundaries

- `lego-apis` remains the provider/API/data workspace.
- Do not move shared LEGO color or element data yet.
- Mosaic Studio remains standalone at `Projects/active/mosaic-studio/`.
- Consumers should use a stable dataset or interface, not import generation scripts.
- Keep secrets local and out of Git.
- Keep raw data, processed data, fixtures, caches, environments, and generated outputs distinct.
- Prefer small, reversible changes with explicit validation.
- Codex execution must not require provider credentials or live provider calls.
- Phases 4 and 5 remain blocked until their explicit triggers and policies are satisfied.

## Verified repository state

This state was observed on 2026-07-03:

- Current branch: `main`.
- `CODEX-PLAN.md` and `docs/product/plan-shared-dataset-hardening.md` are untracked.
- Other unrelated untracked research files/directories exist and must not be swept into phase
  commits.
- `.python-version` is `3.14.6`.
- `.venv/bin/python` exists and points to the local Python 3.14.6 installation. The plan's claim
  that the environment is broken is therefore unverified and must become a diagnostic task, not
  an assumed repair.
- `UV_CACHE_DIR=.uv-cache uv run pytest tests/ -q` passes: **20 passed**.
- `UV_CACHE_DIR=.uv-cache uv run ruff check .` reports **14 findings**:
  13 line-length findings and one `SIM102`.
- `UV_CACHE_DIR=.uv-cache uv run pre-commit run --all-files` currently fails:
  - Ruff: the same 14 findings.
  - Mypy: three missing variable annotations in two files.
  - Bandit: `B405` and `B314` for parsing BrickLink XML with
    `xml.etree.ElementTree`.
  - `pip-audit`: could not reach PyPI in the restricted execution environment.
- The Ruff format pre-commit hook is mutating (`ruff-format`, without `--check`) and can modify
  files during a failed validation run.
- Most Phase 2 behaviors already exist in `tests/test_export_mosaic_snapshot.py` using an inline
  report fixture:
  - deterministic CSV and manifest equivalence modulo timestamp;
  - missing required-field failures;
  - invalid RGB failure;
  - duplicate consumer-key failure;
  - unknown-finish failure;
  - unsupported source-schema failure;
  - checksum-mismatch failure;
  - finish categories;
  - CSV schema, ordering, notes, and CRLF behavior.
- What Phase 2 does not yet clearly provide:
  - a committed sanitized provider-report fixture;
  - a literal byte-identical double-export contract, including timestamp semantics;
  - explicit verification of every manifest checksum/record invariant desired by the contract.
- The provider report already defaults to inclusive rows and captures per-element normalized
  search results, but does not emit a separately named/schema-defined audit artifact containing
  queried IDs with zero returned rows.
- `CLAUDE.md` is stale project context for Mosaic Studio and contains implementation instructions
  for a different repository. It is hazardous as the local Claude entry point.

## Architecture questions requiring answers

Answer every question with one of:

- **Decision** — a concrete ruling Codex can execute;
- **Owner input required** — a concise question for the owner, with your recommended default and
  consequence of each plausible answer;
- **Deferred** — only if tied to a named trigger, with the trigger and the artifact that will
  record the later decision.

### A. Plan truth and scope

1. Should the current untracked plan documents be committed before Phase 1, as a planning-only
   baseline commit, or included in a phase task? Specify exact files and commit boundary.
2. Should Phases 1–3 remain the spendable sequence after reconciliation with current code?
3. Does “one phase = one session” coexist with “one commit per task”? Define task granularity and
   whether a phase may contain multiple commits.
4. Define exact tag and branch names, when the tag is created, the source commit for the tag, and
   whether branch creation is per phase.
5. Define how unrelated dirty/untracked files are protected. Every task needs an explicit file
   allowlist and a “do not stage” rule.
6. Is updating or replacing stale `CLAUDE.md` part of Phase 1, a pre-phase governance task, or a
   separate task? Preserve `lego-apis` as the project identity.

### B. Phase 1 — trustworthy green baseline

7. Replace “repair `.venv`” with an evidence-based environment acceptance contract. What exact
   checks prove the environment is healthy, and under what observed failure may it be recreated?
8. Choose the Ruff policy:
   - fix all findings mechanically;
   - permit narrowly documented per-line/per-file exceptions;
   - change global lint configuration.
   State which is allowed and how exceptions are justified.
9. Decide how to handle hard-coded personal input paths in
   `scripts/consolidate_pab_parts.py`. Line wrapping alone makes lint green but leaves
   machine-specific paths in source. Is parameterizing these paths in scope, and if so, does that
   violate Phase 1's “no behavior changes” gate?
10. Decide whether the `SIM102` rewrite is accepted as behavior-preserving mechanical cleanup.
11. Decide the mypy policy for the three untyped containers: precise annotations, broader typing
    cleanup, or documented exclusion. Provide expected type shapes if annotations are required.
12. Decide Bandit's XML ruling. Recommended default: use `defusedxml` for user-supplied BrickLink
    XML rather than waive `B405/B314`. If accepted, specify dependency group, import API, expected
    error behavior, and regression tests. Reconcile this with Phase 1's “config/moves only; no
    behavior changes” statement.
13. Decide whether dependency lock changes caused by an XML-parser dependency belong in their own
    task/commit.
14. Define the `pip-audit` contract. It requires vulnerability data from the network, while Codex
    execution is intended to be offline/no-live-network. Choose among:
    - allow non-provider network for the audit;
    - use a documented cached/offline audit method;
    - move `pip-audit` outside the mandatory local pre-commit gate;
    - explicitly waive it in restricted environments while requiring it elsewhere.
    Specify which gate is authoritative.
15. Should formatting hooks validate with `--check` instead of mutating during a gate? If hooks
    remain mutating, task instructions must require a post-hook diff inspection.
16. Define the canonical commands, including `UV_CACHE_DIR` behavior, for:
    - unit tests;
    - Ruff check;
    - Ruff format check;
    - mypy;
    - Bandit;
    - dependency audit;
    - full pre-commit.
17. Define “Phase 1 green” if network-dependent audit infrastructure is unavailable for reasons
    unrelated to source.

### C. Phase 2 — fixture-backed export contract

18. Confirm whether a sanitized subset of the ignored local provider report may be committed.
    If owner confirmation is required, specify a fixture that can instead be constructed from
    synthetic values without copying ignored data.
19. Define the fixture's minimum row matrix. It should cover, at minimum:
    - available opaque;
    - available transparent;
    - available special;
    - unavailable catalog color;
    - multiple element IDs;
    - alternate source part numbers;
    - price/currency;
    - a zero-result provider query if shared with Phase 3.
20. Define a provenance header or companion README for the fixture: synthetic/sanitized status,
    source schema, date, omitted fields, and explicit assertion that it contains no
    credentials/PII.
21. Reconcile Phase 2 with tests that already exist. Specify which inline tests are retained,
    converted to the file fixture, expanded, or considered already complete. Avoid duplicate
    tests that prove the same contract.
22. Define “byte-identical double export.” The manifest contains `exported_at`, source path/hash,
    and source Git commit. Must callers provide a fixed timestamp, should reproducible mode derive
    one, or is determinism intentionally modulo volatile fields?
23. Define all checksum-verification cases required:
    CSV tamper, missing file, missing file record, row-count mismatch, provider-provenance count
    mismatch, malformed manifest, and unsupported schema version. Mark required versus optional.
24. Define whether `verify_bundle()` must reject unexpected extra files and whether manifest file
    paths require traversal/symlink defenses.
25. Define failure atomicity. If export fails after creating the output directory, may a partial
    bundle remain? If not, specify temporary-directory/replace behavior.
26. Define exact Phase 2 no-network proof. Tests should fail if a network function is invoked, not
    merely happen to pass while offline.

### D. Phase 3 — refresh/promote workflow and source audit

27. Name the workflow document and define its audience, canonical commands, credentials
    prerequisites, locale handling, review checkpoints, rollback, and snapshot promotion target.
28. Resolve the mismatch between “checklist executable by a person with credentials” and the
    unverified health of the unofficial Pick a Brick endpoint. Must the checklist label live
    refresh as unverified until an owner performs a smoke test?
29. Define the source-audit artifact:
    - filename and location;
    - JSON/CSV schema;
    - document type and schema version;
    - stable ordering;
    - fetched-at and locale;
    - queried IDs;
    - IDs with zero rows;
    - IDs with non-exact results;
    - counts and relationship to raw/normalized outputs.
30. Precisely define “zero rows.” Distinguish:
    - no provider results;
    - results returned but no exact element match;
    - exact match that is not currently available;
    - request error or malformed payload.
31. Decide whether audit information belongs:
    - inside the main provider report;
    - as a companion processed artifact;
    - both, with one canonical source.
32. Define a fixture-driven seam for the report script. The current CLI fetches credentials and
    network data before building outputs. Should pure report/audit builders be tested directly,
    or should the CLI gain explicit fixture/input options?
33. Define whether raw payloads and audit outputs are written atomically and how filename
    collisions or repeated refreshes are handled.
34. Add ownership rules for `data/raw`, `data/processed`, `outputs`, `fixtures`, and `secrets`.
    Decide whether this is part of the workflow document, a separate governance document, or
    updates to existing READMEs.

### E. Phase 4 — decisions to park now, not implement

35. Record the exact trigger for beginning schema-v2 design and the separate trigger for
    implementation. “A real parts purchase” must have an owner-verifiable yes/no signal.
36. Define the three availability states semantically. The current upstream row has overlapping
    fields (`element_ids`, `element_id`, `availability`, `pab_available`). Specify truth-table
    mapping and treatment of unknown/error states.
37. Define stable keys and cardinality for `unit_palettes.csv` and
    `unit_color_elements.csv`. Is the latter one row per unit/color, per element, or per
    unit/color/element/locale?
38. Define money representation. Recommended default: integer minor units plus ISO currency;
    formatted strings are display-only. Specify locale, price selection among multiple available
    elements, and null/stale behavior.
39. Define fetched-at granularity and staleness policy: bundle, provider, row, or price.
40. Define schema-version negotiation and v1 compatibility:
    - separate v1 and v2 commands or a `--schema-version` option;
    - filenames and output directories;
    - guarantee that v1 remains byte-identical;
    - duration/deprecation policy.
41. Define manifest diff-summary inputs and semantics. A diff requires a previous approved bundle:
    where is it supplied, and how are added/removed/reclassified/price-changed rows keyed?
42. Decide finish-policy behavior for new colors: fail closed, classify via maintained mapping,
    or emit an explicit unknown finish. Define the triage workflow.
43. Name the Mosaic Studio contract tests that must pass and how cross-repository validation is
    run without creating runtime coupling.

### F. Phase 5 — promotion and consumer evidence

44. Reconcile “second consumer” with current evidence. `lego-moc-backlog` has a readiness/status
    integration, not necessarily a verified consumer of the dataset contract. What qualifies as
    a real contract consumer?
45. Name the second verified consumer and the evidence required before promotion.
46. Identify the authoritative `shared-assets` location and ownership model. It is outside this
    repository's current write boundary, so promotion must be a separately authorized operation.
47. Define what moves versus what remains:
    contract/schema documentation, mapping tables, generated bundles, fixtures, and provider
    generation code.
48. Define versioning, compatibility, and change-approval rules after promotion.

## Required deliverables

Produce the following in this order.

### 1. Architecture review

Create `docs/product/hardening-architecture-review.md` containing:

- a short current-state assessment;
- corrections to stale assumptions in the existing plans;
- a decision table answering every question above by number;
- explicit owner questions, grouped into one compact approval block;
- a revised phase/trigger table;
- risks and stop conditions;
- recommended edits to `CODEX-PLAN.md` and the high-level product plan.

Do not bury unresolved choices in prose. Every unresolved choice must have an owner, recommended
default, consequence, and blocking phase.

### 2. Decision and governance updates

Propose exact additions to `DECISIONS.md`, `CONTEXT.md`, `CLAUDE.md`, and relevant ownership
READMEs. Do not silently rewrite historical decisions.

If owner answers are required before these edits can be final, provide patch-ready proposed text
with clearly marked placeholders.

### 3. Executable task specifications

After decisions for a phase are complete, create:

- `CODEX-TASKS-PHASE1.md`
- `CODEX-TASKS-PHASE2.md`
- `CODEX-TASKS-PHASE3.md`

Do not create executable Phase 4 or Phase 5 task files while their triggers remain unsatisfied.
Create design-decision placeholders instead if useful.

Each phase task file must contain:

1. purpose and non-goals;
2. preconditions and required owner rulings;
3. starting branch/tag assumptions;
4. ordered numbered tasks;
5. one commit boundary and proposed commit message per task;
6. exact file allowlist per task;
7. explicit files/directories that must not be staged or modified;
8. exact implementation instructions with no architectural choices left to Codex;
9. tests to add or update;
10. canonical validation commands and expected outcomes;
11. grep gates for forbidden patterns, secrets, personal paths, and accidental network use;
12. acceptance criteria;
13. rollback guidance;
14. stop-and-ask conditions;
15. required `CODEX-TASKS-PHASE<n>-RULINGS.md` format if an unforeseen ambiguity remains.

Tasks must be independently reviewable and as small as practical. Separate:

- configuration/moves from behavior;
- dependency changes from code changes;
- fixture additions from production behavior;
- provider refresh logic from offline export logic;
- cross-repository work from this repository's work.

### 4. Final execution readiness summary

End with a compact table:

| Phase | Ready? | Remaining blocker | Owner | First Codex command after approval |
|---|---|---|---|---|

The desired result is that a fresh Codex session can read `AGENTS.md` plus one phase task file,
execute only the allowlisted work, and stop with objective pass/fail evidence.

## Review standard

Optimize for total project cost, not document brevity. Spend detail where it prevents a later
judgment call, cross-project mistake, hidden network dependency, non-reproducible output, or
ambiguous acceptance test. Keep routine mechanical instructions concise.
