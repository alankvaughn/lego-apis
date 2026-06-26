# AGENTS.md

This project is the LEGO API, data, and provider workspace.

## Working Rules

- Preserve the workspace as a provider/API/data project.
- Do not move shared LEGO color or element data yet.
- Keep secrets local and out of Git.
- Keep generated data, caches, virtual environments, and outputs distinct from source.
- Prefer small, reversible changes with explicit validation.

## Mosaic Studio Boundary

Mosaic Studio is a standalone project/app:

`Projects/active/mosaic-studio/`

Any shared LEGO color or element data should eventually be exposed through a stable dataset or interface, not by making Mosaic Studio depend directly on generation scripts.
