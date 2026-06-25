# Rebrickable First Steps

Rebrickable is the easiest provider to set up first because it uses a single API key and has broad catalog coverage for sets, parts, colors, and inventories.

## 1. Create or sign in to Rebrickable

Go to:

https://rebrickable.com/

Create an account or sign in.

## 2. Find your API key

In Rebrickable, open your account/profile settings and look for the API key section.

The key should be treated like a password.

## 3. Create your local secrets file

From the project root:

```bash
cp config/env.example secrets/.env
```

Then open `secrets/.env` and set:

```bash
REBRICKABLE_API_KEY=your_real_key_here
```

Do not put the real key in `config/env.example`.

## 4. Try a simple request

Once a client script exists, the first useful smoke tests are:

- Fetch a known set, such as `75192-1`
- Fetch a known part
- Fetch Rebrickable colors
- Fetch a set inventory

Good initial endpoint categories:

- `/api/v3/lego/sets/`
- `/api/v3/lego/parts/`
- `/api/v3/lego/colors/`
- `/api/v3/lego/sets/{set_num}/parts/`

## 5. Where Rebrickable files should go

- Provider-specific notes: `providers/rebrickable/`
- Rebrickable client code: `providers/rebrickable/`
- Shared part/color/set models: `shared/models/`
- Shared schemas: `shared/schemas/`
- Raw downloaded responses: `data/raw/rebrickable/`
- Processed normalized data: `data/processed/rebrickable/`
- Small safe examples for tests: `fixtures/rebrickable/`

## 6. Suggested first script

The smoke test is:

```bash
python3 providers/rebrickable/smoke_test.py
```

It:

1. Loads `REBRICKABLE_API_KEY` from `secrets/.env`
2. Calls the Rebrickable sets endpoint for one known set
3. Prints the set name, year, theme, and part count
4. Saves the raw JSON response to `data/raw/rebrickable/`

The default test set is `75192-1`.

## 7. Fetch and normalize a set inventory

After the smoke test works, fetch the full inventory for a set:

```bash
python3 providers/rebrickable/fetch_set_inventory.py 75192-1
```

This saves:

- Raw set data to `data/raw/rebrickable/`
- Raw set inventory data to `data/raw/rebrickable/`
- Normalized inventory data to `data/processed/rebrickable/`

The normalized file is the one to use later when comparing Rebrickable against BrickLink, LEGO Pick a Brick, or other providers.
