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

## Q1: What is the exact JSON shape of each diff-summary bucket?

Context: Task 3 fixes the four top-level keys (`added`, `removed`, `reclassified`,
`price_changed`) and the palette/element key tuples, but it does not define how JSON
distinguishes palette additions/removals from element additions/removals. This is a
consumer-visible artifact written into promoted bundles, so choosing a representation in
the implementation or its tests would create contract policy not present in the approved
spec.

Options considered:

1. Nested typed buckets (recommended): `added` and `removed` each contain
   `{palettes: [[unit_type, color_name], ...], elements:
   [[unit_type, rebrickable_color_id, element_id], ...]}`; `reclassified` and
   `price_changed` are lists of records containing `key`, `before`, and `after`. This is
   explicit, deterministic, and preserves both entity types.
2. Flat lists with a `type` discriminator on every record.
3. Flat mixed key arrays inferred by tuple length. Rejected as implicit and brittle.

Blocking task: Task 3 — bundle diff (`--diff-against`).

Resolution (owner/architect, 2026-07-04): **Option 1 — nested typed buckets.** Owner
confirmed. The `added` and `removed` buckets each split into `palettes` and `elements`
key lists; `reclassified` and `price_changed` are lists of `{key, before, after}` records.
This is now specified normatively in `spec-dataset-export-interface-v2.md` §6.1 (exact
shape below), so it is contract policy, not an implementation choice. Codex applies the
amended spec, not its own reading.

Exact shape (authoritative copy in spec §6.1):

```json
{
  "added":   {"palettes": [["<unit_type>", "<color_name>"], ...],
              "elements": [["<unit_type>", <rebrickable_color_id>, "<element_id>"], ...]},
  "removed": {"palettes": [...], "elements": [...]},
  "reclassified": [
    {"key": ["<unit_type>", "<color_name>"], "before": "<finish>", "after": "<finish>"}
  ],
  "price_changed": [
    {"key": ["<unit_type>", "<color_name>"],
     "before": {"price_cents": <int>, "currency": "<ISO-4217>"},
     "after":  {"price_cents": <int>, "currency": "<ISO-4217>"}}
  ]
}
```

Scope notes folded into the spec: `reclassified` is **palette-only** (finish is the only
reclassifiable scalar in the buyable-only design; availability no longer varies and
`is_best` changes surface as element add/remove). Every list — the two key lists in each
of `added`/`removed`, and the `reclassified`/`price_changed` record lists — is sorted by
its key using the dataset's ordering (unit order, then remaining key fields), so the file
is byte-deterministic for a fixed pair of bundles.

Handoff mechanics: the amended `spec-dataset-export-interface-v2.md` and
`CODEX-TASKS-PHASE4.md` are committed as their own docs commit
`docs: amend phase 4 spec (diff-summary shape)` **before** the Task 3 code commit
(docs/code never share a commit); this RULINGS update rides with that docs commit. Then
Task 3 proceeds and its tests assert this exact shape.
