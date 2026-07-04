from __future__ import annotations

import copy
import csv
import importlib.util
import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "export_mosaic_snapshot.py"
FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "unit-color-availability-v2"
SOURCE_PATH = FIXTURE_DIR / "synthetic_report_v2.json"
GOLDEN_PALETTES = FIXTURE_DIR / "expected_unit_palettes.csv"
GOLDEN_ELEMENTS = FIXTURE_DIR / "expected_unit_color_elements.csv"
V1_FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "unit-color-availability"
PINNED_EXPORTED_AT = "2026-07-04T12:00:00+00:00"


def load_exporter():
    spec = importlib.util.spec_from_file_location("export_snapshot_v2", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def exporter():
    return load_exporter()


@pytest.fixture
def report() -> dict:
    return json.loads(SOURCE_PATH.read_text(encoding="utf-8"))


def export_v2(exporter, tmp_path: Path, name: str) -> Path:
    bundle = tmp_path / name
    exporter.export_snapshot(SOURCE_PATH, bundle, PINNED_EXPORTED_AT, schema_version=2)
    return bundle


def read_manifest(exporter, bundle: Path) -> dict:
    return json.loads((bundle / exporter.MANIFEST_NAME).read_text(encoding="utf-8"))


def write_manifest(exporter, bundle: Path, manifest: dict) -> None:
    (bundle / exporter.MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def rewrite_csv(exporter, bundle: Path, filename: str, rows: list[dict[str, str]]) -> None:
    fields = exporter.CSV_FIELDS_V2 if filename == exporter.CSV_NAME else exporter.ELEMENTS_FIELDS
    exporter.write_csv_v2(bundle / filename, rows, fields)
    manifest = read_manifest(exporter, bundle)
    manifest["files"][filename]["sha256"] = exporter.sha256_path(bundle / filename)
    manifest["files"][filename]["rows"] = len(rows)
    count_field = (
        "exported_palette_row_count"
        if filename == exporter.CSV_NAME
        else "exported_element_row_count"
    )
    manifest[count_field] = len(rows)
    write_manifest(exporter, bundle, manifest)


def test_v2_export_matches_both_golden_csvs_and_manifest_contract(exporter, tmp_path: Path) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")

    assert (bundle / exporter.CSV_NAME).read_bytes() == GOLDEN_PALETTES.read_bytes()
    assert (bundle / exporter.ELEMENTS_CSV_NAME).read_bytes() == GOLDEN_ELEMENTS.read_bytes()
    manifest = read_manifest(exporter, bundle)
    assert manifest["exported_at"] == PINNED_EXPORTED_AT
    assert manifest["schema_version"] == 2
    assert manifest["source_row_count"] == 5
    assert manifest["excluded_row_count"] == 1
    assert manifest["exported_palette_row_count"] == 4
    assert manifest["exported_element_row_count"] == 5
    assert set(manifest["files"]) == {exporter.CSV_NAME, exporter.ELEMENTS_CSV_NAME}


def test_v2_builders_exclude_non_buyable_and_apply_ordering(exporter, report: dict) -> None:
    palettes, elements, excluded = exporter.export_rows_v2(report)

    assert excluded == 1
    assert [row["color_name"] for row in palettes] == [
        "Black",
        "Silver Metallic",
        "Transparent",
        "Bright Red",
    ]
    assert [(row["color_name"], row["element_id"]) for row in elements] == [
        ("Black", "9000001"),
        ("Silver Metallic", "9000801"),
        ("Transparent", "9000411"),
        ("Transparent", "9000412"),
        ("Bright Red", "9000401"),
    ]
    assert all(row["element_id"] != "9000413" for row in elements)
    transparent = [row for row in elements if row["color_name"] == "Transparent"]
    assert sum(row["is_best"] == "true" for row in transparent) == 1
    assert next(row for row in palettes if row["color_name"] == "Black")["rebrickable_name"] == ""
    assert next(row for row in palettes if row["color_name"] == "Black")["price_cents"] == "5"


@pytest.mark.parametrize("price", ["$0.001", "not-a-price"])
def test_v2_price_parsing_fails_closed(exporter, report: dict, price: str) -> None:
    report["rows"][0]["price"] = price

    with pytest.raises(exporter.ExportError, match="exact minor units"):
        exporter.export_rows_v2(report)


def test_v2_rejects_duplicate_key(exporter, report: dict) -> None:
    report["rows"].append(copy.deepcopy(report["rows"][0]))

    with pytest.raises(exporter.ExportError, match="Duplicate consumer key"):
        exporter.export_rows_v2(report)


def test_v2_rejects_unsupported_buyable_unit(exporter, report: dict) -> None:
    report["rows"][0]["unit_type"] = "invented_unit"

    with pytest.raises(exporter.ExportError, match="Unsupported unit type"):
        exporter.export_rows_v2(report)


def test_v2_rejects_unknown_finish(exporter, report: dict) -> None:
    report["rows"][0]["rebrickable_color_name"] = "Invented Finish"

    with pytest.raises(exporter.ExportError, match="Unknown finish"):
        exporter.export_rows_v2(report)


@pytest.mark.parametrize("filename", ["unit_palettes.csv", "unit_color_elements.csv"])
def test_verify_v2_rejects_each_checksum_tamper(exporter, tmp_path: Path, filename: str) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")
    with (bundle / filename).open("ab") as handle:
        handle.write(b"tamper")

    with pytest.raises(exporter.ExportError, match="Checksum mismatch"):
        exporter.verify_bundle_v2(bundle)


@pytest.mark.parametrize(
    "filename", ["unit_palettes.csv", "unit_color_elements.csv", "manifest.json"]
)
def test_verify_v2_rejects_missing_file(exporter, tmp_path: Path, filename: str) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")
    (bundle / filename).unlink()

    with pytest.raises(exporter.ExportError, match="Bundle must contain"):
        exporter.verify_bundle_v2(bundle)


def test_verify_v2_rejects_count_mismatch(exporter, tmp_path: Path) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    manifest["exported_element_row_count"] += 1
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="row count does not match"):
        exporter.verify_bundle_v2(bundle)


def test_verify_v2_rejects_dangling_element_reference(exporter, tmp_path: Path) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")
    rows = read_csv(bundle / exporter.ELEMENTS_CSV_NAME)
    rows[0]["rebrickable_color_id"] = "999"
    rewrite_csv(exporter, bundle, exporter.ELEMENTS_CSV_NAME, rows)

    with pytest.raises(exporter.ExportError, match="no matching palette"):
        exporter.verify_bundle_v2(bundle)


@pytest.mark.parametrize("best_value", ["false", "true"])
def test_verify_v2_rejects_zero_or_multiple_best(exporter, tmp_path: Path, best_value: str) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")
    rows = read_csv(bundle / exporter.ELEMENTS_CSV_NAME)
    transparent = [row for row in rows if row["color_name"] == "Transparent"]
    for row in transparent:
        row["is_best"] = best_value
    rewrite_csv(exporter, bundle, exporter.ELEMENTS_CSV_NAME, rows)

    with pytest.raises(exporter.ExportError, match="exactly one best element"):
        exporter.verify_bundle_v2(bundle)


def test_verify_v2_rejects_unsupported_schema(exporter, tmp_path: Path) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    manifest["schema_version"] = 3
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="Unsupported manifest schema version"):
        exporter.verify_bundle_v2(bundle)


def test_diff_summary_exact_shape_and_sorting(exporter, tmp_path: Path) -> None:
    old = export_v2(exporter, tmp_path, "old")
    new = export_v2(exporter, tmp_path, "new")

    old_palettes = read_csv(old / exporter.CSV_NAME)
    old_elements = read_csv(old / exporter.ELEMENTS_CSV_NAME)
    new_palettes = read_csv(new / exporter.CSV_NAME)
    new_elements = read_csv(new / exporter.ELEMENTS_CSV_NAME)

    old_palettes = [row for row in old_palettes if row["color_name"] != "Bright Red"]
    old_elements = [row for row in old_elements if row["color_name"] != "Bright Red"]
    removed_palette = copy.deepcopy(new_palettes[-1])
    removed_palette["color_name"] = "White"
    removed_palette["rebrickable_name"] = ""
    removed_palette["rebrickable_color_id"] = "15"
    removed_palette["rgb"] = "FFFFFF"
    old_palettes.append(removed_palette)
    removed_element = copy.deepcopy(new_elements[-1])
    removed_element["color_name"] = "White"
    removed_element["rebrickable_color_id"] = "15"
    removed_element["element_id"] = "9000151"
    old_elements.append(removed_element)
    old_transparent = next(row for row in old_palettes if row["color_name"] == "Transparent")
    old_transparent["finish"] = "opaque"
    old_black = next(row for row in old_palettes if row["color_name"] == "Black")
    old_black["price_cents"] = "4"
    old_black["currency"] = "CAD"
    old_elements = [
        row
        for row in old_elements
        if not (row["color_name"] == "Transparent" and row["element_id"] == "9000411")
    ]
    extra_new_element = copy.deepcopy(new_elements[0])
    extra_new_element["element_id"] = "9000002"
    extra_new_element["is_best"] = "false"
    new_elements.append(extra_new_element)

    rewrite_csv(exporter, old, exporter.CSV_NAME, old_palettes)
    rewrite_csv(exporter, old, exporter.ELEMENTS_CSV_NAME, old_elements)
    rewrite_csv(exporter, new, exporter.ELEMENTS_CSV_NAME, new_elements)

    assert exporter.build_diff_summary(new, old) == {
        "added": {
            "palettes": [["square_tile_1x1", "Bright Red"]],
            "elements": [
                ["round_plate_1x1", 0, "9000002"],
                ["round_plate_1x1", 41, "9000411"],
                ["square_tile_1x1", 4, "9000401"],
            ],
        },
        "removed": {
            "palettes": [["square_tile_1x1", "White"]],
            "elements": [["square_tile_1x1", 15, "9000151"]],
        },
        "reclassified": [
            {
                "key": ["round_plate_1x1", "Transparent"],
                "before": "opaque",
                "after": "transparent",
            }
        ],
        "price_changed": [
            {
                "key": ["round_plate_1x1", "Black"],
                "before": {"price_cents": 4, "currency": "CAD"},
                "after": {"price_cents": 5, "currency": "USD"},
            }
        ],
    }


def test_diff_summary_identical_bundles_has_empty_buckets(exporter, tmp_path: Path) -> None:
    bundle = export_v2(exporter, tmp_path, "bundle")

    assert exporter.build_diff_summary(bundle, bundle) == {
        "added": {"palettes": [], "elements": []},
        "removed": {"palettes": [], "elements": []},
        "reclassified": [],
        "price_changed": [],
    }


def test_v1_schema_dispatch_remains_byte_identical(exporter, tmp_path: Path) -> None:
    source = V1_FIXTURE_DIR / "synthetic_report_v1.json"
    bundle = tmp_path / "v1"
    exporter.export_snapshot(source, bundle, PINNED_EXPORTED_AT, schema_version=1)

    assert (bundle / exporter.CSV_NAME).read_bytes() == (
        V1_FIXTURE_DIR / "expected_unit_palettes.csv"
    ).read_bytes()
    manifest = read_manifest(exporter, bundle)
    assert manifest["schema_version"] == 1
    assert manifest["exported_at"] == PINNED_EXPORTED_AT
    assert manifest["files"][exporter.CSV_NAME]["sha256"] == exporter.sha256_path(
        bundle / exporter.CSV_NAME
    )
