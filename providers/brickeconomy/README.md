# BrickEconomy

BrickEconomy may be useful as a manual valuation reference for sets and minifigures, but this project is not planning to pay for or depend on the BrickEconomy API.

API reference:

- https://www.brickeconomy.com/api-reference

No credential placeholders are maintained in `config/env.example`.

Do not add BrickEconomy API credentials unless the project explicitly decides to enable the paid API.

Observed API shape, for context only:

- Base URL: `https://www.brickeconomy.com/api/v1/`
- Authentication header: `x-apikey`
- Required headers: `Accept`, `User-Agent`, and `x-apikey`
- Standard quota: 100 requests per day, resetting at 00:00 UTC
- Common response shape: `{ "data": ... }`
- Error response shape: `{ "error": "ErrorCode" }`

Candidate endpoints, if the paid API is ever intentionally enabled:

- `GET /set/<set number>`
- `GET /minifig/<minifig number>`
- `GET /collection`
- `GET /salesledger`

For the current toolbox, treat BrickEconomy as optional human-readable valuation context, not as an image recognizer, primary part identifier, or automated enrichment dependency.
