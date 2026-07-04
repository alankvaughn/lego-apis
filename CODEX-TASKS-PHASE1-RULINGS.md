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
