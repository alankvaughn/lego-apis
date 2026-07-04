# CONTEXT.md

This project is the LEGO API, data, provider, and normalization workspace.

## Canonical Location

`Projects/active/lego-apis/`

## Project Role

`lego-apis` owns provider research, API clients, scripts, normalized schemas, local raw/processed data, and integration helpers for LEGO-related services.

This workspace is referenced by `lego-moc-backlog` through:

`Projects/active/lego-moc-backlog/Shared Assets/Dashboard Data/integrations.json`

That relationship is currently a readiness/status integration. Live API calls and local script bridge execution are disabled there.

## Mosaic Studio Boundary

`Projects/active/mosaic-studio/`

Mosaic Studio is now a standalone app in a separate project. Shared LEGO color and element data should eventually be exposed through a stable dataset or interface rather than by making Mosaic Studio depend on generation scripts.

## Known Follow-ups

- `.venv` verified healthy 2026-07-03 (Python 3.14.6); acceptance contract in
  `docs/product/hardening-architecture-review.md` Q7.
- Lint/type/security gates being cleared in hardening Phase 1 (see `CODEX-PLAN.md`).
- Add or update ownership rules for raw data, processed data, generated outputs, and secrets.
- Decide how shared color and element data should be exposed to Mosaic Studio and other consumers.
