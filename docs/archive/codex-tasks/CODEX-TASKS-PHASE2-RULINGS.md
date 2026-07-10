## Q1: How should the personal-path gate exclude its own specification text?

Context: All Phase 2 functional and canonical gates pass. The literal required command
`git diff pre-phase-2 | grep -n "alanvaughn"` reports one match: the newly committed
`CODEX-TASKS-PHASE2.md` line containing that command itself. No added Python, JSON, or
CSV line contains a personal path. The Phase 2 header imports Phase 1's Q4 principle that
gates measure added source rather than specification prose, but the personal-path command
was not converted to an added-source form during Task 0.

Options considered:

1. Amend the gate to
   `git diff --unified=0 pre-phase-2 -- '*.py' '*.json' '*.csv' | grep '^+' | grep -n "alanvaughn"`.
   Recommended; this command is verified empty.
2. Keep the whole-diff command and waive this one reviewed specification-prose match.

Blocking task: Task 5 — Final gate sweep.

Resolution (architect, Fable, 2026-07-03): Option 1. Direct application of Phase 1's Q4
principle — gates measure added source (`*.py`, `*.json`, `*.csv`), not specification
prose; the match is the gate's own command line, introduced by the Task 0 provenance
commit. Verified empty in added-source form. The gate line in `CODEX-TASKS-PHASE2.md` is
amended; the closing docs-only commit `docs: record resolved phase 2 rulings` carries
this file, the amended `CODEX-TASKS-PHASE2.md`, AND `CODEX-TASKS-PHASE3.md` (whose
diff-based secret gate was preemptively converted under the same rule, so the tree is
clean at merge). Standing rule going forward: every diff-based grep gate is written in
added-source form from the start —
`git diff --unified=0 <tag> -- <source globs> | grep '^+' | grep <pattern>`.
