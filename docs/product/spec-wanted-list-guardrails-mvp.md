# Wanted-List Price Guardrails MVP — Direction Sketch

Status: **DRAFT — direction sketch, not implementation-ready.** Authored 2026-07-07 as part
of the cross-project vision handoff (`lego-moc-backlog/VISION.md`). This specs the roadmap's
"Early MVP Shape" (`docs/product/roadmap.md`) into an actionable direction; the roadmap's
"Wanted List Update Rules To Preserve" are normative inputs, restated in §4. Open decision
points are marked **OPEN**.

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

| # | Question | State |
|---|---|---|
| OPEN-1 | PaB price source for arbitrary wanted-list elements: extend the existing PaB fetch to a generic watched-element report (shared with the enrichment interface — recommended) vs. a bespoke fetch stage | Architect ruling at implementation |
| OPEN-2 | Mapping confidence model: v1 proposal is a coarse enum (`exact` / `assumed` / `ambiguous` / `unmapped`) with the rule that only `exact` rows get auto-suggested prices | Default coarse enum |
| OPEN-3 | Where the max-price policy lives: config file under `config/` (recommended) vs. CLI flags | Default config file |
| OPEN-4 | Whether suggestion output includes rows whose suggested max ≥ current max (no change needed): include with `no_change` marker (recommended — completeness aids review) vs. omit | Default include |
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
