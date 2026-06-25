# LEGO API and Data Source Landscape

Last reviewed: 2026-06-14

This project should treat LEGO ecosystem services in three buckets:

1. Official or documented APIs with credentials
2. Public downloads/reference datasets with no account secret
3. Unofficial or browser-discovered endpoints that can change without notice

## Recommended First Wave

| Service | Best for | Credential style | Local folder | Notes |
| --- | --- | --- | --- | --- |
| Rebrickable | Sets, parts, colors, inventories, MOCs, user collection features | API key | `providers/rebrickable/` | Strong general catalog backbone. Rebrickable recommends downloads for full/high-volume catalog use. |
| BrickLink | Marketplace catalog, wanted lists, store inventory, orders, pricing | OAuth-style consumer/token credentials; credential setup may require seller account | `providers/bricklink/` | Best marketplace source, but direct API setup may be blocked for non-seller accounts. |
| LEGO.com Pick a Brick | Current LEGO element availability and retail pricing | Usually no formal public API key; likely browser/session driven | `providers/lego-com/pick-a-brick/` | Keep isolated because endpoints and payloads may change. |
| Brickognize | Image recognition for parts, sets, minifigs, stickers | Public API observed; no key in OpenAPI spec | `providers/brickognize/` | Useful for photo-to-part workflows. Current OpenAPI marks legacy prediction endpoints as deprecated. |
| Brickset | Set database, collections, reviews, metadata | API key and user auth/session depending on endpoint | `providers/brickset/` | Good set-focused source and useful complement to Rebrickable. |

## Useful Second Wave

| Service | Best for | Credential style | Local folder | Notes |
| --- | --- | --- | --- | --- |
| Brick Owl | Marketplace catalog, store inventory, order/inventory tooling | API key | `providers/brickowl/` | Useful marketplace alternative to BrickLink. Docs list rate limits and many catalog/order endpoints. |
| BrickEconomy | Set/minifig valuation reference | Paid/API key access not planned | `providers/brickeconomy/` | Keep as optional manual reference only. Do not build an API dependency unless the paid API becomes intentionally enabled. |
| LDraw | CAD part geometry and part library metadata | No API key | `providers/ldraw/` | Treat as a file/library source rather than a typical web API. |
| Brick Architect | Color references, labels, part guide context | Usually no API key | `providers/brickarchitect/` | Helpful human/reference source, especially for color naming and cross-site color confusion. |
| New Elementary | Curated new-part notes, Pick a Brick additions/removals, direct PaB links | No formal API found; Blogger Atom feed and HTML pages | `providers/new-elementary/` | Useful as a reference/link-extraction source, especially for PaB element IDs. |
| BrickAssist | Assistant/tooling experiments | TBD | `providers/brickassist/` | Keep notes here until its access model is clearer. |

## Credential Placement

Never commit real credentials.

Use this convention:

- `config/env.example` - tracked template with variable names only.
- `secrets/.env` - local real credentials; ignored by Git.
- `secrets/README.md` - tracked explanation of how secrets are organized.

Suggested local file:

```bash
cp config/env.example secrets/.env
```

Then fill in only the services you actually enable.

## Source Notes

- Rebrickable documents an API key generated from the user profile settings page and recommends catalog downloads for full/high-volume data.
- BrickLink publishes API documentation at `https://www.bricklink.com/v3/api.page`. The API uses OAuth-style consumer and token credentials for signed requests.
- Brickognize publishes an OpenAPI document at `https://api.brickognize.com/openapi.json`.
- Brick Owl documents account-generated API keys, GET/POST placement, and rate limits.
- Brickset publishes web service tooling under `https://brickset.com/tools/webservices/v3`.
- BrickEconomy documents a REST/JSON API at `https://www.brickeconomy.com/api-reference`, but this project is not planning to pay for or depend on that API.
