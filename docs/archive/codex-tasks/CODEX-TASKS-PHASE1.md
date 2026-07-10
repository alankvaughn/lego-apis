# CODEX-TASKS-PHASE1 — Green Baseline

Decision authority: `docs/product/hardening-architecture-review.md` (Q7–Q17).
Execute tasks in order, exactly as written. Any ambiguity: STOP, record a question in
`CODEX-TASKS-PHASE1-RULINGS.md` (format at end), do not improvise.

## Purpose

Make every validation gate trustworthy: stale Claude context replaced, ruff/mypy/bandit
clean, gate commands canonical. After this phase, a red check means a real problem.

## Non-goals

Provider behavior changes (beyond the approved defusedxml switch); lint-config changes;
touching `data/`, `outputs/`, `secrets/`, fixtures; network access of any kind;
removing personal paths from `consolidate_pab_parts.py` (Phase 3 owns that).

## Preconditions

1. Baseline planning commit exists on `main`; tag `pre-phase-1` points at it.
2. Environment acceptance (do NOT "repair" anything unless this fails):
   - `UV_CACHE_DIR=.uv-cache uv run python -c 'import sys; print(sys.version)'` → 3.14.6
   - `UV_CACHE_DIR=.uv-cache uv run pytest tests/ -q` → 20 passed
   If either fails for environment (not source) reasons: STOP, report; recreation
   (`uv venv` + `uv sync --locked`) only after recording the observed failure in the
   RULINGS file.

## Branch / tag

Start: `git switch -c phase-1-green-baseline pre-phase-1`. One commit per task, messages
as given. Never `git add -A`, `-u`, or `.` — explicit paths only.

## Global do-not-stage list (hard stop if staged)

`docs/research/ecosystem-survey/`, `docs/research/lego-data-reference.md`, `.claude/`,
`secrets/`, `data/raw/`, `data/processed/`, `outputs/`, `.venv/`, `.uv-cache/`, any
`*_cache*` directory, `uv.lock` (except Task 4).

## Canonical validation commands

All from repo root, prefix `UV_CACHE_DIR=.uv-cache`:

| Gate | Command | Expected |
|---|---|---|
| tests | `uv run pytest tests/ -q` | all pass, count ≥ 20 |
| lint | `uv run ruff check .` | 0 findings |
| format | `uv run ruff format --check .` | 0 files would be reformatted |
| types | `uv run mypy` | Success: no issues |
| security | `uv run bandit -c pyproject.toml -r .` | 0 findings |
| full (offline) | `SKIP=pip-audit uv run pre-commit run --all-files` | all non-skipped hooks pass |

pip-audit is network-dependent and NOT part of this phase's gate (review Q14).
After any pre-commit run: `git status --short` must show no unexpected modifications
before you stage anything (hooks can mutate files).

---

## Task 1 — Replace stale `CLAUDE.md`; record governance updates

Allowlist: `CLAUDE.md`, `DECISIONS.md`, `CONTEXT.md`, `CODEX-TASKS-PHASE1.md`,
`CODEX-TASKS-PHASE1-RULINGS.md` (the latter two per the Q1 ruling, 2026-07-03)

1. Replace the ENTIRE content of `CLAUDE.md` with exactly:

```markdown
# CLAUDE.md — lego-apis

This is the LEGO provider/API/data workspace. It is NOT Mosaic Studio; that app lives at
`Projects/active/mosaic-studio/` and has its own context.

Read in order:

1. `AGENTS.md` — working rules and project boundaries.
2. `CODEX-PLAN.md` — phase plan for the current hardening effort.
3. `docs/product/hardening-architecture-review.md` — decision authority for that plan.
4. `CONTEXT.md` — project role and relationships.

Rules that override anything else you infer:

- No live provider calls or credentials in tests or Codex-executed tasks.
- `secrets/`, `data/raw/`, `data/processed/`, `outputs/` are local state — never commit.
- The Mosaic Studio dataset contract is `scripts/export_mosaic_snapshot.py` plus
  `tests/test_export_mosaic_snapshot.py`; changes to either require an approved spec.
- Stage files by explicit path only.
```

2. Append to `DECISIONS.md`:

```markdown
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
```

3. In `CONTEXT.md`, replace the two "Known Follow-ups" bullets
   "Recreate or repair `.venv` after migration; moved scripts still reference the old path."
   and "Resolve existing `ruff` findings before treating lint as a clean validation gate."
   with:

```markdown
- `.venv` verified healthy 2026-07-03 (Python 3.14.6); acceptance contract in
  `docs/product/hardening-architecture-review.md` Q7.
- Lint/type/security gates being cleared in hardening Phase 1 (see `CODEX-PLAN.md`).
```

Commit: `docs: replace stale CLAUDE.md and record hardening decisions`

Acceptance: `CLAUDE.md` contains no Mosaic Studio implementation instructions;
`grep -c "mosaic" CLAUDE.md` ≤ 3 (amended per RULINGS Q1: the boundary path and the two
dataset-contract filenames are the only permitted matches).

## Task 2 — Ruff: fix all 14 findings mechanically

Allowlist: only files reported by `uv run ruff check .` (expected: 13 E501 line-length,
1 SIM102 nested-if).

- Wrap/reflow long lines; collapse the SIM102 nested conditional. Pure formatting-level
  edits; no logic, string-content, or data changes. In `scripts/consolidate_pab_parts.py`
  wrap lines ONLY — do not alter or remove the path strings (Phase 3 owns that).
- Forbidden: `noqa` comments, `pyproject.toml` edits, behavior changes. If a finding
  cannot be fixed without changing behavior: STOP → RULINGS file.

Commit: `style: resolve ruff E501 and SIM102 findings`

Acceptance: lint gate 0 findings; format gate clean; tests unchanged (same pass count).

## Task 3 — Mypy: annotate the three flagged variables

Allowlist: only the two files reported by `uv run mypy`.

Add precise annotations to exactly the three flagged variables — the narrowest container
type consistent with usage (e.g. `dict[str, list[str]]`, not `dict`). Per RULINGS Q2:
`TypedDict` record definitions are permitted (defined beside the builders they describe),
and annotation-only return-type changes to the precise record type are allowed. Forbidden:
`Any`, `type: ignore`, runtime logic changes. Ambiguous inference: STOP → RULINGS.

Commit: `types: annotate untyped containers flagged by mypy`

Acceptance: types gate passes; tests unchanged.

## Task 4 — Add defusedxml dependency (lockfile-only commit)

Allowlist: `pyproject.toml`, `uv.lock`

Add `"defusedxml"` to the `api` dependency group. Run `UV_CACHE_DIR=.uv-cache uv lock`
(local resolution; if it attempts and fails network access: STOP → RULINGS — the owner
must run the lock step). No other pyproject changes.

Commit: `deps: add defusedxml for BrickLink XML parsing`

Acceptance: `git diff pre-phase-1 -- pyproject.toml` shows only the one added line.

## Task 5 — Switch BrickLink XML parsing to defusedxml + safety test

Allowlist: files under `providers/bricklink/` that import `xml.etree.ElementTree`
(find with `grep -rln "xml.etree" providers/bricklink/`), plus new
`tests/test_bricklink_xml_safety.py`.

1. Replace every `import xml.etree.ElementTree as ET` (or equivalent) with
   `import defusedxml.ElementTree as ET`. Change imports only; parsing call sites keep
   working because defusedxml mirrors the API. Exceptions propagate — add no handlers.
2. New test `tests/test_bricklink_xml_safety.py`:
   - a minimal valid wanted-list XML string parses successfully through the changed
     module's parse entry point;
   - an entity-expansion payload (`<!DOCTYPE x [<!ENTITY a "...">]>` referencing `&a;`)
     raises a `defusedxml` exception (assert via `pytest.raises` on
     `defusedxml.EntitiesForbidden` or the module's documented base class).

Commit: `fix: parse BrickLink XML with defusedxml (B405/B314)`

Acceptance: security gate 0 findings; new test passes; no remaining
`grep -rn "xml.etree" providers/` matches.

## Task 6 — Final gate sweep (no commit unless drift found)

Run every canonical command; paste outputs into the session summary. All green per the
table (pip-audit excluded). If a hook mutated files, inspect the diff; if the mutation is
a legitimate format fix, include it in an additional
`style: apply ruff format` commit — otherwise STOP.

## Grep gates (must all be empty at phase end, run against the branch diff)

```
git diff pre-phase-1 --name-only | grep -E "^(data|outputs|secrets|docs/research)/"
git diff pre-phase-1 | grep -iE "api[_-]?key|token|secret[^s/]"
git diff pre-phase-1 | grep -n "alanvaughn"        # no NEW personal paths (existing ones in consolidate_pab_parts.py are wrapped, not added)
git diff --unified=0 pre-phase-1 -- '*.py' | grep '^+' | grep -n "noqa\|type: ignore"   # amended per RULINGS Q4: added Python source lines only
grep -rn "xml.etree" providers/
```

Note: the third gate tolerates context lines from wrapping existing paths in
`scripts/consolidate_pab_parts.py`; any alanvaughn path in a NEW file or new string is a
failure.

## Rollback

Each task is one commit: `git revert <sha>`. Whole phase: `git switch main` and delete
the branch; `pre-phase-1` marks the untouched state.

## Stop-and-ask conditions

Environment acceptance failure; behavior-changing lint fix; ambiguous mypy type;
network required for `uv lock`; unexpected hook mutations; anything touching the
do-not-stage list; any test count change.

## RULINGS file format (create only if needed)

`CODEX-TASKS-PHASE1-RULINGS.md`: one section per question —
`## Q<n>: <one-line question>` / `Context:` / `Options considered:` /
`Blocking task:` / `Resolution (owner/architect fills in):`
