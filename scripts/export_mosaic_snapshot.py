#!/usr/bin/env python3
"""Export and verify the versioned Mosaic Studio unit-palette snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "lego-com"
    / "pick-a-brick"
    / "unit-color-availability.json"
)
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs" / "mosaic-dataset"
DEFAULT_OUTPUT_DIR_V2 = PROJECT_ROOT / "outputs" / "mosaic-dataset-v2"
CSV_NAME = "unit_palettes.csv"
ELEMENTS_CSV_NAME = "unit_color_elements.csv"
MANIFEST_NAME = "manifest.json"
DIFF_SUMMARY_NAME = "diff-summary.json"
CSV_FIELDS = (
    "unit_type",
    "unit_label",
    "part_name",
    "color_name",
    "rebrickable_name",
    "rgb",
    "finish",
    "available_by_default",
    "notes",
)
CSV_FIELDS_V2 = (
    "unit_type",
    "unit_label",
    "part_name",
    "color_name",
    "rebrickable_name",
    "rebrickable_color_id",
    "rgb",
    "finish",
    "available_by_default",
    "price_cents",
    "currency",
)
ELEMENTS_FIELDS = (
    "unit_type",
    "rebrickable_color_id",
    "color_name",
    "element_id",
    "design_id",
    "is_best",
    "source_part_nums",
)
UNIT_ORDER = (
    "round_plate_1x1",
    "square_plate_1x1",
    "round_tile_1x1",
    "square_tile_1x1",
    "cheese_slope_1x1",
)
UNIT_ORDER_INDEX = {unit_type: index for index, unit_type in enumerate(UNIT_ORDER)}
KNOWN_OPAQUE_REBRICKABLE_NAMES = frozenset(
    {
        "Black",
        "Blue",
        "Bright Green",
        "Bright Light Blue",
        "Bright Light Orange",
        "Bright Light Yellow",
        "Bright Pink",
        "Coral",
        "Dark Azure",
        "Dark Blue",
        "Dark Bluish Gray",
        "Dark Brown",
        "Dark Green",
        "Dark Orange",
        "Dark Pink",
        "Dark Purple",
        "Dark Red",
        "Dark Tan",
        "Dark Turquoise",
        "Green",
        "Lavender",
        "Light Aqua",
        "Light Bluish Gray",
        "Light Nougat",
        "Lime",
        "Magenta",
        "Medium Azure",
        "Medium Blue",
        "Medium Lavender",
        "Medium Nougat",
        "Nougat",
        "Olive Green",
        "Orange",
        "Red",
        "Reddish Brown",
        "Reddish Orange",
        "Sand Blue",
        "Sand Green",
        "Tan",
        "Vibrant Yellow",
        "Warm Pink",
        "White",
        "Yellow",
        "Yellowish Green",
    }
)


class ExportError(ValueError):
    """Raised when source data or a promoted bundle violates the v1 contract."""


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify_finish(rebrickable_name: str) -> str:
    if rebrickable_name.startswith(("Trans-", "Opal Trans-")):
        return "transparent"
    if rebrickable_name.startswith(("Metallic ", "Pearl ", "Glow in Dark ")):
        return "special"
    if rebrickable_name == "Flat Silver":
        return "special"
    if rebrickable_name in KNOWN_OPAQUE_REBRICKABLE_NAMES:
        return "opaque"
    raise ExportError(f"Unknown finish classification for {rebrickable_name!r}.")


def require(row: dict[str, Any], field: str) -> Any:
    value = row.get(field)
    if value is None or value == "" or value == []:
        raise ExportError(f"Available provider row is missing required field {field!r}.")
    return value


def normalize_rgb(value: Any) -> str:
    rgb = str(value).strip().lstrip("#").upper()
    if len(rgb) != 6:
        raise ExportError(f"Invalid RGB value {value!r}.")
    try:
        int(rgb, 16)
    except ValueError as exc:
        raise ExportError(f"Invalid RGB value {value!r}.") from exc
    return rgb


def parse_price_cents(price: Any, currency: Any) -> int:
    formatted_price = str(price).strip()
    currency_code = str(currency).strip()
    if len(currency_code) != 3 or not currency_code.isalpha() or not currency_code.isupper():
        raise ExportError(f"Invalid ISO-4217 currency code {currency!r}.")
    if formatted_price.startswith("$"):
        formatted_price = formatted_price[1:]
    try:
        amount = Decimal(formatted_price)
    except InvalidOperation as exc:
        raise ExportError(f"Price {price!r} does not parse to exact minor units.") from exc
    minor_units = amount * 100
    if amount < 0 or minor_units != minor_units.to_integral_value():
        raise ExportError(f"Price {price!r} does not parse to exact minor units.")
    return int(minor_units)


def source_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    if report.get("document_type") != "unit_color_availability":
        raise ExportError("Unsupported source document type.")
    rows = report.get("rows")
    if not isinstance(rows, list):
        raise ExportError("Source report must contain a rows list.")
    return rows


def export_rows(
    report: dict[str, Any],
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    exported: list[tuple[dict[str, str], dict[str, Any]]] = []
    consumer_keys: set[tuple[str, str]] = set()

    for provider_row in source_rows(report):
        if provider_row.get("availability") != "AVAILABLE" or not provider_row.get("pab_available"):
            continue

        unit_type = str(require(provider_row, "unit_type"))
        if unit_type not in UNIT_ORDER_INDEX:
            raise ExportError(f"Unsupported unit type {unit_type!r}.")
        color_name = str(require(provider_row, "lego_color_name"))
        consumer_key = (unit_type, color_name)
        if consumer_key in consumer_keys:
            raise ExportError(f"Duplicate consumer key {consumer_key!r}.")
        consumer_keys.add(consumer_key)

        rebrickable_name = str(require(provider_row, "rebrickable_color_name"))
        finish = classify_finish(rebrickable_name)
        rgb = normalize_rgb(require(provider_row, "color_hex"))
        element_id = str(require(provider_row, "element_id"))
        design_id = str(require(provider_row, "design_id"))
        rebrickable_color_id = require(provider_row, "rebrickable_color_id")
        source_part_nums = [str(value) for value in require(provider_row, "source_part_nums")]
        element_ids = [str(value) for value in require(provider_row, "element_ids")]
        available_element_ids = [
            str(value) for value in require(provider_row, "available_element_ids")
        ]
        price = str(require(provider_row, "price"))
        currency = str(require(provider_row, "currency"))

        csv_row = {
            "unit_type": unit_type,
            "unit_label": str(require(provider_row, "unit_label")),
            "part_name": str(require(provider_row, "part_name")),
            "color_name": color_name,
            "rebrickable_name": "" if rebrickable_name == color_name else rebrickable_name,
            "rgb": rgb,
            "finish": finish,
            "available_by_default": "true" if finish == "opaque" else "false",
            "notes": (
                f"Pick a Brick available; element_id={element_id}; "
                f"source_part_nums={';'.join(source_part_nums)}; price={price} {currency}"
            ),
        }
        provider_ids = {
            "unit_type": unit_type,
            "color_name": color_name,
            "rgb": rgb,
            "rebrickable_color_id": rebrickable_color_id,
            "element_id": element_id,
            "element_ids": element_ids,
            "available_element_ids": available_element_ids,
            "design_id": design_id,
        }
        exported.append((csv_row, provider_ids))

    exported.sort(
        key=lambda pair: (
            UNIT_ORDER_INDEX[pair[0]["unit_type"]],
            pair[0]["finish"] != "opaque",
            pair[0]["color_name"].casefold(),
            str(pair[1]["rebrickable_color_id"]),
            pair[0]["rgb"],
        )
    )
    return [pair[0] for pair in exported], [pair[1] for pair in exported]


def export_rows_v2(
    report: dict[str, Any],
) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    palette_rows: list[dict[str, str]] = []
    element_rows: list[dict[str, str]] = []
    consumer_keys: set[tuple[str, str]] = set()
    excluded_count = 0

    for provider_row in source_rows(report):
        if provider_row.get("availability") != "AVAILABLE" or not provider_row.get("pab_available"):
            excluded_count += 1
            continue

        unit_type = str(require(provider_row, "unit_type"))
        if unit_type not in UNIT_ORDER_INDEX:
            raise ExportError(f"Unsupported unit type {unit_type!r}.")
        color_name = str(require(provider_row, "lego_color_name"))
        consumer_key = (unit_type, color_name)
        if consumer_key in consumer_keys:
            raise ExportError(f"Duplicate consumer key {consumer_key!r}.")
        consumer_keys.add(consumer_key)

        rebrickable_name = str(require(provider_row, "rebrickable_color_name"))
        rebrickable_color_id = str(require(provider_row, "rebrickable_color_id"))
        finish = classify_finish(rebrickable_name)
        rgb = normalize_rgb(require(provider_row, "color_hex"))
        best_element_id = str(require(provider_row, "element_id"))
        available_element_ids = [
            str(value) for value in require(provider_row, "available_element_ids")
        ]
        if best_element_id not in available_element_ids:
            raise ExportError(
                f"Best element {best_element_id!r} is not among available elements "
                f"for {consumer_key!r}."
            )
        design_id_value = provider_row.get("design_id")
        design_id = "" if design_id_value is None else str(design_id_value)
        source_part_nums = [str(value) for value in require(provider_row, "source_part_nums")]
        currency = str(require(provider_row, "currency"))
        price_cents = parse_price_cents(require(provider_row, "price"), currency)

        palette_rows.append(
            {
                "unit_type": unit_type,
                "unit_label": str(require(provider_row, "unit_label")),
                "part_name": str(require(provider_row, "part_name")),
                "color_name": color_name,
                "rebrickable_name": ("" if rebrickable_name == color_name else rebrickable_name),
                "rebrickable_color_id": rebrickable_color_id,
                "rgb": rgb,
                "finish": finish,
                "available_by_default": "true" if finish == "opaque" else "false",
                "price_cents": str(price_cents),
                "currency": currency,
            }
        )
        element_rows.extend(
            {
                "unit_type": unit_type,
                "rebrickable_color_id": rebrickable_color_id,
                "color_name": color_name,
                "element_id": element_id,
                "design_id": design_id,
                "is_best": "true" if element_id == best_element_id else "false",
                "source_part_nums": ";".join(source_part_nums),
            }
            for element_id in available_element_ids
        )

    palette_rows.sort(
        key=lambda row: (
            UNIT_ORDER_INDEX[row["unit_type"]],
            row["finish"] != "opaque",
            row["color_name"].casefold(),
            row["rebrickable_color_id"],
            row["rgb"],
        )
    )
    element_rows.sort(
        key=lambda row: (
            UNIT_ORDER_INDEX[row["unit_type"]],
            row["color_name"].casefold(),
            row["rebrickable_color_id"],
            row["element_id"],
        )
    )
    return palette_rows, element_rows, excluded_count


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)


def write_csv_v2(path: Path, rows: list[dict[str, str]], fieldnames: tuple[str, ...]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(rows)


def git_commit() -> str:
    git_dir = PROJECT_ROOT / ".git"
    head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
    if not head.startswith("ref: "):
        return head
    ref = head.removeprefix("ref: ")
    loose_ref = git_dir / ref
    if loose_ref.is_file():
        return loose_ref.read_text(encoding="utf-8").strip()
    packed_refs = git_dir / "packed-refs"
    if packed_refs.is_file():
        for line in packed_refs.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith(("#", "^")):
                commit, packed_ref = line.split(" ", 1)
                if packed_ref == ref:
                    return commit
    raise ExportError(f"Could not resolve Git commit for {ref}.")


def source_document_name(source_path: Path) -> str:
    try:
        return str(source_path.relative_to(PROJECT_ROOT))
    except ValueError:
        return source_path.name


def build_manifest(
    source_path: Path,
    report: dict[str, Any],
    rows: list[dict[str, str]],
    provider_ids: list[dict[str, Any]],
    csv_path: Path,
    exported_at: str,
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "dataset": "mosaic-unit-palettes",
        "exported_at": exported_at,
        "provider_fetched_at": require(report, "fetched_at"),
        "provider_locale": "en-us",
        "source_repository": "lego-apis",
        "source_commit": git_commit(),
        "source_document": source_document_name(source_path),
        "source_sha256": sha256_path(source_path),
        "source_row_count": len(source_rows(report)),
        "exported_row_count": len(rows),
        "availability_policy": "exact AVAILABLE rows only",
        "finish_policy_version": 1,
        "ordering_policy_version": 1,
        "unit_order": list(UNIT_ORDER),
        "provider_ids": provider_ids,
        "files": {
            CSV_NAME: {
                "sha256": sha256_path(csv_path),
                "rows": len(rows),
            }
        },
    }


def build_manifest_v2(
    source_path: Path,
    report: dict[str, Any],
    palette_rows: list[dict[str, str]],
    element_rows: list[dict[str, str]],
    excluded_count: int,
    palette_csv_path: Path,
    elements_csv_path: Path,
    exported_at: str,
) -> dict[str, Any]:
    return {
        "schema_version": 2,
        "dataset": "mosaic-unit-palettes",
        "exported_at": exported_at,
        "provider_fetched_at": require(report, "fetched_at"),
        "provider_locale": "en-us",
        "source_repository": "lego-apis",
        "source_commit": git_commit(),
        "source_document": source_document_name(source_path),
        "source_sha256": sha256_path(source_path),
        "source_row_count": len(source_rows(report)),
        "excluded_row_count": excluded_count,
        "exported_palette_row_count": len(palette_rows),
        "exported_element_row_count": len(element_rows),
        "availability_policy": (
            "buyable rows only (pab_available and availability==AVAILABLE); "
            "element detail in companion table"
        ),
        "availability_policy_version": 1,
        "finish_policy_version": 1,
        "ordering_policy_version": 2,
        "unit_order": list(UNIT_ORDER),
        "files": {
            CSV_NAME: {
                "sha256": sha256_path(palette_csv_path),
                "rows": len(palette_rows),
            },
            ELEMENTS_CSV_NAME: {
                "sha256": sha256_path(elements_csv_path),
                "rows": len(element_rows),
            },
        },
    }


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def verify_bundle(bundle_dir: Path) -> None:
    manifest_path = bundle_dir / MANIFEST_NAME
    csv_path = bundle_dir / CSV_NAME
    if not manifest_path.is_file() or not csv_path.is_file():
        raise ExportError(f"Bundle must contain {CSV_NAME} and {MANIFEST_NAME}.")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise ExportError("Unsupported manifest schema version.")
    file_record = (manifest.get("files") or {}).get(CSV_NAME)
    if not isinstance(file_record, dict):
        raise ExportError(f"Manifest is missing the {CSV_NAME} file record.")
    if sha256_path(csv_path) != file_record.get("sha256"):
        raise ExportError(f"Checksum mismatch for {CSV_NAME}.")

    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != CSV_FIELDS:
            raise ExportError("Exported CSV fields do not match schema version 1.")
        rows = list(reader)
    if len(rows) != file_record.get("rows") or len(rows) != manifest.get("exported_row_count"):
        raise ExportError("Exported CSV row count does not match the manifest.")
    if len(manifest.get("provider_ids") or []) != len(rows):
        raise ExportError("Provider ID provenance count does not match exported rows.")


def verify_bundle_v2(bundle_dir: Path) -> None:
    manifest_path = bundle_dir / MANIFEST_NAME
    palette_csv_path = bundle_dir / CSV_NAME
    elements_csv_path = bundle_dir / ELEMENTS_CSV_NAME
    if (
        not manifest_path.is_file()
        or not palette_csv_path.is_file()
        or not elements_csv_path.is_file()
    ):
        raise ExportError(
            f"Bundle must contain {CSV_NAME}, {ELEMENTS_CSV_NAME}, and {MANIFEST_NAME}."
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 2:
        raise ExportError("Unsupported manifest schema version.")

    file_records = manifest.get("files") or {}
    for filename, path in (
        (CSV_NAME, palette_csv_path),
        (ELEMENTS_CSV_NAME, elements_csv_path),
    ):
        file_record = file_records.get(filename)
        if not isinstance(file_record, dict):
            raise ExportError(f"Manifest is missing the {filename} file record.")
        if sha256_path(path) != file_record.get("sha256"):
            raise ExportError(f"Checksum mismatch for {filename}.")

    with palette_csv_path.open(newline="", encoding="utf-8") as handle:
        palette_reader = csv.DictReader(handle)
        if tuple(palette_reader.fieldnames or ()) != CSV_FIELDS_V2:
            raise ExportError("Exported palette CSV fields do not match schema version 2.")
        palette_rows = list(palette_reader)
    with elements_csv_path.open(newline="", encoding="utf-8") as handle:
        elements_reader = csv.DictReader(handle)
        if tuple(elements_reader.fieldnames or ()) != ELEMENTS_FIELDS:
            raise ExportError("Exported elements CSV fields do not match schema version 2.")
        element_rows = list(elements_reader)

    palette_record = file_records[CSV_NAME]
    elements_record = file_records[ELEMENTS_CSV_NAME]
    if len(palette_rows) != palette_record.get("rows") or len(palette_rows) != manifest.get(
        "exported_palette_row_count"
    ):
        raise ExportError("Exported palette row count does not match the manifest.")
    if len(element_rows) != elements_record.get("rows") or len(element_rows) != manifest.get(
        "exported_element_row_count"
    ):
        raise ExportError("Exported element row count does not match the manifest.")

    palette_keys = [(row["unit_type"], row["rebrickable_color_id"]) for row in palette_rows]
    if len(set(palette_keys)) != len(palette_keys):
        raise ExportError("Duplicate v2 palette element-join key.")
    best_counts = {key: 0 for key in palette_keys}
    for row in element_rows:
        key = (row["unit_type"], row["rebrickable_color_id"])
        if key not in best_counts:
            raise ExportError(f"Element row has no matching palette row for {key!r}.")
        if row["is_best"] == "true":
            best_counts[key] += 1
    invalid_best = [key for key, count in best_counts.items() if count != 1]
    if invalid_best:
        raise ExportError(
            f"Each v2 palette color must have exactly one best element: {invalid_best!r}."
        )

    # Extra sibling files are allowed because consumer bundles live beside unrelated data.


def verify_bundle_by_schema(bundle_dir: Path) -> None:
    manifest_path = bundle_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        raise ExportError(f"Bundle must contain {MANIFEST_NAME}.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    schema_version = manifest.get("schema_version")
    if schema_version == 1:
        verify_bundle(bundle_dir)
    elif schema_version == 2:
        verify_bundle_v2(bundle_dir)
    else:
        raise ExportError("Unsupported manifest schema version.")


def read_v2_bundle_rows(bundle_dir: Path) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    verify_bundle_v2(bundle_dir)
    with (bundle_dir / CSV_NAME).open(newline="", encoding="utf-8") as handle:
        palette_rows = list(csv.DictReader(handle))
    with (bundle_dir / ELEMENTS_CSV_NAME).open(newline="", encoding="utf-8") as handle:
        element_rows = list(csv.DictReader(handle))
    return palette_rows, element_rows


def build_diff_summary(new_bundle_dir: Path, old_bundle_dir: Path) -> dict[str, Any]:
    new_palettes, new_elements = read_v2_bundle_rows(new_bundle_dir)
    old_palettes, old_elements = read_v2_bundle_rows(old_bundle_dir)

    def palette_key(row: dict[str, str]) -> tuple[str, str]:
        return row["unit_type"], row["color_name"]

    def element_key(row: dict[str, str]) -> tuple[str, int, str]:
        return (
            row["unit_type"],
            int(row["rebrickable_color_id"]),
            row["element_id"],
        )

    def palette_sort(key: tuple[str, str]) -> tuple[int, str]:
        return UNIT_ORDER_INDEX[key[0]], key[1].casefold()

    def element_sort(key: tuple[str, int, str]) -> tuple[int, int, str]:
        return UNIT_ORDER_INDEX[key[0]], key[1], key[2]

    new_palette_by_key = {palette_key(row): row for row in new_palettes}
    old_palette_by_key = {palette_key(row): row for row in old_palettes}
    new_element_keys = {element_key(row) for row in new_elements}
    old_element_keys = {element_key(row) for row in old_elements}

    added_palette_keys = sorted(
        new_palette_by_key.keys() - old_palette_by_key.keys(), key=palette_sort
    )
    removed_palette_keys = sorted(
        old_palette_by_key.keys() - new_palette_by_key.keys(), key=palette_sort
    )
    shared_palette_keys = sorted(
        new_palette_by_key.keys() & old_palette_by_key.keys(), key=palette_sort
    )

    reclassified = []
    price_changed = []
    for key in shared_palette_keys:
        new_row = new_palette_by_key[key]
        old_row = old_palette_by_key[key]
        if new_row["finish"] != old_row["finish"]:
            reclassified.append(
                {
                    "key": list(key),
                    "before": old_row["finish"],
                    "after": new_row["finish"],
                }
            )
        old_price = {
            "price_cents": int(old_row["price_cents"]),
            "currency": old_row["currency"],
        }
        new_price = {
            "price_cents": int(new_row["price_cents"]),
            "currency": new_row["currency"],
        }
        if new_price != old_price:
            price_changed.append({"key": list(key), "before": old_price, "after": new_price})

    return {
        "added": {
            "palettes": [list(key) for key in added_palette_keys],
            "elements": [
                list(key) for key in sorted(new_element_keys - old_element_keys, key=element_sort)
            ],
        },
        "removed": {
            "palettes": [list(key) for key in removed_palette_keys],
            "elements": [
                list(key) for key in sorted(old_element_keys - new_element_keys, key=element_sort)
            ],
        },
        "reclassified": reclassified,
        "price_changed": price_changed,
    }


def export_snapshot_v2(source_path: Path, output_dir: Path, exported_at: str | None = None) -> None:
    report = json.loads(source_path.read_text(encoding="utf-8"))
    palette_rows, element_rows, excluded_count = export_rows_v2(report)
    output_dir.mkdir(parents=True, exist_ok=True)
    palette_csv_path = output_dir / CSV_NAME
    elements_csv_path = output_dir / ELEMENTS_CSV_NAME
    manifest_path = output_dir / MANIFEST_NAME
    write_csv_v2(palette_csv_path, palette_rows, CSV_FIELDS_V2)
    write_csv_v2(elements_csv_path, element_rows, ELEMENTS_FIELDS)
    manifest = build_manifest_v2(
        source_path,
        report,
        palette_rows,
        element_rows,
        excluded_count,
        palette_csv_path,
        elements_csv_path,
        exported_at or datetime.now(UTC).isoformat(),
    )
    write_manifest(manifest_path, manifest)
    verify_bundle_v2(output_dir)


def export_snapshot(
    source_path: Path,
    output_dir: Path,
    exported_at: str | None = None,
    schema_version: int = 1,
) -> None:
    if schema_version == 2:
        export_snapshot_v2(source_path, output_dir, exported_at)
        return
    if schema_version != 1:
        raise ExportError(f"Unsupported schema version {schema_version!r}.")

    report = json.loads(source_path.read_text(encoding="utf-8"))
    rows, provider_ids = export_rows(report)
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / CSV_NAME
    manifest_path = output_dir / MANIFEST_NAME
    write_csv(csv_path, rows)
    manifest = build_manifest(
        source_path,
        report,
        rows,
        provider_ids,
        csv_path,
        exported_at or datetime.now(UTC).isoformat(),
    )
    write_manifest(manifest_path, manifest)
    verify_bundle(output_dir)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export or verify the versioned Mosaic Studio dataset snapshot."
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--schema-version", type=int, choices=(1, 2), default=1)
    parser.add_argument("--exported-at")
    parser.add_argument("--verify", type=Path, metavar="BUNDLE")
    parser.add_argument("--diff-against", type=Path, metavar="BUNDLE")
    args = parser.parse_args()
    if args.diff_against is not None and args.schema_version != 2:
        parser.error("--diff-against requires --schema-version 2.")
    if args.exported_at is not None:
        try:
            parsed_exported_at = datetime.fromisoformat(args.exported_at)
        except ValueError:
            parser.error("--exported-at must be an ISO-8601 timestamp with timezone.")
        if parsed_exported_at.utcoffset() is None:
            parser.error("--exported-at must be an ISO-8601 timestamp with timezone.")
    try:
        if args.verify:
            verify_bundle_by_schema(args.verify)
            print(f"Verified Mosaic Studio dataset bundle: {args.verify}")
        else:
            output_dir = args.output_dir or (
                DEFAULT_OUTPUT_DIR_V2 if args.schema_version == 2 else DEFAULT_OUTPUT_DIR
            )
            export_snapshot(
                args.source.resolve(),
                output_dir.resolve(),
                exported_at=args.exported_at,
                schema_version=args.schema_version,
            )
            if args.diff_against is not None:
                diff_summary = build_diff_summary(output_dir.resolve(), args.diff_against.resolve())
                (output_dir / DIFF_SUMMARY_NAME).write_text(
                    json.dumps(diff_summary, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )
            print(f"Exported Mosaic Studio dataset bundle: {output_dir}")
    except (ExportError, FileNotFoundError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
