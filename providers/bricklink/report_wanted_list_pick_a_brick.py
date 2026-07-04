#!/usr/bin/env python3
"""Render human-readable reports from wanted-list Pick a Brick comparisons."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_COMPARISON = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "bricklink"
    / ("default-wanted-list.pick-a-brick-comparison.json")
)
REPORT_DIR = PROJECT_ROOT / "data" / "processed" / "bricklink"

CSV_COLUMNS = [
    "item_id",
    "item_type",
    "bricklink_color_id",
    "min_quantity",
    "condition_policy",
    "current_max_price",
    "lego_direct_price",
    "suggested_max_price",
    "price_delta",
    "availability",
    "element_id",
    "design_id",
    "name",
    "comparison_status",
    "recommendation",
]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create CSV and Markdown summaries from a Pick a Brick comparison report."
    )
    parser.add_argument(
        "--comparison",
        type=Path,
        default=DEFAULT_COMPARISON,
        help="Wanted-list Pick a Brick comparison JSON.",
    )
    parser.add_argument(
        "--output-stem",
        type=Path,
        default=REPORT_DIR / "default-wanted-list.pick-a-brick-report.out",
        help="Output path without extension.",
    )
    parser.add_argument(
        "--under-lego-cents",
        type=int,
        default=1,
        help="Suggested max price discount below LEGO direct price, in cents. Default: 1.",
    )
    args = parser.parse_args()

    comparison = json.loads(args.comparison.read_text(encoding="utf-8"))
    rows = build_report_rows(comparison, args.under_lego_cents)

    csv_path = args.output_stem.with_suffix(".csv")
    markdown_path = args.output_stem.with_suffix(".md")
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    write_csv(csv_path, rows)
    write_markdown(markdown_path, comparison, rows, args.under_lego_cents)

    print(f"CSV report: {csv_path}")
    print(f"Markdown report: {markdown_path}")
    print(f"Rows: {len(rows)}")
    return 0


def build_report_rows(comparison: dict, under_lego_cents: int) -> list[dict]:
    return [build_report_row(row, under_lego_cents) for row in comparison.get("rows", [])]


def build_report_row(row: dict, under_lego_cents: int) -> dict:
    best = row.get("best_direct_option") or {}
    direct_price = cents_to_decimal(best.get("cent_amount"))
    suggested_price = suggested_max_price(direct_price, under_lego_cents)
    return {
        "item_id": row.get("item_id") or "",
        "item_type": row.get("item_type") or "",
        "bricklink_color_id": blank_none(row.get("bricklink_color_id")),
        "min_quantity": blank_none(row.get("min_quantity")),
        "condition_policy": "N",
        "current_max_price": row.get("bricklink_max_price") or "",
        "lego_direct_price": format_decimal(direct_price),
        "suggested_max_price": format_decimal(suggested_price),
        "price_delta": row.get("price_delta") or "",
        "availability": best.get("availability") or "",
        "element_id": best.get("element_id") or first_element_id(row),
        "design_id": best.get("design_id") or "",
        "name": best.get("name") or "",
        "comparison_status": row.get("comparison_status") or "",
        "recommendation": report_recommendation(row, suggested_price),
    }


def report_recommendation(row: dict, suggested_price: Decimal | None) -> str:
    if row.get("mapping_status") != "mapped":
        return "manual review: not mapped to a LEGO element"
    if row.get("comparison_status") == "no_direct_availability":
        return "manual review: no current LEGO direct availability"
    if suggested_price is None:
        return row.get("recommendation") or "manual review"
    return f"set BrickLink max to {format_decimal(suggested_price)} if using LEGO-minus policy"


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(path: Path, comparison: dict, rows: list[dict], under_lego_cents: int) -> None:
    summary = comparison.get("summary") or {}
    lines = [
        "# BrickLink Wanted List vs LEGO Pick a Brick",
        "",
        (
            "Pricing policy preview: suggested max price is LEGO direct minus "
            f"{under_lego_cents} cent(s)."
        ),
        "Condition policy preview: future XML updates should set wanted-list items to new (`N`).",
        (
            "Quantity policy preview: do not recommend quantity changes; preserve source "
            "values only where needed for XML validity."
        ),
        "",
        "## Summary",
        "",
        f"- Compared rows: {summary.get('compared_rows', 0)}",
        f"- Available direct rows: {summary.get('available_direct_rows', 0)}",
        f"- Cap above LEGO direct: {summary.get('cap_above_direct_rows', 0)}",
        f"- Cap equal to LEGO direct: {summary.get('cap_equal_direct_rows', 0)}",
        f"- Cap below LEGO direct: {summary.get('cap_below_direct_rows', 0)}",
        f"- No LEGO direct availability: {summary.get('no_direct_availability_rows', 0)}",
        "",
        "## Rows",
        "",
        (
            "| Item | BL Color | Qty | Current Max | LEGO Direct | Suggested Max | Status | "
            "Recommendation |"
        ),
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in rows:
        lines.append(
            " | ".join(
                [
                    f"| {row['item_id']}",
                    str(row["bricklink_color_id"]),
                    str(row["min_quantity"]),
                    row["current_max_price"],
                    row["lego_direct_price"],
                    row["suggested_max_price"],
                    row["comparison_status"],
                    row["recommendation"] + " |",
                ]
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def suggested_max_price(direct_price: Decimal | None, under_lego_cents: int) -> Decimal | None:
    if direct_price is None:
        return None
    suggested = direct_price - (Decimal(under_lego_cents) / Decimal(100))
    if suggested < Decimal("0.00"):
        suggested = Decimal("0.00")
    return suggested.quantize(Decimal("0.01"), rounding=ROUND_DOWN)


def cents_to_decimal(value: int | None) -> Decimal | None:
    if value is None:
        return None
    return (Decimal(value) / Decimal(100)).quantize(Decimal("0.01"))


def format_decimal(value: Decimal | None) -> str:
    if value is None:
        return ""
    return format(value, ".2f")


def blank_none(value: object) -> object:
    return "" if value is None else value


def first_element_id(row: dict) -> str:
    element_ids = row.get("element_ids") or []
    return element_ids[0] if element_ids else ""


if __name__ == "__main__":
    sys.exit(main())
