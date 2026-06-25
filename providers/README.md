# Providers

Each provider folder should contain only provider-specific research, API clients, fixtures, and notes.

Use `shared/` for concepts that apply across sites, such as part/color mappings, schemas, and reusable HTTP behavior.

Provider-backed scripts should follow `docs/decisions/provider-data-reporting-principles.md`:
keep provider identities separate, preserve provenance, cache raw responses where practical,
and emit audit information for queried IDs that return zero rows or cannot be mapped.
