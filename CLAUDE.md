# CLAUDE.md — lego-apis

This is the LEGO provider/API/data workspace. It is NOT Mosaic Studio; that app lives at
`Projects/active/mosaic-studio/` and has its own context.

Read in order:

1. `AGENTS.md` — working rules and project boundaries.
2. `CODEX-PLAN.md` — phase plan for the current hardening effort.
3. `docs/product/hardening-architecture-review.md` — decision authority for that plan.
4. `CONTEXT.md` — project role and relationships.

Rules that override anything else you infer:

- No live provider calls or credentials in tests or Codex-executed tasks.
- `secrets/`, `data/raw/`, `data/processed/`, `outputs/` are local state — never commit.
- The Mosaic Studio dataset contract is `scripts/export_mosaic_snapshot.py` plus
  `tests/test_export_mosaic_snapshot.py`; changes to either require an approved spec.
- Stage files by explicit path only.
