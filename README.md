# Lego APIs Workspace

This workspace is organized for researching, integrating, and comparing LEGO-related APIs and services across multiple websites.

Canonical workspace path:

`Projects/active/lego-apis/`

This project is the API/data/provider workspace. It was migrated whole from `Documents/Lego APIs` so existing behavior, local data, secrets, and generated outputs would remain intact before deeper refactoring.

## Architectural Intent

Mosaic Studio is now a standalone project at:

`Projects/active/mosaic-studio/`

Shared LEGO color or element data should eventually be exposed through a stable dataset or interface, not by making Mosaic Studio depend directly on generation scripts.

## Structure

- `providers/` - site-specific integrations, notes, clients, scrapers, and API experiments.
- `shared/` - common schemas, models, mappings, and HTTP helpers used across providers.
- `data/` - local raw and processed data exports. Keep large or private files out of Git.
- `docs/` - research notes, API observations, and design decisions.
- `scripts/` - repeatable local commands for fetching, transforming, or validating data.
- `experiments/` - disposable proofs of concept and exploratory code.
- `notebooks/` - analysis notebooks for catalog, inventory, pricing, or matching experiments.
- `tests/` - automated tests once integrations become code.
- `fixtures/` - small, safe sample payloads for tests and documentation.
- `config/` - non-secret configuration templates.
- `secrets/` - local-only credentials and tokens. This directory is ignored by Git.
- `examples/` - runnable examples and usage snippets.

## Governance

- `AGENTS.md` - project-specific working rules for AI/collaborators.
- `CONTEXT.md` - durable project context, migration state, and known follow-ups.
- `DECISIONS.md` - decision log for migration and architectural direction.
- `README.md` - human-facing project overview.

## Provider Starting Points

- `providers/lego-com/` - LEGO.com research and API work, especially Pick a Brick.
- `providers/bricklink/` - BrickLink marketplace, catalog, wanted lists, stores, and inventories.
- `providers/rebrickable/` - Rebrickable parts, sets, MOCs, inventories, and API integration.
- `providers/brickassist/` - BrickAssist experiments and integration notes.
- `providers/brickognize/` - Brickognize image recognition and part identification experiments.
- `providers/brickset/` - Brickset set database and collection API research.
- `providers/brickowl/` - Brick Owl marketplace and catalog API research.
- `providers/brickeconomy/` - BrickEconomy valuation reference notes. No paid API integration planned.
- `providers/ldraw/` - LDraw part geometry and library research.
- `providers/brickarchitect/` - Brick Architect color and reference material notes.
- `providers/new-elementary/` - New Elementary reference pages, PaB element lists, and link-extraction notes.

## Credentials

Credential names are documented in `config/env.example`.

Real secrets should go in `secrets/.env`, which is ignored by Git. See `docs/setup/credentials.md`.

## Shared Concepts To Normalize

- Part IDs and alternate IDs
- Color IDs and color names
- Set numbers and versions
- Element IDs
- Inventory quantities
- Pricing and currency
- Availability by region or store
- Image URLs and attribution
