#!/usr/bin/env python3
"""Fetch a Rebrickable set and inventory, then save raw and normalized JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError

from client import PROJECT_ROOT, RebrickableClient

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "rebrickable"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "rebrickable"


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch one Rebrickable set inventory.")
    parser.add_argument(
        "set_num",
        nargs="?",
        default="75192-1",
        help="LEGO set number, e.g. 75192-1",
    )
    args = parser.parse_args()

    try:
        client = RebrickableClient.from_env()
        set_payload = client.get_set(args.set_num)
        parts_payload = client.get_set_parts(args.set_num)
    except FileNotFoundError as exc:
        print(exc)
        print("Create it with: cp config/env.example secrets/.env")
        return 1
    except ValueError as exc:
        print(exc)
        return 1
    except HTTPError as exc:
        print(f"Rebrickable returned HTTP {exc.code}.")
        if exc.code == 404:
            print(f"Set not found: {args.set_num}")
        elif exc.code in {401, 403}:
            print("Check REBRICKABLE_API_KEY in secrets/.env.")
        return 1
    except URLError as exc:
        print(f"Could not reach Rebrickable: {exc.reason}")
        return 1
    except TimeoutError:
        print("Timed out while contacting Rebrickable.")
        return 1

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    raw_set_path = RAW_DIR / f"set-{args.set_num}.json"
    raw_parts_path = RAW_DIR / f"set-{args.set_num}-parts.json"
    normalized_path = PROCESSED_DIR / f"set-{args.set_num}-inventory.normalized.json"

    write_json(raw_set_path, set_payload)
    write_json(raw_parts_path, parts_payload)
    normalized = normalize_inventory(set_payload, parts_payload)
    write_json(normalized_path, normalized)

    print(f"Fetched {set_payload.get('set_num')} - {set_payload.get('name')}")
    print(f"Inventory items: {len(normalized['inventory_items'])}")
    print(f"Raw set: {raw_set_path}")
    print(f"Raw inventory: {raw_parts_path}")
    print(f"Normalized inventory: {normalized_path}")
    return 0


def normalize_inventory(set_payload: dict, parts_payload: dict) -> dict:
    return {
        "source": "rebrickable",
        "set": {
            "set_num": set_payload.get("set_num"),
            "name": set_payload.get("name"),
            "year": set_payload.get("year"),
            "theme_id": set_payload.get("theme_id"),
            "num_parts": set_payload.get("num_parts"),
            "set_img_url": set_payload.get("set_img_url"),
            "set_url": set_payload.get("set_url"),
        },
        "inventory_items": [
            normalize_inventory_item(item) for item in parts_payload.get("results", [])
        ],
    }


def normalize_inventory_item(item: dict) -> dict:
    part = item.get("part") or {}
    color = item.get("color") or {}

    return {
        "source": "rebrickable",
        "quantity": item.get("quantity"),
        "is_spare": item.get("is_spare"),
        "element_id": item.get("element_id"),
        "part": {
            "part_num": part.get("part_num"),
            "name": part.get("name"),
            "category_id": part.get("part_cat_id"),
            "image_url": part.get("part_img_url"),
            "url": part.get("part_url"),
            "external_ids": part.get("external_ids"),
        },
        "color": {
            "id": color.get("id"),
            "name": color.get("name"),
            "rgb": color.get("rgb"),
            "is_transparent": color.get("is_trans"),
        },
    }


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
