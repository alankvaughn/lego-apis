# CLAUDE.md — lego-apis

This is the LEGO provider/API/data workspace. It is NOT Mosaic Studio; that app lives at
`Projects/active/mosaic-studio/` and has its own context.

Read in order:

1. `AGENTS.md` — working rules and project boundaries.
2. `CONTEXT.md` — project role and relationships.
3. `docs/product/roadmap.md` — current product direction.
4. The spec under `docs/product/` for whatever you are working on.

The 2026-07 hardening effort is complete. Its plan (`CODEX-PLAN.md`) and decision
authority (`docs/product/hardening-architecture-review.md`) are historical context;
executed task files live in `docs/archive/codex-tasks/`.

Rules that override anything else you infer:

- No live provider calls or credentials in tests or Codex-executed tasks.
- `secrets/`, `data/raw/`, `data/processed/`, `outputs/` are local state — never commit.
- The Mosaic Studio dataset contract is `scripts/export_mosaic_snapshot.py` plus
  `tests/test_export_mosaic_snapshot.py`; changes to either require an approved spec.
- Stage files by explicit path only.
