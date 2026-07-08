from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "rebrickable-colors"
SYNTHETIC_COLORS = FIXTURE_DIR / "synthetic_colors.json"
EXPECTED_CROSSWALK = FIXTURE_DIR / "expected_color_id_crosswalk.csv"


def load_module(module_name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise AssertionError(f"Could not load module at {path}.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


exporter = load_module(
    "export_color_crosswalk_under_test",
    PROJECT_ROOT / "scripts" / "export_color_crosswalk.py",
)

sys.path.insert(0, str(PROJECT_ROOT / "providers" / "rebrickable"))
fetch_colors = load_module(
    "fetch_colors_under_test",
    PROJECT_ROOT / "providers" / "rebrickable" / "fetch_colors.py",
)
sys.path.pop(0)

EXPORT_CROSSWALK = exporter.__dict__["export_crosswalk"]
BUILD_CROSSWALK_ROWS = exporter.__dict__["build_crosswalk_rows"]
EXPORT_ERROR = exporter.__dict__["ExportError"]
PROJECT_COLORS = fetch_colors.__dict__["project_colors"]


def read_fixture_payload() -> dict:
    return json.loads(SYNTHETIC_COLORS.read_text(encoding="utf-8"))


def test_export_crosswalk_matches_golden(tmp_path: Path) -> None:
    output_path = tmp_path / "color_id_crosswalk.csv"

    row_count = EXPORT_CROSSWALK(SYNTHETIC_COLORS, output_path)

    assert row_count == 6
    assert output_path.read_bytes() == EXPECTED_CROSSWALK.read_bytes()


def test_export_crosswalk_is_deterministic(tmp_path: Path) -> None:
    first_path = tmp_path / "first.csv"
    second_path = tmp_path / "second.csv"
    shuffled_source = tmp_path / "shuffled.json"
    payload = read_fixture_payload()
    shuffled = copy.deepcopy(payload)
    shuffled["colors"] = list(reversed(shuffled["colors"]))
    shuffled_source.write_text(json.dumps(shuffled, indent=2, sort_keys=True), encoding="utf-8")

    EXPORT_CROSSWALK(SYNTHETIC_COLORS, first_path)
    EXPORT_CROSSWALK(shuffled_source, second_path)

    assert first_path.read_bytes() == second_path.read_bytes()


def test_export_crosswalk_fails_on_malformed_rgb() -> None:
    payload = read_fixture_payload()
    payload["colors"][0]["rgb"] = "not-hex"

    with pytest.raises(EXPORT_ERROR, match="Invalid RGB"):
        BUILD_CROSSWALK_ROWS(payload)


def test_export_crosswalk_fails_on_non_integer_ext_id() -> None:
    payload = read_fixture_payload()
    payload["colors"][0]["external_ids"]["BrickLink"]["ext_ids"] = ["oops"]

    with pytest.raises(EXPORT_ERROR, match="BrickLink color id"):
        BUILD_CROSSWALK_ROWS(payload)


def test_export_crosswalk_fails_on_conflicting_duplicate_pair() -> None:
    payload = {
        "colors": [
            {
                "id": 1,
                "name": "First Name",
                "rgb": "000001",
                "is_trans": False,
                "external_ids": {"BrickLink": {"ext_ids": [9], "ext_descrs": [["Shared"]]}},
            },
            {
                "id": 1,
                "name": "Second Name",
                "rgb": "000001",
                "is_trans": False,
                "external_ids": {"BrickLink": {"ext_ids": [9], "ext_descrs": [["Shared"]]}},
            },
        ]
    }

    with pytest.raises(EXPORT_ERROR, match="Conflicting duplicate"):
        BUILD_CROSSWALK_ROWS(payload)


def test_fetch_colors_projection_keeps_contract_fields_only() -> None:
    raw_payload = {
        "count": 1,
        "next": None,
        "results": [
            {
                "id": 7,
                "name": "Synthetic Blue",
                "rgb": "0000ff",
                "is_trans": False,
                "external_ids": {"BrickLink": {"ext_ids": [3], "ext_descrs": [["Blue"]]}},
                "extra_provider_field": "ignored",
            }
        ],
    }

    projected = PROJECT_COLORS(
        raw_payload,
        fetched_at="2026-07-07T00:00:00Z",
    )

    assert projected == {
        "fetched_at": "2026-07-07T00:00:00Z",
        "colors": [
            {
                "id": 7,
                "name": "Synthetic Blue",
                "rgb": "0000ff",
                "is_trans": False,
                "external_ids": {"BrickLink": {"ext_ids": [3], "ext_descrs": [["Blue"]]}},
            }
        ],
    }
