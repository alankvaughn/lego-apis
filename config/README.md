# Config

Non-secret configuration templates belong here.

Credentials, tokens, and API keys belong in `secrets/` or local environment variables.

## Wanted-List Max-Price Policy

`wanted-list-policy.json` is the committed, non-secret max-price policy consumed by
`scripts/wanted_list_guardrails.py` (spec §5 OPEN-3 ruling). Fields:

- `policy_version` — integer; recorded in every run summary.
- `mode` — `minus_cents` (implemented): suggested max = LEGO direct price minus `value`
  cents. `minus_percent` is a recognized-but-unimplemented mode name reserved for the
  roadmap's percentage-based alternate; selecting it fails closed.
- `value` — non-negative integer, in cents for `minus_cents`.
- `currency` — ISO-4217 code; must match the watched-element report's priced records.

The CLI may point at an alternate policy file with `--policy`, but carries no policy
values itself. Unknown modes and malformed files fail closed.

