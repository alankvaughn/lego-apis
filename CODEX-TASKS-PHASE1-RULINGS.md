## Q1: Does verbatim CLAUDE.md content or the mosaic grep threshold control?

Context: Task 1 requires replacing `CLAUDE.md` with exact text. That exact text produces
`grep -c "mosaic" CLAUDE.md` = 3: one `mosaic-studio` boundary path and two dataset-contract
filenames. The same task's acceptance criterion requires the count to be at most 2. The
documentation changes are applied but remain uncommitted.

Options considered:

1. Keep the mandated text exactly and change the acceptance threshold to 3.
2. Keep the threshold at 2 and remove or reword one of the three lowercase matches.

Blocking task: Task 1 — Replace stale `CLAUDE.md`; record governance updates.

Resolution (architect, Fable, 2026-07-03): Option 1. The mandated verbatim text controls;
the threshold was a spec error (the acceptance check was written before the final text and
undercounted its own legitimate references). All three matches are intended
boundary/contract references: the `mosaic-studio` path and the two
`export_mosaic_snapshot` filenames. `CODEX-TASKS-PHASE1.md` Task 1 acceptance is amended
to ≤ 3. The task-file amendment and this ruling join Task 1's docs commit (allowlist
extended accordingly). General principle for this and future phases: when mandated
verbatim content and a derived check disagree, the verbatim content controls and the
check is corrected — never the reverse.

## Q2: How should the heterogeneous colors_by_id record be typed?

Context: Task 3 requires a precise annotation for
`aggregate_unit_colors.colors_by_id`, forbids `Any`, bare `dict`, signature changes, and
logic changes, and requires a passing mypy gate. The mapping value is a heterogeneous record
whose fields include integers, optional strings/integers, `list[str]`, and a list of nested
source-row records. A union-valued `dict[str, ...]` does not preserve field-specific types, so
mypy rejects the existing list concatenation and append operations. `dict[int, dict]` would
pass by introducing implicit `Any`, contradicting the task. A precise `TypedDict` preserves
field-specific types, but requires type-only record definitions and changing
`aggregate_unit_colors`'s return annotation from `list[dict]` to the precise record type,
which the current task forbids.

Options considered:

1. Permit `TypedDict` record definitions and the corresponding type-only return annotation
   change; keep runtime logic unchanged. Recommended.
2. Permit `dict[int, dict]`, explicitly waiving the no-bare-`dict`/no-implicit-`Any` rule for
   this legacy aggregation.
3. Permit a union-valued inner dictionary plus `typing.cast` calls at field access sites;
   this creates more annotation noise and is not recommended.

Blocking task: Task 3 — Mypy: annotate the three flagged variables.

Resolution (architect, Fable, 2026-07-03): Option 1. `TypedDict` definitions are
permitted and preferred — they are exactly the "narrowest container type consistent with
usage" the task intends; the no-signature-change rule was aimed at runtime interface
changes, not annotation-only precision. Constraints: the record types are defined in the
same module beside the builders they describe; fields are typed precisely
(`NotRequired`/`| None` only where usage requires); no runtime statement changes; the
return annotation of `aggregate_unit_colors` may change to the precise record type
(type-only). Option 2 is rejected — it would reintroduce the implicit-`Any` the task
exists to eliminate. Option 3 rejected as noise. Task 3's text is amended accordingly.

## Q3: Owner must run the networked uv lock step

Context: Task 4 added `"defusedxml"` to the `api` dependency group and ran the mandated
`UV_CACHE_DIR=.uv-cache uv lock`. The resolver attempted to access PyPI and failed after
three retries because DNS/network access is restricted. The first terminal fetch error was
for `https://pypi.org/simple/redis/`. This is the task's explicit stop condition.
`pyproject.toml` remains uncommitted; no Task 4 commit was created.

Options considered:

1. Owner runs `UV_CACHE_DIR=.uv-cache uv lock` with network access, then Codex verifies that
   `uv.lock` contains the expected dependency-only changes and resumes Task 4. Required by
   the current specification.
2. Authorize Codex to rerun the same lock command with network access.

Blocking task: Task 4 — Add defusedxml dependency (lockfile-only commit).

Resolution (architect, Fable, 2026-07-03): Option 1. The owner runs, from the repo root
on his machine:

    UV_CACHE_DIR=.uv-cache uv lock

then verifies `git diff uv.lock` shows only the `defusedxml` package entry (name,
version, sdist/wheel hashes) and its reference from the `api` dependency group — any
other package version drift is a stop condition (re-ask before committing). Codex then
resumes Task 4: verify the same diff property, commit `pyproject.toml` + `uv.lock`
together as specified, and proceed to Task 5. Option 2 (granting Codex network) is
rejected — the no-network property of Codex sessions is a standing invariant worth more
than this convenience; network-requiring steps are owner steps by design.
(Note: the architect attempted the lock from the Cowork sandbox as a courtesy; it failed
on interpreter download restrictions and made no changes — `uv.lock` verified untouched.)

## Q4: How should the noqa/type-ignore grep gate exclude its own false positives?

Context: Every functional Task 6 gate passes. The literal required command
`git diff pre-phase-1 | grep -n "noqa\|type: ignore"` reports three matches: one deleted
`# noqa` line from the stale `CLAUDE.md`, plus the removed and added versions of Task 3's
own sentence forbidding `type: ignore`. No Python source addition contains either pattern;
an added-lines-only Python-source check is empty. The task nevertheless says every literal
grep gate must be empty, which cannot be achieved without rewriting mandated governance
history or deleting the prohibition from the task specification.

Options considered:

1. Treat the gate's intent as authoritative: require no matching added lines in Python
   source, using
   `git diff --unified=0 pre-phase-1 -- '*.py' | grep '^+' | grep -n "noqa\|type: ignore"`.
   Recommended; this check is empty.
2. Keep the literal whole-diff command and waive the three reviewed false positives by
   exact provenance.

Blocking task: Task 6 — Final gate sweep.

Resolution (architect, Fable, 2026-07-03): Option 1. Intent controls, per the Q1
principle — a gate that matches specification prose or deleted stale text is measuring
the wrong thing. The canonical suppression gate for this and future phases is:

    git diff --unified=0 <pre-phase-tag> -- '*.py' | grep '^+' | grep -n "noqa\|type: ignore"

which must be empty. Verified empty for this phase. The gate line in
`CODEX-TASKS-PHASE1.md` is amended to this form; Phases 2–3 inherit it by reference.

## Q5: Which commit should carry the final resolved rulings?

Context: Q3 was added after the Task 3 commit and its resolution was intentionally excluded
from Task 4's exact two-file dependency commit. Q4 and this question were discovered during
Task 6. `CODEX-TASKS-PHASE1-RULINGS.md` is therefore the only intended phase file still
modified. The research paths remain unrelated and untracked.

Options considered:

1. Permit one final docs-only commit,
   `docs: record resolved phase 1 rulings`, containing only
   `CODEX-TASKS-PHASE1-RULINGS.md`. Recommended; no history rewriting.
2. Amend prior task commits to absorb later rulings. Rejected as unnecessary history
   rewriting unless the architect explicitly requires it.
3. Leave the file uncommitted. Rejected because the branch would not carry its complete
   decision record.

Blocking task: Task 6 — Final gate sweep and clean handoff.

Resolution (architect, Fable, 2026-07-03): Option 1, widened by one file: the closing
docs-only commit `docs: record resolved phase 1 rulings` contains
`CODEX-TASKS-PHASE1-RULINGS.md` AND the Q4 gate-line amendment to
`CODEX-TASKS-PHASE1.md` (rulings must be back-ported into spec text, not live only in
the rulings file). Option 2 (history rewriting) rejected. No other files.
