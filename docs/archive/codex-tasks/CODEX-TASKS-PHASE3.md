# CODEX-TASKS-PHASE3 — Runbook, Source Audit, Ownership

Decision authority: `docs/product/hardening-architecture-review.md` (Q27–Q34, Q42).
Operating rules, do-not-stage list, canonical commands, rollback, and RULINGS format:
as `CODEX-TASKS-PHASE1.md`. Phase 1 Q1/Q4 and Phase 2 Q1 standing principles apply.

> **Pre-execution amendments (architect, 2026-07-04):** (a) `error` audit-state
> semantics ruled — fail-fast retained, `error` = malformed payload detected at
> normalization only (see Task 1); (b) forbidden-path gate now excludes Task 4's
> authorized READMEs; (c) personal-path gate excludes bytecode; (d) the
> `requests|httpx` gate gains `-E` (its BRE alternation never matched — it was passing
> vacuously). Task 0 commits this amended spec.

## Task 0 — Commit this amended spec

Allowlist: `CODEX-TASKS-PHASE3.md`

Commit the pre-amended file exactly as found in the working tree.

Commit: `docs: amend phase 3 spec (error-state ruling, gate corrections)`

## Purpose

Make refresh→promote an owned, documented workflow: a runbook (live path marked
UNVERIFIED until owner smoke test), a canonical source-audit artifact, removal of
personal machine paths, and data-ownership rules.

## Non-goals

Running any live provider call (never — runbook only documents it); schema v2; changing
the main report schema (audit is a companion file, review Q31); timestamped output
filenames (overwrite semantics accepted, review Q33).

## Preconditions

Phase 2 merged; tag `pre-phase-3`; environment acceptance; all gates green.

Branch: `git switch -c phase-3-runbook-audit pre-phase-3`

---

## Task 1 — `build_audit()` + audit artifact emission + tests

Allowlist: `providers/lego-com/pick-a-brick/report_unit_color_availability.py`,
`tests/test_unit_color_availability_audit.py` (new)

1. Add a pure function `build_audit(...)` beside the existing builders. It consumes the
   same in-memory query/result structures the report flow already has and returns:

```json
{
  "document_type": "unit_color_availability_audit",
  "schema_version": 1,
  "fetched_at": "<same value as the main report>",
  "locale": "<locale>",
  "source_report": {"path": "<relative path>", "sha256": "<digest>"},
  "queries": [
    {"provider": "rebrickable|lego-com", "query_kind": "part_colors|search_elements",
     "queried_id": "<id>", "result": "rows|zero_rows|no_exact_match|not_available|error",
     "row_count": 0, "error": null}
  ],
  "summary": {"total": 0, "rows": 0, "zero_rows": 0, "no_exact_match": 0,
              "not_available": 0, "error": 0}
}
```

   Result taxonomy (review Q30, amended by the 2026-07-04 pre-execution ruling):
   `rows` = usable results; `zero_rows` = provider returned empty; `no_exact_match` =
   results but no exact element match; `not_available` = exact match, availability ≠
   AVAILABLE; `error` = **malformed payload detected at the normalization boundary**
   (detail string in `error`). Request/network exceptions keep today's fail-fast
   behavior: the run aborts and NO artifacts are emitted — such errors are therefore
   never represented in an audit file, by design. To distinguish malformed from
   `zero_rows`, `normalize_option` may gain a narrow shape check (non-dict payload,
   missing result structure) that tags the query record `error` while still returning
   the same empty option — main-report output must be byte-unchanged for well-formed
   inputs. All five states are exercised in tests by driving `build_audit` (and the
   normalization boundary) with synthetic records. Queries sorted by
   (provider, query_kind, queried_id). Summary counts must equal the query list.
2. Wire emission into the CLI flow: after writing the main JSON report, write
   `unit-color-availability-audit.json` next to it (same directory, overwrite
   semantics). The pure builders must remain importable and network-free.
3. Tests: drive `build_audit` directly with synthetic payload structures covering every
   taxonomy value, assert ordering, summary arithmetic, and schema fields. No CLI/network
   testing (review Q32).

Commit: `feat: emit canonical source-audit artifact for unit color availability`

## Task 2 — Remove personal paths from `consolidate_pab_parts.py`

Allowlist: `scripts/consolidate_pab_parts.py`,
`fixtures/consolidate-pab-parts/inputs-manifest.example.json` (new)

1. Replace `NAIVE_DOWNLOAD_PATH` and `INPUT_PATHS` constants with a required CLI
   argument `--inputs-manifest <path>` (argparse). The manifest is JSON:
   `{"naive_download": "<path>", "inputs": ["<path>", ...]}`. Missing file or malformed
   manifest → `parser.error` with a message naming the expected shape.
2. Commit the example manifest with OBVIOUSLY fake placeholder paths
   (`/path/to/piecesExport-....csv`). The owner's real manifest lives outside git or in
   gitignored space; add a one-line usage note in the script docstring.
3. Output path constants under `outputs/` are unchanged.

Commit: `refactor: parameterize consolidate_pab_parts inputs via manifest file`

Acceptance: `grep -n "alanvaughn" scripts/consolidate_pab_parts.py` → empty. Script
invoked without the flag exits with a usage error, not a traceback.

## Task 3 — Snapshot refresh/promote runbook

Allowlist: `docs/product/mosaic-snapshot-runbook.md` (new)

Write the runbook with exactly these sections (content per review Q27–Q28, Q42):

1. **Audience & scope** — owner with credentials; live steps marked **UNVERIFIED**
   until first owner smoke test (checklist line to flip the label with date+evidence).
2. **Prerequisites** — `secrets/.env` keys required by the Rebrickable and PaB clients
   (name the env vars by reading the client code; do not print values), locale fixed
   `en-us`.
3. **Refresh (live, UNVERIFIED)** — the `report_unit_color_availability.py` invocation;
   note the unofficial-endpoint risk; audit artifact now emitted alongside.
4. **Export** — `export_mosaic_snapshot.py` with `--exported-at` pinned; deterministic
   expectations.
5. **Review checkpoints** — row-count delta vs prior manifest; any finish
   reclassification; unknown-finish failure triage (fail-closed policy: owner adds the
   new Rebrickable name to the versioned classification, bumping
   `finish_policy_version` — never a silent default); audit summary review (zero-row and
   error counts).
6. **Verify & promote** — `--verify` must pass; copy `unit_palettes.csv` + `manifest.json`
   to `mosaic-studio/data/`; run mosaic-studio's pytest; commit both repos referencing
   the manifest `source_commit`.
7. **Rollback** — revert the mosaic-studio commit; prior bundle remains in git history.
8. **Known risks** — overwrite semantics of processed artifacts; partial writes on
   crash (accepted, review Q33); pip-audit/network note (review Q14); fail-fast on
   request errors: an aborted refresh emits NO report or audit artifacts — absence of
   an audit file means the run failed, not that nothing was queried (2026-07-04 ruling).

Commit: `docs: add mosaic snapshot refresh and promotion runbook`

## Task 4 — Data ownership rules

Allowlist: `data/README.md`, `fixtures/README.md`, `secrets/README.md`, `CONTEXT.md`

1. `data/README.md`: add ownership section — `raw/` owned by refresh scripts (append/
   overwrite, never edited by hand, never committed); `processed/` owned by report
   scripts (regenerable, never hand-edited, never committed); retention = keep until a
   newer verified run supersedes.
2. `fixtures/README.md`: add the rule — fixtures are synthetic-only; copying rows from
   `data/` is forbidden; each fixture directory carries a provenance README.
3. `secrets/README.md`: add — never staged, never echoed into logs or reports; env var
   names may be documented, values never.
4. `CONTEXT.md`: replace the remaining follow-up bullets ("Add or update ownership
   rules…" and "Decide how shared color and element data should be exposed…") with a
   short **Data ownership** section pointing at the three READMEs and noting the
   dataset interface (`export_mosaic_snapshot.py` + runbook) as the settled exposure
   mechanism, v2 design tracked in `docs/product/hardening-architecture-review.md` §E.

Commit: `docs: record data ownership rules and close context follow-ups`

## Task 5 — Final gate sweep

As Phase 1 Task 6 (offline gate + evidence in session summary).

## Grep gates (empty at phase end)

```
git diff pre-phase-3 --name-only | grep -E "^(data|outputs|secrets|docs/research)/" | grep -vE "^(data|secrets)/README\.md$"
grep -rn --exclude-dir=__pycache__ --exclude='*.pyc' "alanvaughn" scripts/ providers/ tests/ fixtures/ docs/product/mosaic-snapshot-runbook.md
git diff --unified=0 pre-phase-3 -- '*.py' '*.json' '*.csv' | grep '^+' | grep -iE "api[_-]?key=|token=|secret="   # added-source form per PHASE2 RULINGS Q1 standing rule
grep -rnE "requests\.|httpx\." tests/
```

## Stop-and-ask conditions

Phase 1 set, plus: the report script's in-memory structures don't carry enough
information to distinguish the five audit result states (do not approximate — report
which state is indistinguishable and why); env var names not discoverable from client
code; any temptation to test the live CLI path.
