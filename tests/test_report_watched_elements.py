from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_SCRIPT = (
    PROJECT_ROOT / "providers" / "lego-com" / "pick-a-brick" / "report_watched_elements.py"
)
FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "wanted-list-guardrails"

FETCHED_AT = "2026-07-10T12:00:00+00:00"
SHA = "a" * 64


def load_reporter() -> ModuleType:
    spec = importlib.util.spec_from_file_location("report_watched_elements_test", REPORT_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["report_watched_elements_test"] = module
    spec.loader.exec_module(module)
    return module


def normalized_result(
    queried_id: str,
    *,
    count: int,
    exact_match: bool,
    availability: str | None,
    cent_amount: int | None = None,
    currency_code: str | None = None,
) -> dict:
    return {
        "searched_element_id": queried_id,
        "total": count,
        "count": count,
        "exact_match": exact_match,
        "result": (
            {
                "element_id": queried_id if exact_match else "9999999",
                "design_id": "7000",
                "name": "Synthetic Brick",
                "availability": availability,
                "price": {"cent_amount": cent_amount, "currency_code": currency_code},
            }
            if count
            else None
        ),
    }


def synthetic_results() -> list[dict]:
    return [
        normalized_result(
            "60001",
            count=1,
            exact_match=True,
            availability="AVAILABLE",
            cent_amount=450,
            currency_code="USD",
        ),
        normalized_result(
            "60002",
            count=1,
            exact_match=True,
            availability="OUT_OF_STOCK",
            cent_amount=500,
            currency_code="USD",
        ),
        normalized_result("60003", count=0, exact_match=False, availability=None),
        normalized_result(
            "60004",
            count=2,
            exact_match=False,
            availability="AVAILABLE",
            cent_amount=100,
            currency_code="USD",
        ),
        {"searched_element_id": "60005"},
    ]


def test_build_watched_report_covers_every_watched_element() -> None:
    reporter = load_reporter()
    watch_ids = ["60001", "60002", "60003", "60004", "60005"]

    report = reporter.build_watched_report(
        watch_ids, synthetic_results(), FETCHED_AT, "en-us", watch_list_sha256=SHA
    )

    assert report["document_type"] == "watched_element_report"
    assert report["schema_version"] == 1
    assert report["provider_fetched_at"] == FETCHED_AT
    assert report["locale"] == "en-us"
    assert report["watch_list_sha256"] == SHA
    assert [record["element_id"] for record in report["records"]] == sorted(watch_ids)

    records = {record["element_id"]: record for record in report["records"]}
    assert records["60001"]["pab_available"] is True
    assert records["60001"]["price_cents"] == 450
    assert records["60001"]["currency"] == "USD"
    assert records["60002"]["pab_available"] is False
    assert records["60002"]["price_cents"] == 500
    assert records["60003"]["pab_available"] is False
    assert records["60003"]["price_cents"] is None
    assert records["60003"]["provenance"]["query_result"] == "zero_rows"
    assert records["60004"]["pab_available"] is False
    assert records["60004"]["price_cents"] is None
    assert records["60004"]["provenance"]["query_result"] == "no_exact_match"
    assert records["60005"]["provenance"]["query_result"] == "error"
    assert records["60005"]["provenance"]["error"]

    assert report["summary"] == {
        "total": 5,
        "available": 1,
        "not_available": 4,
        "query_results": {
            "rows": 1,
            "zero_rows": 1,
            "no_exact_match": 1,
            "not_available": 1,
            "error": 1,
        },
    }


def test_build_watched_report_fails_on_missing_results() -> None:
    reporter = load_reporter()
    with pytest.raises(ValueError, match="60009"):
        reporter.build_watched_report(
            ["60001", "60009"],
            [normalized_result("60001", count=0, exact_match=False, availability=None)],
            FETCHED_AT,
            "en-us",
            watch_list_sha256=SHA,
        )


def test_build_watched_audit_taxonomy_and_ordering() -> None:
    reporter = load_reporter()

    audit = reporter.build_watched_audit(
        synthetic_results(), FETCHED_AT, "en-us", watch_list_sha256=SHA
    )

    assert audit["document_type"] == "watched_element_audit"
    assert audit["watch_list_sha256"] == SHA
    assert [query["queried_id"] for query in audit["queries"]] == [
        "60001",
        "60002",
        "60003",
        "60004",
        "60005",
    ]
    assert [query["result"] for query in audit["queries"]] == [
        "rows",
        "not_available",
        "zero_rows",
        "no_exact_match",
        "error",
    ]
    assert audit["summary"] == {
        "total": 5,
        "rows": 1,
        "zero_rows": 1,
        "no_exact_match": 1,
        "not_available": 1,
        "error": 1,
    }
    assert sum(audit["summary"][name] for name in reporter.AUDIT_RESULT_NAMES) == 5


def test_price_requires_typed_money() -> None:
    reporter = load_reporter()
    malformed_price = normalized_result(
        "60001", count=1, exact_match=True, availability="AVAILABLE"
    )
    malformed_price["result"]["price"] = {"cent_amount": "4.50", "currency_code": "USD"}

    report = reporter.build_watched_report(
        ["60001"], [malformed_price], FETCHED_AT, "en-us", watch_list_sha256=SHA
    )

    record = report["records"][0]
    assert record["pab_available"] is True
    assert record["price_cents"] is None
    assert record["currency"] is None


@pytest.mark.parametrize(
    ("payload", "match"),
    [
        ([], "JSON object"),
        ({}, "element_ids"),
        ({"element_ids": []}, "element_ids"),
        ({"element_ids": ["60001", 2]}, "Malformed"),
        ({"element_ids": ["60001", ""]}, "Malformed"),
        ({"element_ids": ["60001", " 60002"]}, "Malformed"),
        ({"element_ids": ["60001", "60001"]}, "Duplicate"),
    ],
)
def test_load_watch_list_fails_closed(tmp_path: Path, payload: object, match: str) -> None:
    reporter = load_reporter()
    watch_path = tmp_path / "watch.json"
    watch_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(reporter.WatchListError, match=match):
        reporter.load_watch_list(watch_path)


def test_load_watch_list_accepts_valid_list(tmp_path: Path) -> None:
    reporter = load_reporter()
    watch_path = tmp_path / "watch.json"
    watch_path.write_text(json.dumps({"element_ids": ["300126", "4211436"]}), encoding="utf-8")

    assert reporter.load_watch_list(watch_path) == ("300126", "4211436")


def test_fixture_watched_report_matches_builder_shape() -> None:
    fixture = json.loads(
        (FIXTURE_DIR / "synthetic_watched_elements.json").read_text(encoding="utf-8")
    )
    assert fixture["document_type"] == "watched_element_report"
    for record in fixture["records"]:
        assert set(record) == {
            "element_id",
            "pab_available",
            "price_cents",
            "currency",
            "locale",
            "provenance",
        }
