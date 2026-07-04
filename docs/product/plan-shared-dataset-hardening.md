# Plan: Hardening lego-apis Offerings as Shared Assets for Mosaic Studio

Status: draft 2026-07-03. High-level planning only; no implementation sequencing beyond phase order.

## 1. Assessment — where the two projects stand today

### Mosaic Studio backlog items that depend on inventory and color data

From `mosaic-studio/docs/roadmap.md`:

- **Track 1 — Color intelligence** (highest leverage): Palette Map, substitution preview, palette interventions, CIEDE2000 decision. Stage 2's cost deltas ("collapsing these 3 colors saves ~$X") are explicitly blocked on Track 2 price metadata.
- **Track 2 — Inventory & acquisition** (the direct consumer of lego-apis):
  - Stage 0: snapshot governance — documented refresh workflow, staleness surfaced in-app, old-project behavior on palette version change.
  - Stage 1: import formats beyond V1 CSV (Rebrickable set export, BrickLink XML).
  - Stage 2: availability **and price** on palette colors via the lego-apis snapshot interface.
  - Stage 3: build cost estimate (total and per-color).
  - Stage 4: wanted-list export for missing parts (BrickLink XML first).
- Phase 10 item 6 shipped available-color counts per unit/finish — evidence the app already leans on snapshot fidelity.

### What is already working

- The dataset export interface (Candidate A, `spec-dataset-export-interface.md`) is implemented: `lego-apis/scripts/export_mosaic_snapshot.py` produces a deterministic `unit_palettes.csv` + `manifest.json` bundle with checksums, provider IDs, and versioned finish/ordering policies. Mosaic Studio's committed snapshot (schema v1, 262 rows, exported 2026-06-30 from provider fetch 2026-06-24) verifies against it. The boundary — no code imports, offline-first consumer — is holding.

### Gaps

- The exported CSV carries no availability status, element/design IDs, or price; those live only in the manifest or upstream provider report. Track 2 stages 2–3 cannot be built on schema v1.
- Snapshot staleness is knowable but not surfaced anywhere (Track 2 stage 0 is unowned on the producer side: no documented refresh cadence or promotion checklist).
- `available_colors.csv` legacy seed still ships in mosaic-studio with no retirement decision.
- lego-apis hygiene debt (its own CONTEXT.md follow-ups): broken `.venv`, unresolved ruff findings, missing ownership rules for raw/processed/output data.
- The provider refresh depends on credentials plus an unofficial LEGO endpoint; there is no fixture-backed path to exercise the export pipeline without a live fetch.

## 2. Plan — three workstreams

### Workstream A: Harden lego-apis as a data producer

1. Clear hygiene debt so validation gates mean something: repair `.venv`, get ruff clean, keep pre-commit green.
2. Make export testable without credentials: committed fixtures for the provider report; contract tests (extend `tests/test_export_mosaic_snapshot.py`) asserting determinism, checksum verification, and failure on unknown finish/duplicate keys.
3. Document the refresh → export → review → promote workflow as a checklist (owning Track 2 stage 0 from the producer side), including the source-audit principle: every refresh records which queried IDs returned zero rows.
4. Define ownership rules for `data/raw`, `data/processed`, `outputs/`, and `secrets/` (existing CONTEXT.md follow-up).

### Workstream B: Dataset interface v2 — the shared-asset contract

Design schema v2 of the mosaic snapshot jointly with mosaic-studio (it is the named dependency for Track 2):

- Add per-row availability status using the established three-state model: known in catalog / has element ID / currently PaB-available — availability as badges, not row filtering. Include NOT_AVAILABLE rows (policy change from v1's "exact AVAILABLE only"), letting the consumer filter.
- Add identity fields (element ID, design ID, Rebrickable color ID) to a richer companion file (`unit_color_elements.csv`, already anticipated by the spec) rather than widening `unit_palettes.csv`.
- Add price, currency, locale, and fetched-at as explicitly volatile metadata — catalog visibility, not live calls, feeding Track 2 stages 2–3 and Track 1's substitution cost deltas.
- Version everything: schema_version 2, finish/ordering policy versions carried forward, manifest diff summary ("added/removed/reclassified rows") as a required promotion artifact.
- Keep v1 consumers working: v2 export must still emit a valid v1 bundle or a documented migration.

### Workstream C: Promotion to workspace shared assets

Apply the workspace two-real-consumers rule (RFC-0001): lego-apis data is already referenced by mosaic-studio and lego-moc-backlog, so promotion is justified.

- Candidates for `shared-assets/`: the snapshot **schema/contract documentation** (not the data), and a cross-provider color-identity mapping table (element ↔ design ↔ Rebrickable ↔ BrickLink IDs) — the "identity mapping as first-class capability" theme from the lego-apis roadmap.
- The data bundles themselves stay committed in each consumer (per Candidate A's reasoning: offline-first, reviewed promotion, no runtime coupling). Shared-assets holds the contract; consumers hold approved copies.
- Resolve RFC-0001's open accountability question for this case by naming lego-apis the owner of the contract and each consumer the owner of its committed snapshot.
- Future consumers (wanted-list guardrails UI, clearance scanner) adopt the same manifest/checksum pattern rather than inventing new copies.

## 3. Sequencing and triggers

1. **A first** — hardening is prerequisite trust for everything downstream; it needs no mosaic-studio coordination.
2. **B when Track 2 triggers** — mosaic-studio's roadmap gates Track 2 on "the first time parts are actually being purchased for a build." The v2 schema design can start earlier as a spec, but export implementation waits for that trigger.
3. **C after B stabilizes** — promote the contract once v2 has two verified consumers, not before (avoid enshrining a schema that hasn't survived contact with a second consumer).

## 4. Out of scope (reaffirmed)

Live provider calls in Mosaic Studio's generation loop; provider credentials outside lego-apis; a published data package (Candidate B) or read API (Candidate C) — revisit only if consumer count or update frequency grows materially.
