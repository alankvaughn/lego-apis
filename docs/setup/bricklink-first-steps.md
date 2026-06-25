# BrickLink First Steps

BrickLink is the next provider to set up after Rebrickable because it is the key marketplace/catalog API and uses the BrickLink part IDs that Rebrickable already includes in `external_ids`.

Official docs:

https://www.bricklink.com/v3/api.page

## 1. Sign in to BrickLink

Open the official API page while signed in:

https://www.bricklink.com/v3/api.page

Use BrickLink's API/consumer-token setup flow to create API credentials.

As of 2026-06-14, the credential setup page may show a "Seller Only Area" message for non-seller accounts. If you see that, skip BrickLink API setup for now. Rebrickable still includes many BrickLink catalog IDs in `external_ids`, so BrickLink can remain useful as a mapping target even before API access is available.

## 2. Add credentials locally

Open:

```bash
secrets/.env
```

Fill in these values:

```bash
BRICKLINK_CONSUMER_KEY=
BRICKLINK_CONSUMER_SECRET=
BRICKLINK_TOKEN_VALUE=
BRICKLINK_TOKEN_SECRET=
```

Do not put real BrickLink credentials in `config/env.example`.

## 3. Run the smoke test

After the four values are filled in, run:

```bash
python3 providers/bricklink/smoke_test.py
```

The default test fetches BrickLink catalog item `PART 30377`, which Rebrickable also references in the Millennium Falcon inventory.

## 4. What success looks like

The script should print:

- The BrickLink item type and item number
- The item name
- The raw response path under `data/raw/bricklink/`

## 5. Where BrickLink files should go

- Provider-specific notes: `providers/bricklink/`
- BrickLink client code: `providers/bricklink/`
- Raw downloaded responses: `data/raw/bricklink/`
- Processed normalized data: `data/processed/bricklink/`
- Cross-provider mappings: `shared/mappings/`
