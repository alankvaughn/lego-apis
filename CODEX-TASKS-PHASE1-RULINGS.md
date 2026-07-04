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
