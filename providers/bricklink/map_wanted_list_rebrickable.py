#!/usr/bin/env python3
"""Map BrickLink wanted-list parts to Rebrickable colors and LEGO element IDs."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rebrickable"))
from client import RebrickableClient  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WANTED_LIST = (
    PROJECT_ROOT / "data" / "processed" / "bricklink" / ("default-wanted-list.normalized.json")
)
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "rebrickable" / "wanted-list-mapping"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "bricklink"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Map BrickLink wanted-list part/color rows to LEGO element IDs."
    )
    parser.add_argument(
        "wanted_list",
        nargs="?",
        type=Path,
        default=DEFAULT_WANTED_LIST,
        help=f"Normalized wanted-list JSON. Default: {DEFAULT_WANTED_LIST}",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROCESSED_DIR / "default-wanted-list.rebrickable-mapping.json",
        help="Output mapping report JSON path.",
    )
    args = parser.parse_args()

    try:
        wanted_list = json.loads(args.wanted_list.read_text(encoding="utf-8"))
        client = RebrickableClient.from_env()
        report = map_wanted_list(wanted_list, client)
    except FileNotFoundError as exc:
        print(exc)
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

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = report["summary"]
    print(f"Mapped wanted list: {args.wanted_list}")
    print(f"Parts considered: {summary['part_items']}")
    print(f"Mapped rows: {summary['mapped_rows']}")
    print(f"Unique LEGO element IDs: {summary['unique_element_ids']}")
    print(f"Unmapped rows: {summary['unmapped_rows']}")
    print(f"Skipped rows: {summary['skipped_rows']}")
    print(f"Output: {args.output}")
    return 0


def map_wanted_list(wanted_list: dict, client: RebrickableClient) -> dict:
    fetched_at = datetime.now(UTC).isoformat()
    colors_payload = fetch_colors(client)
    write_raw("colors.json", colors_payload)
    bl_color_map = build_bricklink_color_map(colors_payload["results"])

    part_color_payloads = {}
    rows = []
    for item in wanted_list.get("items", []):
        if item.get("item_type") != "P":
            rows.append(skipped_row(item, "non_part_item"))
            continue

        part_id = item.get("item_id")
        if part_id not in part_color_payloads:
            part_color_payloads[part_id] = fetch_part_colors(client, part_id)
            write_raw(f"part-{safe_filename(part_id)}-colors.json", part_color_payloads[part_id])

        rows.append(map_item(item, part_color_payloads[part_id], bl_color_map))

    return {
        "source": "bricklink",
        "document_type": "wanted_list_rebrickable_mapping",
        "fetched_at": fetched_at,
        "wanted_list_summary": wanted_list.get("summary"),
        "summary": summarize_rows(rows),
        "rows": rows,
    }


def fetch_colors(client: RebrickableClient) -> dict:
    first_page = client.get("colors/", {"page_size": 1000})
    results = list(first_page.get("results", []))
    next_url = first_page.get("next")
    page = 2
    while next_url:
        payload = client.get("colors/", {"page": page, "page_size": 1000})
        results.extend(payload.get("results", []))
        next_url = payload.get("next")
        page += 1
    merged = dict(first_page)
    merged["next"] = None
    merged["previous"] = None
    merged["results"] = results
    return merged


def fetch_part_colors(client: RebrickableClient, part_id: str) -> dict:
    return client.get(f"parts/{part_id}/colors/", {"page_size": 1000})


def build_bricklink_color_map(colors: list[dict]) -> dict[int, dict]:
    mapping = {}
    for color in colors:
        bricklink = (color.get("external_ids") or {}).get("BrickLink") or {}
        for ext_id in bricklink.get("ext_ids") or []:
            if ext_id is not None:
                mapping[int(ext_id)] = color
    return mapping


def map_item(item: dict, part_colors_payload: dict, bl_color_map: dict[int, dict]) -> dict:
    base = {
        "source": "bricklink",
        "item_id": item.get("item_id"),
        "item_type": item.get("item_type"),
        "bricklink_color_id": item.get("color_id"),
        "max_price": item.get("max_price"),
        "min_quantity": item.get("min_quantity"),
        "condition": item.get("condition"),
        "condition_name": item.get("condition_name"),
    }

    color_id = item.get("color_id")
    if color_id is None:
        candidates = [
            normalize_candidate(candidate)
            for candidate in part_colors_payload.get("results", [])
            if candidate.get("elements")
        ]
        return {
            **base,
            "status": "needs_color",
            "reason": "wanted item has no BrickLink color",
            "candidate_count": len(candidates),
            "candidates": candidates,
            "element_ids": sorted(
                {element for row in candidates for element in row["element_ids"]}
            ),
        }

    rebrickable_color = bl_color_map.get(int(color_id))
    if rebrickable_color is None:
        return {
            **base,
            "status": "unmapped",
            "reason": "BrickLink color ID not found in Rebrickable color mappings",
            "element_ids": [],
        }

    rebrickable_color_id = rebrickable_color["id"]
    matching_colors = [
        candidate
        for candidate in part_colors_payload.get("results", [])
        if candidate.get("color_id") == rebrickable_color_id
    ]
    if not matching_colors:
        return {
            **base,
            "status": "unmapped",
            "reason": "part exists in Rebrickable, but not in the wanted BrickLink color",
            "rebrickable_color": normalize_color(rebrickable_color),
            "available_rebrickable_colors": [
                normalize_candidate(candidate)
                for candidate in part_colors_payload.get("results", [])
            ],
            "element_ids": [],
        }

    candidate = normalize_candidate(matching_colors[0])
    status = "mapped" if candidate["element_ids"] else "unmapped"
    reason = None if status == "mapped" else "Rebrickable part/color has no LEGO element IDs"
    return {
        **base,
        "status": status,
        "reason": reason,
        "rebrickable_color": normalize_color(rebrickable_color),
        "matched_rebrickable_part_color": candidate,
        "element_ids": candidate["element_ids"],
    }


def skipped_row(item: dict, reason: str) -> dict:
    return {
        "source": "bricklink",
        "item_id": item.get("item_id"),
        "item_type": item.get("item_type"),
        "item_type_name": item.get("item_type_name"),
        "status": "skipped",
        "reason": reason,
        "element_ids": [],
    }


def normalize_candidate(candidate: dict) -> dict:
    return {
        "rebrickable_color_id": candidate.get("color_id"),
        "rebrickable_color_name": candidate.get("color_name"),
        "num_sets": candidate.get("num_sets"),
        "num_set_parts": candidate.get("num_set_parts"),
        "part_img_url": candidate.get("part_img_url"),
        "element_ids": [str(element) for element in candidate.get("elements") or []],
    }


def normalize_color(color: dict) -> dict:
    return {
        "id": color.get("id"),
        "name": color.get("name"),
        "rgb": color.get("rgb"),
        "is_transparent": color.get("is_trans"),
    }


def summarize_rows(rows: list[dict]) -> dict:
    statuses = Counter(row["status"] for row in rows)
    element_ids = sorted({element for row in rows for element in row.get("element_ids", [])})
    return {
        "row_count": len(rows),
        "part_items": sum(1 for row in rows if row.get("item_type") == "P"),
        "mapped_rows": statuses.get("mapped", 0),
        "unmapped_rows": statuses.get("unmapped", 0) + statuses.get("needs_color", 0),
        "skipped_rows": statuses.get("skipped", 0),
        "statuses": dict(sorted(statuses.items())),
        "unique_element_ids": len(element_ids),
        "element_ids": element_ids,
    }


def write_raw(filename: str, payload: dict) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / filename).write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def safe_filename(value: str) -> str:
    return "".join(
        character if character.isalnum() or character in "-_" else "_" for character in value
    )


if __name__ == "__main__":
    sys.exit(main())
