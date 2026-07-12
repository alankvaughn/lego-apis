# Wanted-List Price Guardrails MVP

Status: **APPROVED — implementation-ready** (owner, 2026-07-11). Originally authored
2026-07-07 as a direction sketch during the cross-project vision handoff
(`lego-moc-backlog/VISION.md`); promoted 2026-07-11 with all §5 decision points ruled
(rulings recorded in §5 and `DECISIONS.md` 2026-07-11). This specs the roadmap's "Early
MVP Shape" (`docs/product/roadmap.md`); the roadmap's "Wanted List Update Rules To
Preserve" are normative inputs, restated in §4. Execution plan:
`CODEX-TASKS-WANTED-LIST.md`. Implementation grounding in existing code: §8.

## 1. Problem

The first named use case of this workspace: a BrickLink wanted-list user overpays for parts
LEGO sells directly. The data assets to answer this exist in pieces — BrickLink XML
handling (`providers/bricklink/`, defusedxml-hardened in Phase 1), Rebrickable catalog
mapping, PaB availability + pricing fetch (the unit-color report machinery), identity
mappings (`shared/mappings/`) — but no workflow connects them into the decision output:
*suggested max-price updates with explanations*.

## 2. Design direction

A pipeline of pure, fixture-testable stages, matching the decomposition that made
`report_unit_color_availability.py` hardenable (pure builders separated from fetching):

1. **Import** — parse a BrickLink wanted-list XML export (defusedxml, per Phase 1 ruling
   Q12) into normalized rows: item number, color id, condition, max price, quantity.
   Never mutate the source file (roadmap rule).
2. **Map** — resolve BrickLink (item, color) → Rebrickable part/color → LEGO element IDs,
   via `shared/mappings/` + Rebrickable. Identity mapping is a first-class capability
   (roadmap): keep design ID, item number, element ID, color IDs as separate fields, never
   conflate. Every row gets a mapping outcome; unmapped/ambiguous rows are **preserved and
   marked for manual review**, never dropped (roadmap rule). Misses are auditable: emit a
   mapping-audit artifact using the established result-taxonomy pattern (review Q29/Q30).
3. **Price** — for mapped element IDs, get PaB availability + price. Offline-first: the
   pipeline consumes a *processed PaB report* (fetched separately by the owner via the
   existing credentialed refresh path), so stages 1–4 run with zero network. The fetch
   stage is the only live-path component and follows the runbook/UNVERIFIED discipline.
4. **Suggest** — apply the max-price policy. Default (roadmap): suggested BrickLink max =
   LEGO direct price − $0.01; policy configurable, percentage-based alternate as a named
   future policy. Output per row: current max, suggested max, LEGO price, availability,
   mapping confidence, and an explanation string. Condition set to `N` on generated rows;
   quantity left blank in suggestion outputs where the format allows, preserved only where
   needed for valid XML (roadmap rules).
5. **Emit** — dry-run first, always: a review CSV (human) and an updated wanted-list
   XML artifact (BrickLink-importable), written to `outputs/`, source untouched. No
   BrickLink API write-back in this MVP, or before an explicit separate decision.

The same map + price stages are the reuse surface for the roadmap's clearance-set
evaluation later — keep them import-format-agnostic internally.

## 3. Relationship to the element-enrichment interface

`spec-element-enrichment-interface-v1.md` (the lego-moc-backlog seam) consumes the same
two-source pattern (Rebrickable catalog + PaB availability/price) with a different watch
list. Direction: factor the shared fetch/normalize helpers so both are thin consumers of
one PaB/Rebrickable layer. Sequencing either first is fine; whichever lands second should
refactor toward sharing rather than duplicate.

## 4. Normative inherited rules

No live calls or credentials in tests or agent-executed tasks; fixtures synthetic
(review Q18 discipline). Dry-run before any mutation; never overwrite the source XML.
Unmapped rows stay visible. Money as typed fields (`price_cents`, ISO-4217 `currency` —
Q38 convention). Provenance on provider-backed rows (source, fetched_at, locale). Audit
artifacts for every provider query batch. The localhost review UI described in the roadmap
("Wanted List UI Requirements To Preserve") is **explicitly deferred, not dropped** —
automation first, UI later.

## 5. Decision points

All four points ruled by owner 2026-07-11 (recorded in `DECISIONS.md`):

| # | Question | Ruling |
|---|---|---|
| OPEN-1 | PaB price source for arbitrary wanted-list elements | **RULED: generic watched-element report**, shared with the element-enrichment interface. A new live-path script (`providers/lego-com/pick-a-brick/report_watched_elements.py`) takes a watch list of element IDs, emits a processed watched-element report + audit artifact. The wanted-list pipeline and the future enrichment exporter are both offline consumers of this one report shape. |
| OPEN-2 | Mapping confidence model | **RULED: coarse enum** `exact` / `assumed` / `ambiguous` / `unmapped`; only `exact` rows get auto-suggested prices. |
| OPEN-3 | Where the max-price policy lives | **RULED: config file** — `config/wanted-list-policy.json` (committed, non-secret), with a `policy_version` field; CLI may point at an alternate file but carries no policy values. |
| OPEN-4 | Rows whose suggested max ≥ current max | **RULED: include** with `no_change` marker — completeness aids review. |
| RESOLVED | No write-back to BrickLink in MVP | Roadmap non-goal |
| RESOLVED | Dry-run artifacts to `outputs/`, gitignored | Repo data-ownership rules |

## 6. Non-goals

- BrickLink API write-back or any automated purchasing.
- Marketplace price *history* or trend analysis.
- The localhost review UI (deferred; requirements preserved in roadmap).
- Clearance-set evaluation (next consumer of the same stages, not this MVP).
- Perfect identity mapping before useful output — unmapped rows marked for review *is*
  the designed behavior, not a deficiency to fix first.

## 7. Acceptance signals

- Given a fixture wanted-list XML + fixture PaB report: pipeline emits review CSV,
  updated XML, and mapping-audit artifact, deterministically, zero network.
- Source XML byte-identical after every run.
- Every input row accounted for in the output exactly once (mapped-and-priced,
  mapped-not-buyable, or marked-for-review).
- A generated XML round-trips through the BrickLink importer (owner-verified once, live,
  recorded like a runbook smoke test).

## 8. Implementation grounding (added at promotion, 2026-07-11)

A prototype of the full chain already exists in `providers/bricklink/`:
`import_wanted_list.py` (XML → normalized JSON; defusedxml-hardened),
`map_wanted_list_rebrickable.py` (live Rebrickable mapping),
`compare_wanted_list_pick_a_brick.py` and `report_wanted_list_pick_a_brick.py`
(comparison + CSV/Markdown reports, including the minus-one-cent policy). These are
**reference implementations, not the deliverable**: they read/write gitignored
`data/processed/` state, the mapper is live-path-entangled, none are fixture-tested, no
confidence enum, no mapping-audit artifact, no XML emit, policy hardcoded.

The MVP productionizes this chain per §2:

- **Pipeline:** new `scripts/wanted_list_guardrails.py` — pure stage builders + CLI
  dispatch, fail-closed, deterministic; the `export_mosaic_snapshot.py` discipline.
  Reuses `providers/bricklink/import_wanted_list.py` normalization by import.
- **Offline inputs:** normalized wanted list (stage 1); a Rebrickable part-mapping
  report (owner-refreshed via the existing live mapper path); the color crosswalk
  (`color_id_crosswalk.csv`, shipped 2026-07-09); the watched-element PaB report
  (OPEN-1 ruling). Zero network in stages 1–4 and in all tests.
- **Outputs:** review CSV, BrickLink-importable XML, and mapping-audit artifact under
  `outputs/wanted-list-guardrails/`, gitignored; source XML never touched.
- **Live path:** `report_watched_elements.py` + the existing mapper refresh, operated
  via `docs/product/wanted-list-runbook.md` with the UNVERIFIED checkbox discipline.
- **Untouchables:** `scripts/export_mosaic_snapshot.py` and its tests (CLAUDE.md
  dataset-contract rule); the v1/v2 export paths; `report_unit_color_availability.py`
  behavior (the new watched-element script is a sibling, not an edit).
