#!/usr/bin/env python3
"""Fetch Rebrickable colors, then save raw and processed JSON."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError

from client import PROJECT_ROOT, RebrickableClient

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "rebrickable"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "rebrickable"
RAW_PATH = RAW_DIR / "colors.json"
PROCESSED_PATH = PROCESSED_DIR / "colors.json"

COLOR_FIELDS = ("id", "name", "rgb", "is_trans", "external_ids")


def main() -> int:
    try:
        client = RebrickableClient.from_env()
        colors_payload = client.get_colors()
    except FileNotFoundError as exc:
        print(exc)
        print("Create it with: cp config/env.example secrets/.env")
        return 1
    except ValueError as exc:
        print(exc)
        return 1
    except HTTPError as exc:
        print(f"Rebrickable returned HTTP {exc.code}.")
        if exc.code in {401, 403}:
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

    write_json(RAW_PATH, colors_payload)
    processed = project_colors(colors_payload, fetched_at=utc_now())
    write_json(PROCESSED_PATH, processed)

    print(f"Fetched colors: {len(processed['colors'])}")
    print(f"Raw colors: {RAW_PATH}")
    print(f"Processed colors: {PROCESSED_PATH}")
    return 0


def project_colors(colors_payload: dict, fetched_at: str) -> dict:
    return {
        "fetched_at": fetched_at,
        "colors": [
            {field: color.get(field) for field in COLOR_FIELDS}
            for color in colors_payload.get("results", [])
        ],
    }


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
