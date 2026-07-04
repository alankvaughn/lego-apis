#!/usr/bin/env python3
"""Import a BrickLink wanted-list XML export into normalized JSON."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

import defusedxml.ElementTree as ET

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "bricklink"

ITEM_TYPE_NAMES = {
    "B": "book",
    "C": "gear",
    "G": "original_box",
    "I": "instruction",
    "M": "minifig",
    "O": "catalog",
    "P": "part",
    "S": "set",
    "U": "unsorted_lot",
}

CONDITION_NAMES = {
    "N": "new",
    "U": "used",
    "X": "any",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Import a BrickLink wanted-list XML export.")
    parser.add_argument("xml_path", type=Path, help="Path to a BrickLink wanted-list XML file.")
    parser.add_argument(
        "--output",
        type=Path,
        help="Output JSON path. Defaults to data/processed/bricklink/<xml-stem>.normalized.json",
    )
    args = parser.parse_args()

    try:
        normalized = normalize_wanted_list(args.xml_path)
    except FileNotFoundError:
        print(f"Missing XML file: {args.xml_path}")
        return 1
    except ET.ParseError as exc:
        print(f"Could not parse BrickLink XML: {exc}")
        return 1
    except ValueError as exc:
        print(exc)
        return 1

    output_path = args.output or default_output_path(args.xml_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    summary = normalized["summary"]
    print(f"Imported BrickLink wanted list: {args.xml_path}")
    print(f"Items: {summary['item_count']}")
    print(f"Types: {summary['item_types']}")
    print(f"Total minimum quantity: {summary['total_min_quantity']}")
    print(f"Items without max price: {summary['items_without_max_price']}")
    print(f"Normalized output: {output_path}")
    return 0


def default_output_path(xml_path: Path) -> Path:
    safe_stem = xml_path.stem.lower().replace(" ", "-")
    return PROCESSED_DIR / f"{safe_stem}.normalized.json"


def normalize_wanted_list(xml_path: Path) -> dict:
    root = ET.parse(xml_path).getroot()
    if root.tag != "INVENTORY":
        raise ValueError(f"Expected INVENTORY root element, got {root.tag!r}")

    items = [normalize_item(item) for item in root.findall("ITEM")]
    return {
        "source": "bricklink",
        "document_type": "wanted_list",
        "input_file": str(xml_path),
        "summary": summarize_items(items),
        "items": items,
    }


def normalize_item(item: ET.Element) -> dict:
    item_type = text(item, "ITEMTYPE")
    item_id = text(item, "ITEMID")
    condition = text(item, "CONDITION")
    color_id = optional_int(text(item, "COLOR"))
    max_price = optional_price(text(item, "MAXPRICE"))
    min_quantity = optional_int(text(item, "MINQTY"))

    if not item_type:
        raise ValueError("Wanted-list item is missing ITEMTYPE")
    if not item_id:
        raise ValueError("Wanted-list item is missing ITEMID")

    return {
        "source": "bricklink",
        "item_type": item_type,
        "item_type_name": ITEM_TYPE_NAMES.get(item_type, "unknown"),
        "item_id": item_id,
        "color_id": color_id,
        "max_price": max_price,
        "min_quantity": min_quantity,
        "condition": condition,
        "condition_name": CONDITION_NAMES.get(condition, "unknown"),
        "remarks": text(item, "REMARKS"),
        "notify": text(item, "NOTIFY"),
    }


def summarize_items(items: list[dict]) -> dict:
    item_types = Counter(item["item_type"] for item in items)
    conditions = Counter(item["condition"] for item in items)
    return {
        "item_count": len(items),
        "item_types": dict(sorted(item_types.items())),
        "conditions": dict(sorted(conditions.items())),
        "total_min_quantity": sum(item["min_quantity"] or 0 for item in items),
        "items_missing_color": sum(1 for item in items if item["color_id"] is None),
        "items_without_max_price": sum(1 for item in items if item["max_price"] is None),
    }


def text(item: ET.Element, tag: str) -> str:
    return (item.findtext(tag) or "").strip()


def optional_int(value: str) -> int | None:
    if not value:
        return None
    return int(value)


def optional_price(value: str) -> str | None:
    if not value:
        return None
    try:
        price = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid MAXPRICE value: {value!r}") from exc
    if price < 0:
        return None
    return format(price, ".4f")


if __name__ == "__main__":
    sys.exit(main())
