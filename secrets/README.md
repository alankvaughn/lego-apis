# Secrets

Local-only credentials and API tokens can be placed here if needed.

Files in this directory are ignored by Git except for this README.

Recommended local file:

- `secrets/.env`

Create it from:

```bash
cp config/env.example secrets/.env
```

Then fill in the real keys locally.

Never stage secret files or echo credential values into logs, reports, or generated
artifacts. Environment-variable names may be documented; their values must never be
recorded.
