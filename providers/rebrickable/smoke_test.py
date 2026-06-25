#!/usr/bin/env python3
"""Smoke-test the Rebrickable API key with one known LEGO set."""

from __future__ import annotations

import json
import sys
from urllib.error import HTTPError, URLError

from client import PROJECT_ROOT, RebrickableClient

OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "rebrickable"
SET_NUM = "75192-1"


def main() -> int:
    try:
        client = RebrickableClient.from_env()
    except FileNotFoundError as exc:
        print(exc)
        print("Create it with: cp config/env.example secrets/.env")
        return 1
    except ValueError as exc:
        print(exc)
        return 1

    try:
        payload = client.get_set(SET_NUM)
    except HTTPError as exc:
        print(f"Rebrickable returned HTTP {exc.code}.")
        if exc.code in {401, 403}:
            print("Check that REBRICKABLE_API_KEY in secrets/.env is correct.")
        return 1
    except URLError as exc:
        print(f"Could not reach Rebrickable: {exc.reason}")
        return 1
    except TimeoutError:
        print("Timed out while contacting Rebrickable.")
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"set-{SET_NUM}.json"
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print("Rebrickable key works.")
    print(f"Set: {payload.get('set_num')} - {payload.get('name')}")
    print(f"Year: {payload.get('year')}")
    print(f"Parts: {payload.get('num_parts')}")
    print(f"Saved raw response: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
