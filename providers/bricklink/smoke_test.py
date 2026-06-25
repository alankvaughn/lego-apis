#!/usr/bin/env python3
"""Smoke-test BrickLink OAuth credentials with one catalog item."""

from __future__ import annotations

import json
import sys
from urllib.error import HTTPError, URLError

from client import PROJECT_ROOT, BrickLinkClient

OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "bricklink"
ITEM_TYPE = "PART"
ITEM_NO = "30377"


def main() -> int:
    try:
        client = BrickLinkClient.from_env()
        payload = client.get_catalog_item(ITEM_TYPE, ITEM_NO)
    except FileNotFoundError as exc:
        print(exc)
        print("Create it with: cp config/env.example secrets/.env")
        return 1
    except ValueError as exc:
        print(exc)
        return 1
    except HTTPError as exc:
        print(f"BrickLink returned HTTP {exc.code}.")
        if exc.code in {401, 403}:
            print("Check the four BRICKLINK_* values in secrets/.env.")
        return 1
    except URLError as exc:
        print(f"Could not reach BrickLink: {exc.reason}")
        return 1
    except TimeoutError:
        print("Timed out while contacting BrickLink.")
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"catalog-{ITEM_TYPE}-{ITEM_NO}.json"
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    data = payload.get("data") or {}
    print("BrickLink credentials work.")
    print(f"Item: {data.get('type', ITEM_TYPE)} {data.get('no', ITEM_NO)}")
    print(f"Name: {data.get('name')}")
    print(f"Saved raw response: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
