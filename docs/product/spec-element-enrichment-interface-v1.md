# Element Enrichment Interface — v1 Direction Sketch

Status: **DRAFT — direction sketch, not implementation-ready.** Authored 2026-07-07 as part
of the cross-project vision handoff (`lego-moc-backlog/VISION.md`). Open decision points are
marked **OPEN** and must be resolved with the owner, in this file, before implementation.
Companion consumer spec: `lego-moc-backlog/specs/spec-part-enrichment-consumer.md`.

## 1. Problem

`lego-moc-backlog` tracks Parts with an `element_id` field that nothing consumes
(RFC-0002: "the hook"). The owner cannot see, from the phone, whether a tracked part is
currently buyable from LEGO Pick a Brick or what it costs — exactly the question this
workspace exists to answer. The loop between intent (a Part record with a why) and reality
(availability, price) is open.

## 2. Why a snapshot bundle, not a service

lego-apis has no hosted runtime; its provider endpoints (PaB GraphQL) are unofficial and
credentialed access stays local; the standing rule is no live provider calls outside the
owner-operated runbook path. Meanwhile the repo already has a proven contract mechanism —
the mosaic dataset bundle: deterministic export, manifest with checksums, `--verify`,
fixture-backed tests, runbook-gated promotion into the consumer repo.

Direction: **reuse that mechanism wholesale.** The enrichment interface is a second dataset
produced by this repo, promoted by hand into `lego-moc-backlog`, and served to the phone by
the moc-backlog API that already runs on Fly.io. No new infrastructure, hosting, or
credential surface anywhere.

This also makes moc-backlog the **second verified consumer** named by hardening review
Q44/Q45, unblocking Phase 5 (shared-asset promotion) when completed.

## 3. Data flow

```
moc-backlog DB ──(owner exports watched element_ids)──▶ watch list (JSON, local input)
                                                            │
             owner runs refresh (credentials, live PaB/Rebrickable — runbook path)
                                                            │
                              data/processed/... enrichment report + audit artifact
                                                            │
             export script → outputs/element-enrichment-v1/ bundle (CSV + manifest)
                                                            │
             --verify, --diff-against consumer copy, review, then manual promotion
                                                            │
lego-moc-backlog repo (committed bundle) ──(fly deploy)──▶ served by moc-backlog API
```

The watch list is the set of `element_id`s present in moc-backlog Parts (plus any manually
added). Keeping the fetch scoped to watched elements keeps refreshes small, respectful to
the unofficial endpoint, and personally relevant.

## 4. Bundle shape (direction)

A directory of fixed-name canonical files (extra siblings permitted and ignored — same
rule as review Q24):

**`element_enrichment.csv`** — key `element_id`. Columns (direction, not final):

| Column | Notes |
|---|---|
| `element_id` | the watched ID, as queried |
| `design_id` | from catalog mapping; blank when unknown |
| `part_name` | catalog name; blank when unknown |
| `color_name` | LEGO color name; blank when unknown |
| `rebrickable_color_id` | blank when unknown |
| `pab_available` | `true`/`false` — the v1 buyable predicate (`exact_match && availability=="AVAILABLE"`) |
| `price_cents` | integer minor units; blank when not buyable (typed-money rule from dataset v2, Q38) |
| `currency` | ISO-4217; blank when not buyable |

**`manifest.json`** — same serialization discipline as the mosaic bundles (`indent=2,
sort_keys=True`, trailing newline): `schema_version: 1`, `dataset:
"element-enrichment"`, `exported_at` (with `--exported-at` pin), bundle-level
`provider_fetched_at`, `provider_locale`, `source_repository`, `source_commit`,
`source_document`, `source_sha256`, row counts, and a `files` record with sha256 + rows.

**Inclusion rule — differs from the mosaic v2 dataset, deliberately.** The mosaic dataset
is buyable-only because its consumer plans palettes from what's obtainable. Here the
consumer's question is about parts it *already tracks*: "not currently buyable" is an
answer, not noise. Direction: **every watched element gets a row**, with `pab_available`
false and blank price when not buyable. Elements that error or return nothing still get a
row (blank catalog fields) and appear in the audit artifact with the standard result
taxonomy (`rows` / `zero_rows` / `no_exact_match` / `not_available` / `error` — review Q30).

**OPEN-1 — inclusion rule confirmation.** The above inverts the owner's 2026-07-04
buyable-only ruling for the mosaic dataset. The rationale (tracked parts vs. palette
planning) is believed sound but the owner has not ruled on it for *this* dataset. Confirm
before implementation.

## 5. Producer mechanics (direction)

- A new provider report script beside `report_unit_color_availability.py`, reusing its
  proven decomposition: pure builders separated from fetching, audit artifact emitted,
  fixture-testable with zero network (socket-guard already enforces this repo-wide).
- Input: a watch-list JSON (`element_ids` + optional labels), path passed by flag; real
  watch lists live under gitignored local state, an example is committed — the
  `--inputs-manifest` pattern from `consolidate_pab_parts.py`.
- Catalog fields via Rebrickable (element → part/color mapping), availability + price via
  PaB `searchElements` — the same two-source split the unit-color report uses.
- Export: **OPEN-2 — extend `export_mosaic_snapshot.py` with a `--dataset` dimension, or a
  sibling `export_element_enrichment.py`?** Lean: sibling script sharing extracted common
  bundle helpers (manifest build, verify core, serialization discipline). Touching
  `export_mosaic_snapshot.py` triggers the approved-spec requirement for the Mosaic
  contract; a sibling avoids entangling the two contracts. But shared helpers should be
  factored, not copy-pasted.
- `--verify` and `--diff-against` (added/removed/availability-changed/price-changed keyed
  by `element_id`) follow the v2 patterns.
- Runbook: a new section or sibling doc following `mosaic-snapshot-runbook.md` — refresh,
  export, verify, diff review, copy into `lego-moc-backlog/<bundle path>`, consumer test
  run, dual-repo commit, rollback via consumer git revert. Live path labeled UNVERIFIED
  until the owner's first credentialed smoke test, same as the mosaic runbook.

## 6. Decision points

| # | Question | State |
|---|---|---|
| OPEN-1 | Inclusion rule: all watched elements with availability flag (proposed) vs. buyable-only | Owner ruling needed |
| OPEN-2 | Sibling export script + shared helpers (proposed) vs. extending the mosaic exporter | Owner/architect ruling needed |
| OPEN-3 | Watch-list origin: manual JSON export from moc-backlog (proposed for v1) vs. a moc-backlog API endpoint that emits the watch list. Manual is enough at 4-MOC scale; an endpoint is a cheap consumer-side addition later | Default manual; revisit at consumer spec |
| OPEN-4 | Refresh cadence: on-demand only (proposed — owner runs it before build/purchase sessions) vs. scheduled. Staleness is displayed by the consumer either way | Default on-demand |
| RESOLVED | Transport: snapshot bundle, no live coupling | By this spec + VISION.md |
| RESOLVED | Money: `price_cents` + ISO-4217 `currency`, provenance bundle-level | Inherited from dataset v2 rulings Q38/Q39 |

## 7. Non-goals

- Live API between the projects, in either direction.
- Marketplace (BrickLink et al.) pricing in v1 — PaB direct only. The wanted-list
  guardrails MVP is where multi-source price comparison lives.
- Full catalog coverage — watched elements only.
- Automated purchasing, cart building, or write-back of any kind.
- Any change to the Mosaic Studio dataset contract.

## 8. Acceptance signals

- Bundle exports deterministically from a fixture watch list + fixture provider payloads;
  double export byte-identical under pinned `--exported-at`.
- `--verify` catches the standard tamper/mismatch cases (checksum, row counts, missing
  files, malformed manifest, unsupported schema_version).
- Audit artifact accounts for every watched ID, including misses.
- Zero credentials, zero network in the entire test path.
- A committed bundle in lego-moc-backlog passes verification in *that* repo's test suite —
  the Phase 5 second-consumer evidence (review Q44).
