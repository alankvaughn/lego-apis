from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_SCRIPT = (
    PROJECT_ROOT / "providers" / "lego-com" / "pick-a-brick" / "report_unit_color_availability.py"
)


def load_reporter() -> ModuleType:
    spec = importlib.util.spec_from_file_location("unit_color_availability_audit", REPORT_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalized_pick_a_brick_result(
    queried_id: str,
    *,
    count: int,
    exact_match: bool,
    availability: str | None,
) -> dict:
    return {
        "searched_element_id": queried_id,
        "total": count,
        "count": count,
        "exact_match": exact_match,
        "result": (
            {
                "element_id": queried_id if exact_match else "9999999",
                "availability": availability,
            }
            if count
            else None
        ),
    }


def test_build_audit_covers_taxonomy_ordering_and_summary() -> None:
    reporter = load_reporter()
    part_color_payloads = {
        "3002": {"results": []},
        "3001": {"results": [{"color_id": 1}]},
    }
    pick_a_brick_results = [
        normalized_pick_a_brick_result(
            "7000003",
            count=1,
            exact_match=True,
            availability="OUT_OF_STOCK",
        ),
        normalized_pick_a_brick_result(
            "7000002",
            count=1,
            exact_match=False,
            availability="AVAILABLE",
        ),
        normalized_pick_a_brick_result(
            "7000001",
            count=1,
            exact_match=True,
            availability="AVAILABLE",
        ),
        reporter.normalize_search_result("7000004", {}),
    ]

    audit = reporter.build_audit(
        part_color_payloads,
        pick_a_brick_results,
        "2026-07-04T00:00:00+00:00",
        "en-us",
        source_report_path=("data/processed/lego-com/pick-a-brick/unit-color-availability.json"),
        source_report_sha256="a" * 64,
    )

    assert audit["document_type"] == "unit_color_availability_audit"
    assert audit["schema_version"] == 1
    assert audit["fetched_at"] == "2026-07-04T00:00:00+00:00"
    assert audit["locale"] == "en-us"
    assert audit["source_report"] == {
        "path": "data/processed/lego-com/pick-a-brick/unit-color-availability.json",
        "sha256": "a" * 64,
    }
    assert [
        (query["provider"], query["query_kind"], query["queried_id"]) for query in audit["queries"]
    ] == [
        ("lego-com", "search_elements", "7000001"),
        ("lego-com", "search_elements", "7000002"),
        ("lego-com", "search_elements", "7000003"),
        ("lego-com", "search_elements", "7000004"),
        ("rebrickable", "part_colors", "3001"),
        ("rebrickable", "part_colors", "3002"),
    ]
    assert [query["result"] for query in audit["queries"]] == [
        "rows",
        "no_exact_match",
        "not_available",
        "error",
        "rows",
        "zero_rows",
    ]
    assert audit["summary"] == {
        "total": 6,
        "rows": 2,
        "zero_rows": 1,
        "no_exact_match": 1,
        "not_available": 1,
        "error": 1,
    }
    assert sum(audit["summary"][name] for name in reporter.AUDIT_RESULT_NAMES) == 6


def test_build_audit_records_malformed_payload_details() -> None:
    reporter = load_reporter()

    audit = reporter.build_audit(
        {"3001": {"unexpected": []}},
        [{"searched_element_id": "7000001", "count": 1, "exact_match": True}],
        "2026-07-04T00:00:00+00:00",
        "en-us",
        source_report_path="report.json",
        source_report_sha256="b" * 64,
    )

    assert [query["result"] for query in audit["queries"]] == ["error", "error"]
    assert all(query["error"] for query in audit["queries"])
