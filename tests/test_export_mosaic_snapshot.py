from __future__ import annotations

import csv
import importlib.util
import json
from copy import deepcopy
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "export_mosaic_snapshot.py"


def load_exporter():
    spec = importlib.util.spec_from_file_location("export_mosaic_snapshot", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def exporter():
    return load_exporter()


@pytest.fixture
def report() -> dict:
    return {
        "document_type": "unit_color_availability",
        "fetched_at": "2026-06-24T04:28:14+00:00",
        "rows": [
            {
                "unit_type": "round_plate_1x1",
                "unit_label": "1x1 round plate",
                "part_name": "Plate Round 1 x 1",
                "rebrickable_color_id": 0,
                "rebrickable_color_name": "Black",
                "lego_color_name": "Black",
                "element_id": "614126",
                "element_ids": ["614126"],
                "available_element_ids": ["614126"],
                "design_id": "6141",
                "availability": "AVAILABLE",
                "pab_available": True,
                "price": "$0.05",
                "currency": "USD",
                "color_hex": "#000001",
                "source_part_nums": ["6141"],
            },
            {
                "unit_type": "round_plate_1x1",
                "unit_label": "1x1 round plate",
                "part_name": "Plate Round 1 x 1",
                "rebrickable_color_id": 41,
                "rebrickable_color_name": "Trans-Clear",
                "lego_color_name": "Transparent",
                "element_id": "624021",
                "element_ids": ["624021"],
                "available_element_ids": ["624021"],
                "design_id": "6141",
                "availability": "AVAILABLE",
                "pab_available": True,
                "price": "$0.05",
                "currency": "USD",
                "color_hex": "#EEEEEE",
                "source_part_nums": ["6141"],
            },
        ],
    }


def write_report(path: Path, report: dict) -> None:
    path.write_text(json.dumps(report), encoding="utf-8")


def normalized_manifest(path: Path) -> dict:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest.pop("exported_at")
    return manifest


def test_export_is_deterministic_modulo_timestamp(exporter, report: dict, tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    write_report(source, report)
    first = tmp_path / "first"
    second = tmp_path / "second"

    exporter.export_snapshot(source, first, "2026-06-30T10:00:00+00:00")
    exporter.export_snapshot(source, second, "2026-06-30T11:00:00+00:00")

    assert (first / exporter.CSV_NAME).read_bytes() == (second / exporter.CSV_NAME).read_bytes()
    assert normalized_manifest(first / exporter.MANIFEST_NAME) == normalized_manifest(
        second / exporter.MANIFEST_NAME
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("lego_color_name", ""),
        ("element_id", None),
        ("source_part_nums", []),
        ("color_hex", ""),
    ],
)
def test_export_rejects_missing_required_fields(
    exporter, report: dict, tmp_path: Path, field: str, value: object
) -> None:
    report["rows"][0][field] = value
    source = tmp_path / "source.json"
    write_report(source, report)

    with pytest.raises(exporter.ExportError, match="missing required field"):
        exporter.export_snapshot(source, tmp_path / "out")


def test_export_rejects_invalid_rgb(exporter, report: dict, tmp_path: Path) -> None:
    report["rows"][0]["color_hex"] = "#XYZ"
    source = tmp_path / "source.json"
    write_report(source, report)

    with pytest.raises(exporter.ExportError, match="Invalid RGB"):
        exporter.export_snapshot(source, tmp_path / "out")


def test_export_rejects_duplicate_consumer_key(exporter, report: dict) -> None:
    report["rows"].append(deepcopy(report["rows"][0]))

    with pytest.raises(exporter.ExportError, match="Duplicate consumer key"):
        exporter.export_rows(report)


def test_export_rejects_unknown_finish(exporter, report: dict) -> None:
    report["rows"][0]["rebrickable_color_name"] = "Chrome Maybe"

    with pytest.raises(exporter.ExportError, match="Unknown finish"):
        exporter.export_rows(report)


def test_export_rejects_unsupported_source_schema(exporter, report: dict) -> None:
    report["document_type"] = "something_else"

    with pytest.raises(exporter.ExportError, match="Unsupported source document type"):
        exporter.export_rows(report)


def test_verify_rejects_checksum_mismatch(exporter, report: dict, tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    write_report(source, report)
    output = tmp_path / "out"
    exporter.export_snapshot(source, output)
    with (output / exporter.CSV_NAME).open("a", encoding="utf-8") as handle:
        handle.write("tampered\n")

    with pytest.raises(exporter.ExportError, match="Checksum mismatch"):
        exporter.verify_bundle(output)


def test_finish_policy_matches_expected_categories(exporter) -> None:
    assert exporter.classify_finish("Trans-Clear") == "transparent"
    assert exporter.classify_finish("Opal Trans-Purple") == "transparent"
    assert exporter.classify_finish("Metallic Gold") == "special"
    assert exporter.classify_finish("Pearl Titanium") == "special"
    assert exporter.classify_finish("Glow in Dark White") == "special"
    assert exporter.classify_finish("Flat Silver") == "special"
    assert exporter.classify_finish("Black") == "opaque"


def test_csv_schema_and_order(exporter, report: dict, tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    write_report(source, report)
    output = tmp_path / "out"
    exporter.export_snapshot(source, output)

    with (output / exporter.CSV_NAME).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    assert tuple(reader.fieldnames or ()) == exporter.CSV_FIELDS
    assert [row["color_name"] for row in rows] == ["Black", "Transparent"]
    assert rows[0]["notes"].endswith("price=$0.05 USD")
    assert b"\r\n" in (output / exporter.CSV_NAME).read_bytes()


def test_cli_exported_at_requires_timezone_and_is_preserved(
    exporter, report: dict, tmp_path: Path, monkeypatch
) -> None:
    source = tmp_path / "source.json"
    write_report(source, report)
    output = tmp_path / "out"
    pinned = "2026-07-03T00:00:00+00:00"
    monkeypatch.setattr(
        "sys.argv",
        [
            "export",
            "--source",
            str(source),
            "--output-dir",
            str(output),
            "--exported-at",
            pinned,
        ],
    )

    assert exporter.main() == 0
    manifest = json.loads((output / exporter.MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["exported_at"] == pinned

    monkeypatch.setattr(
        "sys.argv",
        [
            "export",
            "--source",
            str(source),
            "--output-dir",
            str(output),
            "--exported-at",
            "2026-07-03T00:00:00",
        ],
    )
    with pytest.raises(SystemExit) as exc_info:
        exporter.main()
    assert exc_info.value.code == 2
