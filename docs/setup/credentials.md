# Credentials Setup

Credentials should live in `secrets/.env`, not in provider folders and not in Git.

## Steps

1. Copy the tracked template:

   ```bash
   cp config/env.example secrets/.env
   ```

2. Add real values to `secrets/.env`.
3. Leave unused services blank or commented out.
4. Keep provider-specific setup notes in each provider folder.

## Naming Convention

Use uppercase provider prefixes:

- `REBRICKABLE_*`
- `BRICKLINK_*`
- `BRICKSET_*`
- `BRICKOWL_*`
- `BRICKOGNIZE_*`
- `LEGO_COM_*`

For services with multiple credential pieces, keep the names explicit even if they feel long. Future-you will thank present-you.

## What Goes Where

| Location | Commit? | Purpose |
| --- | --- | --- |
| `config/env.example` | Yes | Variable names and safe placeholder values |
| `secrets/.env` | No | Real API keys, tokens, usernames, local auth config |
| `providers/*/README.md` | Yes | How to obtain credentials and what each service is used for |
| `data/raw/` | No by default | Downloaded API payloads or exports |
