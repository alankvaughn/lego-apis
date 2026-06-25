#!/usr/bin/env python3
"""Compare mapped BrickLink wanted-list rows against LEGO Pick a Brick results."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MAPPING = PROCESSED_BRICKLINK = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "bricklink"
    / ("default-wanted-list.rebrickable-mapping.json")
)
PAB_DIR = PROJECT_ROOT / "data" / "processed" / "lego-com" / "pick-a-brick"
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "bricklink"
    / ("default-wanted-list.pick-a-brick-comparison.json")
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare BrickLink wanted-list max prices to Pick a Brick direct prices."
    )
    parser.add_argument(
        "--mapping",
        type=Path,
        default=DEFAULT_MAPPING,
        help="Wanted-list Rebrickable mapping report JSON.",
    )
    parser.add_argument(
        "--pick-a-brick",
        type=Path,
        default=None,
        help="Normalized Pick a Brick search result JSON. Defaults to newest normalized PaB file.",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output report path.")
    args = parser.parse_args()

    pab_path = args.pick_a_brick or newest_pick_a_brick_file()
    if pab_path is None:
        print(f"No Pick a Brick normalized files found under {PAB_DIR}")
        return 1

    mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
    pick_a_brick = json.loads(pab_path.read_text(encoding="utf-8"))
    report = compare(mapping, pick_a_brick)
    report["inputs"] = {
        "mapping": str(args.mapping),
        "pick_a_brick": str(pab_path),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = report["summary"]
    print(f"Compared wanted list to Pick a Brick: {args.mapping}")
    print(f"Pick a Brick results: {pab_path}")
    print(f"Rows compared: {summary['compared_rows']}")
    print(f"Available direct rows: {summary['available_direct_rows']}")
    print(f"Cap above direct price: {summary['cap_above_direct_rows']}")
    print(f"Cap equal direct price: {summary['cap_equal_direct_rows']}")
    print(f"Cap below direct price: {summary['cap_below_direct_rows']}")
    print(f"No direct availability: {summary['no_direct_availability_rows']}")
    print(f"Output: {args.output}")
    return 0


def newest_pick_a_brick_file() -> Path | None:
    files = sorted(PAB_DIR.glob("*.normalized.json"), key=lambda path: path.stat().st_mtime)
    return files[-1] if files else None


def compare(mapping: dict, pick_a_brick: dict) -> dict:
    pab_by_element_id = {
        str(row.get("searched_element_id")): row for row in pick_a_brick.get("results", [])
    }
    rows = [compare_row(row, pab_by_element_id) for row in mapping.get("rows", [])]
    return {
        "source": "bricklink-lego-com-pick-a-brick",
        "document_type": "wanted_list_pick_a_brick_comparison",
        "mapping_summary": mapping.get("summary"),
        "pick_a_brick_fetched_at": pick_a_brick.get("fetched_at"),
        "summary": summarize_rows(rows),
        "rows": rows,
    }


def compare_row(row: dict, pab_by_element_id: dict[str, dict]) -> dict:
    compared = {
        "item_id": row.get("item_id"),
        "item_type": row.get("item_type"),
        "bricklink_color_id": row.get("bricklink_color_id"),
        "min_quantity": row.get("min_quantity"),
        "bricklink_max_price": row.get("max_price"),
        "mapping_status": row.get("status"),
        "mapping_reason": row.get("reason"),
        "element_ids": row.get("element_ids", []),
        "pick_a_brick_results": [
            normalize_pab_result(pab_by_element_id.get(element_id), element_id)
            for element_id in row.get("element_ids", [])
        ],
    }
    direct_options = [
        result
        for result in compared["pick_a_brick_results"]
        if result["exact_match"]
        and result["availability"] == "AVAILABLE"
        and result["cent_amount"] is not None
    ]
    if not direct_options:
        return {
            **compared,
            "comparison_status": "no_direct_availability",
            "best_direct_option": None,
            "price_delta": None,
            "recommendation": "keep_manual_review",
        }

    best_direct_option = min(direct_options, key=lambda result: result["cent_amount"])
    max_price = optional_decimal(row.get("max_price"))
    if max_price is None:
        comparison_status = "no_bricklink_max_price"
        price_delta = None
        recommendation = "set_cap_from_direct_price"
    else:
        direct_price = Decimal(best_direct_option["cent_amount"]) / Decimal(100)
        price_delta = format(max_price - direct_price, ".4f")
        if max_price > direct_price:
            comparison_status = "cap_above_direct_price"
            recommendation = "lower_or_review_bricklink_cap"
        elif max_price == direct_price:
            comparison_status = "cap_equal_direct_price"
            recommendation = "cap_matches_direct_price"
        else:
            comparison_status = "cap_below_direct_price"
            recommendation = "bricklink_cap_is_below_direct_price"

    return {
        **compared,
        "comparison_status": comparison_status,
        "best_direct_option": best_direct_option,
        "price_delta": price_delta,
        "recommendation": recommendation,
    }


def normalize_pab_result(row: dict | None, element_id: str) -> dict:
    if row is None:
        return {
            "searched_element_id": element_id,
            "exact_match": False,
            "element_id": None,
            "design_id": None,
            "availability": None,
            "cent_amount": None,
            "formatted_amount": None,
            "currency_code": None,
            "name": None,
        }
    result = row.get("result") or {}
    price = result.get("price") or {}
    return {
        "searched_element_id": element_id,
        "exact_match": bool(row.get("exact_match")),
        "element_id": result.get("element_id"),
        "design_id": result.get("design_id"),
        "availability": result.get("availability"),
        "cent_amount": price.get("cent_amount"),
        "formatted_amount": price.get("formatted_amount"),
        "currency_code": price.get("currency_code"),
        "name": result.get("name"),
    }


def summarize_rows(rows: list[dict]) -> dict:
    compared_rows = [row for row in rows if row.get("mapping_status") == "mapped"]
    return {
        "row_count": len(rows),
        "compared_rows": len(compared_rows),
        "available_direct_rows": sum(
            1 for row in compared_rows if row["comparison_status"] != "no_direct_availability"
        ),
        "no_direct_availability_rows": sum(
            1 for row in compared_rows if row["comparison_status"] == "no_direct_availability"
        ),
        "cap_above_direct_rows": sum(
            1 for row in compared_rows if row["comparison_status"] == "cap_above_direct_price"
        ),
        "cap_equal_direct_rows": sum(
            1 for row in compared_rows if row["comparison_status"] == "cap_equal_direct_price"
        ),
        "cap_below_direct_rows": sum(
            1 for row in compared_rows if row["comparison_status"] == "cap_below_direct_price"
        ),
        "no_bricklink_max_price_rows": sum(
            1 for row in compared_rows if row["comparison_status"] == "no_bricklink_max_price"
        ),
        "manual_review_rows": sum(
            1 for row in rows if row["comparison_status"] == "no_direct_availability"
        ),
    }


def optional_decimal(value: str | None) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(value)


if __name__ == "__main__":
    sys.exit(main())
