from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "export_mosaic_snapshot.py"
FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "unit-color-availability"
SOURCE_PATH = FIXTURE_DIR / "synthetic_report_v1.json"
GOLDEN_CSV_PATH = FIXTURE_DIR / "expected_unit_palettes.csv"
PINNED_EXPORTED_AT = "2026-07-03T00:00:00+00:00"


def load_exporter():
    spec = importlib.util.spec_from_file_location("export_snapshot_fixture", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def exporter():
    return load_exporter()


def export_bundle(exporter, tmp_path: Path, name: str, exported_at: str = PINNED_EXPORTED_AT):
    output = tmp_path / name
    exporter.export_snapshot(SOURCE_PATH, output, exported_at)
    return output


def read_manifest(exporter, bundle: Path) -> dict:
    return json.loads((bundle / exporter.MANIFEST_NAME).read_text(encoding="utf-8"))


def write_manifest(exporter, bundle: Path, manifest: dict) -> None:
    (bundle / exporter.MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def test_fixture_export_matches_golden_csv(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")

    assert (bundle / exporter.CSV_NAME).read_bytes() == GOLDEN_CSV_PATH.read_bytes()


def test_double_export_with_pinned_timestamp_is_byte_identical(exporter, tmp_path: Path) -> None:
    first = export_bundle(exporter, tmp_path, "first")
    second = export_bundle(exporter, tmp_path, "second")

    assert (first / exporter.CSV_NAME).read_bytes() == (second / exporter.CSV_NAME).read_bytes()
    assert (first / exporter.MANIFEST_NAME).read_bytes() == (
        second / exporter.MANIFEST_NAME
    ).read_bytes()


def test_different_timestamps_change_only_exported_at(exporter, tmp_path: Path) -> None:
    first = export_bundle(exporter, tmp_path, "first")
    second_timestamp = "2026-07-04T00:00:00+00:00"
    second = export_bundle(exporter, tmp_path, "second", second_timestamp)

    assert (first / exporter.CSV_NAME).read_bytes() == (second / exporter.CSV_NAME).read_bytes()
    first_manifest = read_manifest(exporter, first)
    second_manifest = read_manifest(exporter, second)
    assert first_manifest.pop("exported_at") == PINNED_EXPORTED_AT
    assert second_manifest.pop("exported_at") == second_timestamp
    assert first_manifest == second_manifest


def test_verify_rejects_missing_csv(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    (bundle / exporter.CSV_NAME).unlink()

    with pytest.raises(exporter.ExportError, match="Bundle must contain"):
        exporter.verify_bundle(bundle)


def test_verify_rejects_missing_manifest(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    (bundle / exporter.MANIFEST_NAME).unlink()

    with pytest.raises(exporter.ExportError, match="Bundle must contain"):
        exporter.verify_bundle(bundle)


def test_verify_rejects_missing_files_record(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    del manifest["files"]
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="missing the unit_palettes.csv file record"):
        exporter.verify_bundle(bundle)


def test_verify_rejects_file_record_row_mismatch(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    manifest["files"][exporter.CSV_NAME]["rows"] += 1
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="row count does not match"):
        exporter.verify_bundle(bundle)


def test_verify_rejects_exported_row_count_mismatch(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    manifest["exported_row_count"] += 1
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="row count does not match"):
        exporter.verify_bundle(bundle)


def test_verify_rejects_provider_ids_count_mismatch(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    manifest["provider_ids"].pop()
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="Provider ID provenance count"):
        exporter.verify_bundle(bundle)


def test_verify_rejects_malformed_manifest(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    (bundle / exporter.MANIFEST_NAME).write_text("{not-json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        exporter.verify_bundle(bundle)


def test_verify_rejects_unsupported_schema_version(exporter, tmp_path: Path) -> None:
    bundle = export_bundle(exporter, tmp_path, "bundle")
    manifest = read_manifest(exporter, bundle)
    manifest["schema_version"] = 2
    write_manifest(exporter, bundle, manifest)

    with pytest.raises(exporter.ExportError, match="Unsupported manifest schema version"):
        exporter.verify_bundle(bundle)
