from __future__ import annotations

import csv
import importlib.util
import json
import random
import sys
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PIPELINE_SCRIPT = PROJECT_ROOT / "scripts" / "wanted_list_guardrails.py"
FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "wanted-list-guardrails"

WANTED_LIST = FIXTURE_DIR / "synthetic_wanted_list.xml"
PART_MAPPING = FIXTURE_DIR / "synthetic_part_mapping.json"
CROSSWALK = FIXTURE_DIR / "synthetic_crosswalk.csv"
WATCHED_REPORT = FIXTURE_DIR / "synthetic_watched_elements.json"
EXPECTED_REVIEW = FIXTURE_DIR / "expected_review.csv"
EXPECTED_XML = FIXTURE_DIR / "expected_updated_wanted_list.xml"
POLICY = PROJECT_ROOT / "config" / "wanted-list-policy.json"


def load_pipeline() -> ModuleType:
    spec = importlib.util.spec_from_file_location("wanted_list_guardrails_test", PIPELINE_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["wanted_list_guardrails_test"] = module
    spec.loader.exec_module(module)
    return module


def run_fixture_pipeline(
    module: ModuleType,
    output_dir: Path,
    *,
    part_mapping: Path = PART_MAPPING,
    crosswalk: Path = CROSSWALK,
    watched_report: Path = WATCHED_REPORT,
    policy: Path = POLICY,
) -> dict:
    return module.run_pipeline(
        WANTED_LIST, part_mapping, crosswalk, watched_report, policy, output_dir
    )


def test_golden_outputs_byte_for_byte(tmp_path: Path) -> None:
    module = load_pipeline()
    output_dir = tmp_path / "out"

    run_fixture_pipeline(module, output_dir)

    assert (output_dir / "review.csv").read_bytes() == EXPECTED_REVIEW.read_bytes()
    assert (output_dir / "updated-wanted-list.xml").read_bytes() == EXPECTED_XML.read_bytes()
    assert (output_dir / "mapping-audit.json").exists()
    assert (output_dir / "run-summary.json").exists()


def test_review_csv_uses_crlf_and_trailing_newline() -> None:
    data = EXPECTED_REVIEW.read_bytes()
    assert data.endswith(b"\r\n")
    body = data.replace(b"\r\n", b"")
    assert b"\n" not in body and b"\r" not in body


def test_two_runs_are_byte_identical(tmp_path: Path) -> None:
    module = load_pipeline()
    first = tmp_path / "first"
    second = tmp_path / "second"

    run_fixture_pipeline(module, first)
    run_fixture_pipeline(module, second)

    for name in ("review.csv", "updated-wanted-list.xml", "mapping-audit.json"):
        assert (first / name).read_bytes() == (second / name).read_bytes()


def test_shuffled_inputs_are_byte_identical(tmp_path: Path) -> None:
    module = load_pipeline()

    mapping = json.loads(PART_MAPPING.read_text(encoding="utf-8"))
    random.seed(20260711)
    random.shuffle(mapping["rows"])
    shuffled_mapping = tmp_path / "shuffled_mapping.json"
    shuffled_mapping.write_text(json.dumps(mapping), encoding="utf-8")

    crosswalk_lines = CROSSWALK.read_text(encoding="utf-8").strip().split("\n")
    header, rows = crosswalk_lines[0], crosswalk_lines[1:]
    random.shuffle(rows)
    shuffled_crosswalk = tmp_path / "shuffled_crosswalk.csv"
    shuffled_crosswalk.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")

    baseline = tmp_path / "baseline"
    shuffled = tmp_path / "shuffled"
    run_fixture_pipeline(module, baseline)
    run_fixture_pipeline(
        module, shuffled, part_mapping=shuffled_mapping, crosswalk=shuffled_crosswalk
    )

    for name in ("review.csv", "updated-wanted-list.xml"):
        assert (baseline / name).read_bytes() == (shuffled / name).read_bytes()


def test_source_xml_is_never_written(tmp_path: Path) -> None:
    module = load_pipeline()
    before = WANTED_LIST.read_bytes()

    run_fixture_pipeline(module, tmp_path / "out")

    assert WANTED_LIST.read_bytes() == before


def test_emitted_xml_round_trips_with_row_count_preserved(tmp_path: Path) -> None:
    module = load_pipeline()
    output_dir = tmp_path / "out"
    run_fixture_pipeline(module, output_dir)

    importer = module.load_import_module()
    normalized = importer.normalize_wanted_list(output_dir / "updated-wanted-list.xml")

    source_normalized = importer.normalize_wanted_list(WANTED_LIST)
    assert normalized["summary"]["item_count"] == source_normalized["summary"]["item_count"]


def test_every_input_row_appears_exactly_once(tmp_path: Path) -> None:
    module = load_pipeline()
    output_dir = tmp_path / "out"
    run_fixture_pipeline(module, output_dir)

    review_lines = (output_dir / "review.csv").read_bytes().decode("utf-8").strip().split("\r\n")
    review_item_ids = [line.split(",")[0] for line in review_lines[1:]]
    importer = module.load_import_module()
    source_items = importer.normalize_wanted_list(WANTED_LIST)["items"]

    assert review_item_ids == [item["item_id"] for item in source_items]

    audit = json.loads((output_dir / "mapping-audit.json").read_text(encoding="utf-8"))
    assert [row["row_index"] for row in audit["rows"]] == list(range(len(source_items)))

    summary = json.loads((output_dir / "run-summary.json").read_text(encoding="utf-8"))
    accounting = summary["row_accounting"]
    assert accounting["input_rows"] == len(source_items)
    assert sum(accounting["price_status"].values()) == len(source_items)
    assert sum(accounting["confidence"].values()) == len(source_items)


def test_acceptance_cases_present_in_review() -> None:
    review_lines = EXPECTED_REVIEW.read_bytes().decode("utf-8").strip().split("\r\n")
    header = review_lines[0].split(",")
    by_item = {}
    for line in review_lines[1:]:
        cells = next(iter(csv.reader([line])))
        by_item[cells[0]] = dict(zip(header, cells, strict=True))

    assert by_item["9001"]["change"] == "lower"
    assert by_item["9002"]["change"] == "raise"
    assert by_item["9003"]["change"] == "no_change"
    assert by_item["9004"]["comparison_status"] == "not_buyable"
    assert by_item["9005"]["comparison_status"] == "element_not_in_report"
    assert by_item["9006"]["confidence"] == "ambiguous"
    assert by_item["9007"]["confidence"] == "unmapped"
    assert by_item["9008"]["confidence"] == "assumed"
    assert by_item["8001"]["comparison_status"] == "skipped"
    assert by_item["9009"]["change"] == "set"
    assert by_item["9009"]["current_max_price"] == ""

    for item_id in ("9001", "9002", "9003", "9009"):
        assert by_item[item_id]["min_quantity"] == ""
        assert by_item[item_id]["condition_policy"] == "N"


def test_suggested_rows_in_xml_and_others_unchanged() -> None:
    xml_text = EXPECTED_XML.read_text(encoding="utf-8")
    assert "<MAXPRICE>3.9900</MAXPRICE>" in xml_text
    assert "<MAXPRICE>2.4900</MAXPRICE>" in xml_text
    assert "<MAXPRICE>20.0000</MAXPRICE>" in xml_text
    assert "<REMARKS>keep under budget</REMARKS>" in xml_text
    assert xml_text.count("<ITEM>") == 10


def test_malformed_xml_entity_fails_closed(tmp_path: Path) -> None:
    module = load_pipeline()
    evil = tmp_path / "evil.xml"
    evil.write_text(
        '<?xml version="1.0"?><!DOCTYPE INVENTORY [<!ENTITY x "y">]>'
        "<INVENTORY><ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>&x;</ITEMID></ITEM></INVENTORY>",
        encoding="utf-8",
    )

    with pytest.raises(module.GuardrailsError):
        module.run_pipeline(evil, PART_MAPPING, CROSSWALK, WATCHED_REPORT, POLICY, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "policy_payload",
    [
        {"policy_version": 1, "mode": "unknown_mode", "value": 1, "currency": "USD"},
        {"policy_version": 1, "mode": "minus_percent", "value": 5, "currency": "USD"},
        {"policy_version": "1", "mode": "minus_cents", "value": 1, "currency": "USD"},
        {"policy_version": 1, "mode": "minus_cents", "value": -1, "currency": "USD"},
        {"policy_version": 1, "mode": "minus_cents", "value": 1, "currency": "usd"},
        [],
    ],
)
def test_bad_policy_fails_closed(tmp_path: Path, policy_payload: object) -> None:
    module = load_pipeline()
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(policy_payload), encoding="utf-8")

    with pytest.raises(module.GuardrailsError):
        run_fixture_pipeline(module, tmp_path / "out", policy=policy_path)
    assert not (tmp_path / "out").exists()


def test_duplicate_watched_records_fail_closed(tmp_path: Path) -> None:
    module = load_pipeline()
    report = json.loads(WATCHED_REPORT.read_text(encoding="utf-8"))
    report["records"].append(dict(report["records"][0]))
    bad_report = tmp_path / "watched.json"
    bad_report.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(module.GuardrailsError, match="Duplicate"):
        run_fixture_pipeline(module, tmp_path / "out", watched_report=bad_report)
    assert not (tmp_path / "out").exists()


def test_currency_mismatch_fails_closed(tmp_path: Path) -> None:
    module = load_pipeline()
    report = json.loads(WATCHED_REPORT.read_text(encoding="utf-8"))
    report["records"][0]["currency"] = "EUR"
    bad_report = tmp_path / "watched.json"
    bad_report.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(module.GuardrailsError, match="currency"):
        run_fixture_pipeline(module, tmp_path / "out", watched_report=bad_report)


def test_sub_cent_max_price_fails_closed(tmp_path: Path) -> None:
    module = load_pipeline()
    xml_path = tmp_path / "subcent.xml"
    xml_path.write_text(
        "<INVENTORY><ITEM><ITEMTYPE>P</ITEMTYPE><ITEMID>9001</ITEMID>"
        "<COLOR>11</COLOR><MAXPRICE>1.2345</MAXPRICE></ITEM></INVENTORY>",
        encoding="utf-8",
    )

    with pytest.raises(module.GuardrailsError, match="whole cents"):
        module.run_pipeline(
            xml_path, PART_MAPPING, CROSSWALK, WATCHED_REPORT, POLICY, tmp_path / "out"
        )


def test_conflicting_mapping_rows_fail_closed(tmp_path: Path) -> None:
    module = load_pipeline()
    mapping = json.loads(PART_MAPPING.read_text(encoding="utf-8"))
    conflicting = dict(mapping["rows"][0])
    conflicting["element_ids"] = ["61111"]
    mapping["rows"].append(conflicting)
    bad_mapping = tmp_path / "mapping.json"
    bad_mapping.write_text(json.dumps(mapping), encoding="utf-8")

    with pytest.raises(module.GuardrailsError, match="Conflicting"):
        run_fixture_pipeline(module, tmp_path / "out", part_mapping=bad_mapping)
