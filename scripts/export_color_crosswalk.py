#!/usr/bin/env python3
"""Export the Rebrickable to BrickLink color ID crosswalk."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "processed" / "rebrickable" / "colors.json"
# Advisory v2 sibling: schema v2 verification ignores extra files by design (review Q24).
DEFAULT_OUTPUT = PROJECT_ROOT / "outputs" / "mosaic-dataset-v2" / "color_id_crosswalk.csv"
CROSSWALK_FIELDS = (
    "rebrickable_color_id",
    "rebrickable_color_name",
    "rgb",
    "bricklink_color_id",
    "bricklink_color_name",
)


class ExportError(ValueError):
    """Raised when source color data violates the crosswalk contract."""


def normalize_rgb(value: Any) -> str:
    rgb = str(value).strip().lstrip("#").upper()
    if len(rgb) != 6:
        raise ExportError(f"Invalid RGB value {value!r}.")
    try:
        int(rgb, 16)
    except ValueError as exc:
        raise ExportError(f"Invalid RGB value {value!r}.") from exc
    return rgb


def parse_int(value: Any, field: str) -> int:
    try:
        if isinstance(value, bool):
            raise ValueError
        return int(str(value))
    except (TypeError, ValueError) as exc:
        raise ExportError(f"{field} must be an integer: {value!r}.") from exc


def bricklink_name(ext_descrs: Any, index: int) -> str:
    if not isinstance(ext_descrs, list) or index >= len(ext_descrs):
        return ""
    entry = ext_descrs[index]
    if isinstance(entry, list) and entry:
        return str(entry[0])
    if isinstance(entry, str):
        return entry
    return ""


def bricklink_external_ids(color: dict[str, Any]) -> tuple[list[Any], Any]:
    external_ids = color.get("external_ids")
    if not isinstance(external_ids, dict):
        return [], []
    bricklink = external_ids.get("BrickLink")
    if not isinstance(bricklink, dict):
        return [], []
    ext_ids = bricklink.get("ext_ids") or []
    if not isinstance(ext_ids, list):
        raise ExportError(f"BrickLink ext_ids must be a list for color {color.get('id')!r}.")
    return ext_ids, bricklink.get("ext_descrs")


def build_crosswalk_rows(payload: dict[str, Any]) -> list[dict[str, str]]:
    colors = payload.get("colors")
    if not isinstance(colors, list):
        raise ExportError("Processed colors source must contain a colors list.")

    rows_by_pair: dict[tuple[int, int], dict[str, str]] = {}
    for color in colors:
        if not isinstance(color, dict):
            raise ExportError("Every processed color entry must be an object.")
        rebrickable_color_id = parse_int(color.get("id"), "Rebrickable color id")
        rebrickable_color_name = str(color.get("name") or "")
        rgb = normalize_rgb(color.get("rgb"))
        ext_ids, ext_descrs = bricklink_external_ids(color)

        for index, ext_id in enumerate(ext_ids):
            bricklink_color_id = parse_int(ext_id, "BrickLink color id")
            row = {
                "rebrickable_color_id": str(rebrickable_color_id),
                "rebrickable_color_name": rebrickable_color_name,
                "rgb": rgb,
                "bricklink_color_id": str(bricklink_color_id),
                "bricklink_color_name": bricklink_name(ext_descrs, index),
            }
            pair = (rebrickable_color_id, bricklink_color_id)
            previous = rows_by_pair.get(pair)
            if previous is not None:
                if previous != row:
                    raise ExportError(f"Conflicting duplicate color pair {pair!r}.")
                continue
            rows_by_pair[pair] = row

    return sorted(
        rows_by_pair.values(),
        key=lambda row: (int(row["rebrickable_color_id"]), int(row["bricklink_color_id"])),
    )


def write_crosswalk(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.tmp")
    try:
        with temp_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=CROSSWALK_FIELDS,
                lineterminator="\r\n",
            )
            writer.writeheader()
            writer.writerows(rows)
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def export_crosswalk(source_path: Path, output_path: Path) -> int:
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    rows = build_crosswalk_rows(payload)
    write_crosswalk(output_path, rows)
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Rebrickable to BrickLink color IDs.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    try:
        row_count = export_crosswalk(args.source, args.output)
    except (OSError, json.JSONDecodeError, ExportError) as exc:
        print(f"Crosswalk export failed: {exc}", file=sys.stderr)
        return 1

    print(f"Exported {row_count} color crosswalk rows to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
