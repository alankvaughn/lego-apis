#!/usr/bin/env python3
"""Report current Pick a Brick availability by LEGO unit part/color."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "rebrickable"))
from client import RebrickableClient  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from search_elements import normalize_search_result, search_element  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_REBRICKABLE_DIR = PROJECT_ROOT / "data" / "raw" / "rebrickable" / "unit-color-availability"
RAW_PAB_DIR = PROJECT_ROOT / "data" / "raw" / "lego-com" / "pick-a-brick"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "lego-com" / "pick-a-brick"

UNIT_PARTS = (
    {
        "unit_type": "square_tile_1x1",
        "unit_label": "1x1 square tile",
        "part_num": "3070",
        "alternate_item_nos": ("3070b", "30039", "35403", "39727", "53836", "112412", "113480"),
        "part_name": "Tile 1 x 1",
    },
    {
        "unit_type": "round_tile_1x1",
        "unit_label": "1x1 round tile",
        "part_num": "98138",
        "alternate_item_nos": ("35380", "35381", "39797"),
        "part_name": "Tile Round 1 x 1",
    },
    {
        "unit_type": "cheese_slope_1x1",
        "unit_label": "1x1 cheese slope",
        "part_num": "54200",
        "alternate_item_nos": ("18862", "33847", "35338", "50746", "63290", "113476"),
        "part_name": "Slope 30 1 x 1 x 2/3",
    },
    {
        "unit_type": "square_plate_1x1",
        "unit_label": "1x1 square plate",
        "part_num": "3024",
        "alternate_item_nos": ("28554", "30008", "63326"),
        "part_name": "Plate 1 x 1",
    },
    {
        "unit_type": "round_plate_1x1",
        "unit_label": "1x1 round plate",
        "part_num": "4073",
        "alternate_item_nos": (
            "6141",
            "15570",
            "30057",
            "34823",
            "39799",
            "44325",
            "51809",
            "54003",
        ),
        "part_name": "Plate Round 1 x 1",
    },
)

CSV_FIELDS = [
    "unit_type",
    "unit_label",
    "part_num",
    "alternate_item_nos",
    "source_part_nums",
    "part_name",
    "rebrickable_color_id",
    "rebrickable_color_name",
    "lego_color_name",
    "element_id",
    "design_id",
    "availability",
    "pab_available",
    "price",
    "currency",
    "cent_amount",
    "max_order_quantity",
    "delivery_channel",
    "color_hex",
    "element_ids",
    "available_element_ids",
]
AUDIT_RESULT_NAMES = ("rows", "zero_rows", "no_exact_match", "not_available", "error")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate currently available Pick a Brick colors for common 1x1 units."
    )
    parser.add_argument(
        "--unit-type",
        action="append",
        choices=[part["unit_type"] for part in UNIT_PARTS],
        help="Limit to one unit type. Can be passed more than once.",
    )
    parser.add_argument(
        "--locale",
        default="en-us",
        help="LEGO locale for Pick a Brick requests. Default: en-us",
    )
    parser.add_argument(
        "--include-unavailable",
        action="store_true",
        default=True,
        help=(
            "Include Rebrickable colors without an exact available Pick a Brick element. "
            "Default: true."
        ),
    )
    parser.add_argument(
        "--available-only",
        action="store_false",
        dest="include_unavailable",
        help="Only include rows with an exact available Pick a Brick element.",
    )
    parser.add_argument(
        "--output-stem",
        default="unit-color-availability",
        help="Output filename stem under data/processed/lego-com/pick-a-brick/.",
    )
    args = parser.parse_args()

    selected_parts = select_unit_parts(args.unit_type)

    try:
        client = RebrickableClient.from_env()
        part_color_payloads = {
            item_no: fetch_part_colors(client, item_no)
            for part in selected_parts
            for item_no in item_numbers(part)
        }
        pab_payloads = fetch_pick_a_brick_payloads(part_color_payloads, args.locale)
    except FileNotFoundError as exc:
        print(exc)
        return 1
    except ValueError as exc:
        print(exc)
        return 1
    except HTTPError as exc:
        print(f"Provider returned HTTP {exc.code}.")
        return 1
    except URLError as exc:
        print(f"Could not reach provider: {exc.reason}")
        return 1
    except TimeoutError:
        print("Timed out while contacting provider.")
        return 1

    fetched_at = datetime.now(UTC).isoformat()
    report = build_report(
        selected_parts,
        part_color_payloads,
        pab_payloads,
        fetched_at,
        include_unavailable=args.include_unavailable,
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    json_path = PROCESSED_DIR / f"{args.output_stem}.json"
    csv_path = PROCESSED_DIR / f"{args.output_stem}.csv"
    audit_path = PROCESSED_DIR / "unit-color-availability-audit.json"
    write_json(json_path, report)
    write_csv(csv_path, report["rows"])
    audit = build_audit(
        part_color_payloads,
        pab_payloads,
        fetched_at,
        args.locale,
        source_report_path=str(json_path.relative_to(PROJECT_ROOT)),
        source_report_sha256=sha256_path(json_path),
    )
    write_json(audit_path, audit)

    print_summary(report, json_path, csv_path)
    print(f"Audit report: {audit_path}")
    return 0


def select_unit_parts(unit_types: list[str] | None) -> tuple[dict, ...]:
    if not unit_types:
        return UNIT_PARTS
    requested = set(unit_types)
    return tuple(part for part in UNIT_PARTS if part["unit_type"] in requested)


def fetch_part_colors(client: RebrickableClient, part_num: str) -> dict:
    payload = client.get(f"parts/{part_num}/colors/", {"page_size": 1000})
    RAW_REBRICKABLE_DIR.mkdir(parents=True, exist_ok=True)
    write_json(RAW_REBRICKABLE_DIR / f"part-{part_num}-colors.json", payload)
    return payload


def item_numbers(unit_part: dict) -> tuple[str, ...]:
    return tuple(dict.fromkeys([unit_part["part_num"], *unit_part.get("alternate_item_nos", ())]))


def fetch_pick_a_brick_payloads(part_color_payloads: dict[str, dict], locale: str) -> list[dict]:
    element_ids = sorted(
        {
            str(element_id)
            for payload in part_color_payloads.values()
            for color in payload.get("results", [])
            for element_id in color.get("elements") or []
        }
    )
    payloads = []
    raw_results = []
    normalized_results = []
    for element_id in element_ids:
        payload = search_element(element_id, locale)
        normalized = normalize_search_result(element_id, payload)
        payloads.append(normalized)
        raw_results.append({"element_id": element_id, "response": payload})
        normalized_results.append(normalized)

    if element_ids:
        RAW_PAB_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        suffix = "-".join(element_ids)
        if len(suffix) > 160:
            suffix = f"{len(element_ids)}-unit-color-elements"
        write_json(
            RAW_PAB_DIR / f"search-elements-{suffix}.json",
            {
                "source": "lego-com-pick-a-brick",
                "fetched_at": datetime.now(UTC).isoformat(),
                "results": raw_results,
            },
        )
        write_json(
            PROCESSED_DIR / f"search-elements-{suffix}.normalized.json",
            {
                "source": "lego-com-pick-a-brick",
                "fetched_at": datetime.now(UTC).isoformat(),
                "results": normalized_results,
            },
        )

    return payloads


def build_report(
    unit_parts: tuple[dict, ...],
    part_color_payloads: dict[str, dict],
    pick_a_brick_results: list[dict],
    fetched_at: str,
    *,
    include_unavailable: bool = True,
) -> dict:
    pab_by_element_id = {str(row.get("searched_element_id")): row for row in pick_a_brick_results}
    rows = []
    for unit_part in unit_parts:
        for color in aggregate_unit_colors(unit_part, part_color_payloads):
            row = build_color_row(unit_part, color, pab_by_element_id)
            if include_unavailable or row["availability"] == "AVAILABLE":
                rows.append(row)

    return {
        "source": "rebrickable-lego-com-pick-a-brick",
        "document_type": "unit_color_availability",
        "fetched_at": fetched_at,
        "unit_parts": list(unit_parts),
        "summary": summarize_rows(unit_parts, rows, include_unavailable),
        "rows": rows,
    }


def build_audit(
    part_color_payloads: Mapping[str, object],
    pick_a_brick_results: Sequence[object],
    fetched_at: str,
    locale: str,
    *,
    source_report_path: str,
    source_report_sha256: str,
) -> dict:
    queries = []

    for queried_id, payload in part_color_payloads.items():
        result, row_count, error = classify_rebrickable_audit_result(payload)
        queries.append(
            {
                "provider": "rebrickable",
                "query_kind": "part_colors",
                "queried_id": str(queried_id),
                "result": result,
                "row_count": row_count,
                "error": error,
            }
        )

    for row in pick_a_brick_results:
        queried_id, result, row_count, error = classify_pick_a_brick_audit_result(row)
        queries.append(
            {
                "provider": "lego-com",
                "query_kind": "search_elements",
                "queried_id": queried_id,
                "result": result,
                "row_count": row_count,
                "error": error,
            }
        )

    queries.sort(
        key=lambda query: (
            query["provider"],
            query["query_kind"],
            query["queried_id"],
        )
    )
    summary = {
        "total": len(queries),
        **{
            result_name: sum(1 for query in queries if query["result"] == result_name)
            for result_name in AUDIT_RESULT_NAMES
        },
    }
    return {
        "document_type": "unit_color_availability_audit",
        "schema_version": 1,
        "fetched_at": fetched_at,
        "locale": locale,
        "source_report": {
            "path": source_report_path,
            "sha256": source_report_sha256,
        },
        "queries": queries,
        "summary": summary,
    }


def classify_rebrickable_audit_result(payload: object) -> tuple[str, int, str | None]:
    if not isinstance(payload, dict):
        return "error", 0, "Malformed Rebrickable payload: expected an object."
    results = payload.get("results")
    if not isinstance(results, list):
        return "error", 0, "Malformed Rebrickable payload: expected a results list."
    if not results:
        return "zero_rows", 0, None
    return "rows", len(results), None


def classify_pick_a_brick_audit_result(
    row: object,
) -> tuple[str, str, int, str | None]:
    if not isinstance(row, dict):
        return "", "error", 0, "Malformed Pick a Brick result: expected an object."

    queried_id = str(row.get("searched_element_id") or "")
    count = row.get("count")
    exact_match = row.get("exact_match")
    if not queried_id:
        return queried_id, "error", 0, "Malformed Pick a Brick result: missing queried ID."
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        return queried_id, "error", 0, "Malformed Pick a Brick result: invalid row count."
    if not isinstance(exact_match, bool) or "result" not in row:
        return queried_id, "error", count, "Malformed Pick a Brick result structure."

    result = row["result"]
    if result is None:
        if count == 0:
            return queried_id, "zero_rows", 0, None
        return queried_id, "error", count, "Malformed Pick a Brick result structure."
    if not isinstance(result, dict):
        return queried_id, "error", count, "Malformed Pick a Brick result structure."
    if not exact_match:
        return queried_id, "no_exact_match", count, None

    availability = result.get("availability")
    if not isinstance(availability, str):
        return queried_id, "error", count, "Malformed Pick a Brick availability."
    if availability != "AVAILABLE":
        return queried_id, "not_available", count, None
    return queried_id, "rows", count, None


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class SourceColorRow(TypedDict):
    source_part_num: str
    num_sets: int | None
    num_set_parts: int | None
    part_img_url: str | None
    elements: list[str]


class AggregatedUnitColor(TypedDict):
    color_id: int
    color_name: str | None
    num_sets: int | None
    num_set_parts: int | None
    part_img_url: str | None
    elements: list[str]
    source_part_nums: list[str]
    source_color_rows: list[SourceColorRow]


def aggregate_unit_colors(
    unit_part: dict, part_color_payloads: dict[str, dict]
) -> list[AggregatedUnitColor]:
    colors_by_id: dict[int, AggregatedUnitColor] = {}
    for source_part_num in item_numbers(unit_part):
        payload = part_color_payloads.get(source_part_num, {})
        for color in payload.get("results", []):
            color_id = color.get("color_id")
            if color_id is None:
                continue
            existing = colors_by_id.setdefault(
                color_id,
                {
                    "color_id": color_id,
                    "color_name": color.get("color_name"),
                    "num_sets": color.get("num_sets"),
                    "num_set_parts": color.get("num_set_parts"),
                    "part_img_url": color.get("part_img_url"),
                    "elements": [],
                    "source_part_nums": [],
                    "source_color_rows": [],
                },
            )
            existing["elements"] = sorted(
                {str(element) for element in existing["elements"] + (color.get("elements") or [])}
            )
            existing["source_part_nums"] = sorted({*existing["source_part_nums"], source_part_num})
            existing["source_color_rows"].append(
                {
                    "source_part_num": source_part_num,
                    "num_sets": color.get("num_sets"),
                    "num_set_parts": color.get("num_set_parts"),
                    "part_img_url": color.get("part_img_url"),
                    "elements": [str(element) for element in color.get("elements") or []],
                }
            )
            existing["num_sets"] = max_known(existing.get("num_sets"), color.get("num_sets"))
            existing["num_set_parts"] = max_known(
                existing.get("num_set_parts"), color.get("num_set_parts")
            )
            existing["part_img_url"] = existing.get("part_img_url") or color.get("part_img_url")

    return sorted(
        colors_by_id.values(), key=lambda color: (str(color["color_name"]), color["color_id"])
    )


def max_known(*values: int | None) -> int | None:
    known = [value for value in values if value is not None]
    return max(known) if known else None


def build_color_row(
    unit_part: dict, color: AggregatedUnitColor, pab_by_element_id: dict[str, dict]
) -> dict:
    element_ids = [str(element_id) for element_id in color.get("elements") or []]
    options = [
        normalize_option(pab_by_element_id.get(element_id), element_id)
        for element_id in element_ids
    ]
    available_options = [
        option
        for option in options
        if option["exact_match"] and option["availability"] == "AVAILABLE"
    ]
    best = choose_best_option(available_options)

    return {
        **unit_part,
        "alternate_item_nos": list(unit_part.get("alternate_item_nos", ())),
        "source_part_nums": color.get("source_part_nums", []),
        "rebrickable_color_id": color.get("color_id"),
        "rebrickable_color_name": color.get("color_name"),
        "num_sets": color.get("num_sets"),
        "num_set_parts": color.get("num_set_parts"),
        "part_img_url": color.get("part_img_url"),
        "element_ids": element_ids,
        "available_element_ids": [option["element_id"] for option in available_options],
        "element_id": best.get("element_id"),
        "design_id": best.get("design_id"),
        "availability": best.get("availability") or "NOT_AVAILABLE",
        "pab_available": bool(available_options),
        "lego_color_name": best.get("lego_color_name"),
        "color_hex": best.get("color_hex"),
        "price": best.get("formatted_amount"),
        "currency": best.get("currency_code"),
        "cent_amount": best.get("cent_amount"),
        "max_order_quantity": best.get("max_order_quantity"),
        "delivery_channel": best.get("delivery_channel"),
        "image_url": best.get("image_url"),
        "pick_a_brick_options": options,
        "source_color_rows": color.get("source_color_rows", []),
    }


def normalize_option(row: dict | None, searched_element_id: str) -> dict:
    if not row:
        return {
            "searched_element_id": searched_element_id,
            "exact_match": False,
            "element_id": None,
            "availability": None,
        }

    result = row.get("result") or {}
    price = result.get("price") or {}
    facets = result.get("facets") or {}
    color = facets.get("color") or {}
    return {
        "searched_element_id": searched_element_id,
        "exact_match": bool(row.get("exact_match")),
        "element_id": result.get("element_id"),
        "design_id": result.get("design_id"),
        "name": result.get("name"),
        "availability": result.get("availability"),
        "lego_color_name": color.get("name"),
        "color_hex": result.get("color_hex"),
        "cent_amount": price.get("cent_amount"),
        "formatted_amount": price.get("formatted_amount"),
        "currency_code": price.get("currency_code"),
        "max_order_quantity": result.get("max_order_quantity"),
        "delivery_channel": result.get("delivery_channel"),
        "image_url": result.get("image_url"),
    }


def choose_best_option(options: list[dict]) -> dict:
    if not options:
        return {}
    return sorted(
        options,
        key=lambda option: (
            option.get("cent_amount") is None,
            option.get("cent_amount") or 0,
            str(option.get("element_id") or ""),
        ),
    )[0]


def summarize_rows(
    unit_parts: tuple[dict, ...], rows: list[dict], include_unavailable: bool
) -> dict:
    available_rows = [row for row in rows if row["availability"] == "AVAILABLE"]
    return {
        "unit_part_count": len(unit_parts),
        "row_count": len(rows),
        "available_color_rows": len(available_rows),
        "include_unavailable": include_unavailable,
        "available_by_unit_type": {
            part["unit_type"]: sum(
                1 for row in available_rows if row["unit_type"] == part["unit_type"]
            )
            for part in unit_parts
        },
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    field: ";".join(row[field])
                    if isinstance(row.get(field), list)
                    else row.get(field)
                    for field in CSV_FIELDS
                }
            )


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def print_summary(report: dict, json_path: Path, csv_path: Path) -> None:
    summary = report["summary"]
    print(f"Considered color rows: {summary['row_count']}")
    print(f"Available color rows: {summary['available_color_rows']}")
    print(f"Not PAB-available rows: {summary['row_count'] - summary['available_color_rows']}")
    for unit_type, count in summary["available_by_unit_type"].items():
        print(f"{unit_type}: {count}")
    print(f"JSON report: {json_path}")
    print(f"CSV report: {csv_path}")


if __name__ == "__main__":
    sys.exit(main())
