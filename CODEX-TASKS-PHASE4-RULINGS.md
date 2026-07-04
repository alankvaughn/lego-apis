# CODEX-TASKS-PHASE4 — Rulings

Format as `CODEX-TASKS-PHASE1-RULINGS.md`: one `## Q<n>` block per stop-and-ask event,
each with context, options considered, blocking task, and a dated architect resolution.

**Status at handoff: no execution rulings yet.** Phase 4-impl has not run. This file is a
stub carrying (1) the pre-settled design decisions Codex must treat as fixed, and (2) the
one sub-choice most likely to trigger a stop-and-ask, pre-resolved so execution is not
blocked. Codex appends new `## Q<n>` entries here if it hits anything else.

## Pre-settled design decisions (not stop-and-ask — do not re-open)

- **OPEN-1 (RGB for non-buyable rows) → excluded rows.** Owner ruling 2026-07-04: v2
  emits buyable colors only (`pab_available and availability=="AVAILABLE"`). No catalog
  RGB map; `rgb` is always sourced from `color_hex`. Authority:
  `docs/product/hardening-architecture-review.md` §2 addendum #5; spec §3, §10.
- **OPEN-2 (output path) → pattern-driven.** `outputs/mosaic-dataset-v<n>/`; v1 keeps
  `outputs/mosaic-dataset/`, v2 uses `outputs/mosaic-dataset-v2/`. Authority: review §2
  addendum #6; spec §6.
- **Q36 superseded.** No three-state availability badge. Non-buyable/error states live in
  the audit artifact only.

## Pre-resolved sub-choice

### Q0 (pre-execution): element-grain inclusion — available-only vs all elements

Context: The owner's "exclude non-buyable" ruling was made at the color grain. Its natural
application at the element grain (spec §4.2) is to list only a buyable color's **available**
elements. The alternative is to list every element ID of a buyable color with an
`is_available` flag.

Options considered:

1. **Available-only** (recommended, spec default): `unit_color_elements.csv` contains only
   members of `available_element_ids`; column set omits `is_available` (always true);
   `is_best` marks the priced element. Consistent with the owner's obtainability priority.
2. All elements with an explicit `is_available` column: preserves alternate element IDs
   not currently sold.

Blocking task: Task 1 (element builder).

Resolution (architect, Fable, 2026-07-04): Option 1, unless the owner directs otherwise
before Task 1. Recorded as the spec default (§4.2 note). If the owner later wants alternate
element IDs retained, that is a bounded change (add the column, widen the source set) and
gets its own `## Q<n>` entry here.

## Execution rulings

_None yet — appended by Codex during Phase 4-impl._
