#!/usr/bin/env python3
"""Report current Pick a Brick availability and price for watched element IDs.

Live-path script: the fetch loop contacts LEGO Pick a Brick and is operated by a
human via docs/product/wanted-list-runbook.md. The report/audit builders are pure
and fixture-tested; they never touch the network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parent))
from search_elements import normalize_search_result, search_element  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT_DIR = (
    PROJECT_ROOT / "data" / "processed" / "lego-com" / "pick-a-brick" / "watched-elements"
)

AUDIT_RESULT_NAMES = ("rows", "zero_rows", "no_exact_match", "not_available", "error")
REPORT_DOCUMENT_TYPE = "watched_element_report"
AUDIT_DOCUMENT_TYPE = "watched_element_audit"
SCHEMA_VERSION = 1


class WatchListError(ValueError):
    """Raised when a watch-list file violates the watch-list contract."""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Report Pick a Brick availability and price for watched element IDs."
    )
    parser.add_argument(
        "--watch-list",
        type=Path,
        required=True,
        help='Watch-list JSON file: {"element_ids": ["300126", ...]}.',
    )
    parser.add_argument(
        "--locale",
        default="en-us",
        help="LEGO locale for Pick a Brick requests. Default: en-us",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "Report JSON path. Defaults to "
            "data/processed/lego-com/pick-a-brick/watched-elements/<stem>.report.json"
        ),
    )
    parser.add_argument(
        "--audit-output",
        type=Path,
        help="Audit JSON path. Defaults to <stem>.audit.json beside the report.",
    )
    args = parser.parse_args()

    try:
        element_ids = load_watch_list(args.watch_list)
    except FileNotFoundError:
        print(f"Missing watch-list file: {args.watch_list}")
        return 1
    except (WatchListError, json.JSONDecodeError) as exc:
        print(f"Invalid watch list: {exc}")
        return 1

    watch_list_sha256 = sha256_path(args.watch_list)
    fetched_at = datetime.now(UTC).isoformat()

    results = []
    for element_id in sorted(element_ids):
        try:
            payload = search_element(element_id, args.locale)
        except HTTPError as exc:
            print(f"{element_id}: LEGO returned HTTP {exc.code}")
            return 1
        except URLError as exc:
            print(f"{element_id}: could not reach LEGO: {exc.reason}")
            return 1
        except TimeoutError:
            print(f"{element_id}: timed out while contacting LEGO")
            return 1
        results.append(normalize_search_result(element_id, payload))

    report = build_watched_report(
        element_ids,
        results,
        fetched_at,
        args.locale,
        watch_list_sha256=watch_list_sha256,
    )
    audit = build_watched_audit(
        results,
        fetched_at,
        args.locale,
        watch_list_sha256=watch_list_sha256,
    )

    stem = args.watch_list.stem
    output_path = args.output or DEFAULT_OUTPUT_DIR / f"{stem}.report.json"
    audit_path = args.audit_output or output_path.with_name(f"{stem}.audit.json")
    write_json(output_path, report)
    write_json(audit_path, audit)

    summary = report["summary"]
    print(f"Watched elements: {summary['total']}")
    print(f"Available: {summary['available']}")
    print(f"Not available: {summary['not_available']}")
    print(f"Report: {output_path}")
    print(f"Audit report: {audit_path}")
    return 0


def load_watch_list(path: Path) -> tuple[str, ...]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise WatchListError("Watch list must be a JSON object.")
    element_ids = payload.get("element_ids")
    if not isinstance(element_ids, list) or not element_ids:
        raise WatchListError('Watch list must contain a non-empty "element_ids" list.')

    malformed = [
        repr(entry)
        for entry in element_ids
        if not isinstance(entry, str) or not entry.strip() or entry != entry.strip()
    ]
    if malformed:
        raise WatchListError(f"Malformed element IDs: {', '.join(malformed)}.")

    seen: set[str] = set()
    duplicates: list[str] = []
    for entry in element_ids:
        if entry in seen and entry not in duplicates:
            duplicates.append(entry)
        seen.add(entry)
    if duplicates:
        raise WatchListError(f"Duplicate element IDs: {', '.join(duplicates)}.")

    return tuple(element_ids)


def build_watched_report(
    element_ids: Sequence[str],
    results: Sequence[Mapping[str, object]],
    fetched_at: str,
    locale: str,
    *,
    watch_list_sha256: str,
) -> dict:
    results_by_id = {str(result.get("searched_element_id")): result for result in results}
    missing = [element_id for element_id in element_ids if element_id not in results_by_id]
    if missing:
        raise ValueError(f"Missing results for watched elements: {', '.join(sorted(missing))}.")

    records = [
        build_watched_record(element_id, results_by_id[element_id], locale)
        for element_id in sorted(element_ids)
    ]
    summary = {
        "total": len(records),
        "available": sum(1 for record in records if record["pab_available"]),
        "not_available": sum(1 for record in records if not record["pab_available"]),
        "query_results": {
            result_name: sum(
                1
                for record in records
                if record["provenance"]["query_result"] == result_name
            )
            for result_name in AUDIT_RESULT_NAMES
        },
    }
    return {
        "document_type": REPORT_DOCUMENT_TYPE,
        "schema_version": SCHEMA_VERSION,
        "source": "lego-com-pick-a-brick",
        "provider_fetched_at": fetched_at,
        "locale": locale,
        "watch_list_sha256": watch_list_sha256,
        "summary": summary,
        "records": records,
    }


def build_watched_record(element_id: str, result: Mapping[str, object], locale: str) -> dict:
    query_result, row_count, error = classify_watched_result(result)
    selected = result.get("result") if isinstance(result.get("result"), dict) else None
    exact_match = result.get("exact_match") is True
    pab_available = (
        query_result == "rows"
        and exact_match
        and isinstance(selected, dict)
        and selected.get("availability") == "AVAILABLE"
    )

    price_cents: int | None = None
    currency: str | None = None
    if exact_match and isinstance(selected, dict):
        price = selected.get("price")
        if isinstance(price, dict):
            cent_amount = price.get("cent_amount")
            currency_code = price.get("currency_code")
            if (
                isinstance(cent_amount, int)
                and not isinstance(cent_amount, bool)
                and cent_amount >= 0
                and isinstance(currency_code, str)
                and currency_code
            ):
                price_cents = cent_amount
                currency = currency_code

    provenance = {
        "source": "lego-com-pick-a-brick",
        "queried_id": element_id,
        "query_result": query_result,
        "row_count": row_count,
        "error": error,
        "exact_match": exact_match,
        "returned_element_id": selected.get("element_id") if isinstance(selected, dict) else None,
        "returned_design_id": selected.get("design_id") if isinstance(selected, dict) else None,
        "returned_name": selected.get("name") if isinstance(selected, dict) else None,
        "availability": selected.get("availability") if isinstance(selected, dict) else None,
    }
    return {
        "element_id": element_id,
        "pab_available": pab_available,
        "price_cents": price_cents,
        "currency": currency,
        "locale": locale,
        "provenance": provenance,
    }


def build_watched_audit(
    results: Sequence[Mapping[str, object]],
    fetched_at: str,
    locale: str,
    *,
    watch_list_sha256: str,
) -> dict:
    queries = []
    for result in results:
        queried_id = str(result.get("searched_element_id") or "")
        query_result, row_count, error = classify_watched_result(result)
        queries.append(
            {
                "provider": "lego-com",
                "query_kind": "search_elements",
                "queried_id": queried_id,
                "result": query_result,
                "row_count": row_count,
                "error": error,
            }
        )

    queries.sort(key=lambda query: str(query["queried_id"]))
    summary = {
        "total": len(queries),
        **{
            result_name: sum(1 for query in queries if query["result"] == result_name)
            for result_name in AUDIT_RESULT_NAMES
        },
    }
    return {
        "document_type": AUDIT_DOCUMENT_TYPE,
        "schema_version": SCHEMA_VERSION,
        "fetched_at": fetched_at,
        "locale": locale,
        "watch_list_sha256": watch_list_sha256,
        "queries": queries,
        "summary": summary,
    }


def classify_watched_result(result: Mapping[str, object]) -> tuple[str, int, str | None]:
    if not isinstance(result, Mapping):
        return "error", 0, "Malformed Pick a Brick result: expected an object."
    queried_id = str(result.get("searched_element_id") or "")
    if not queried_id:
        return "error", 0, "Malformed Pick a Brick result: missing queried ID."

    count = result.get("count")
    exact_match = result.get("exact_match")
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        return "error", 0, "Malformed Pick a Brick result: invalid row count."
    if not isinstance(exact_match, bool) or "result" not in result:
        return "error", count, "Malformed Pick a Brick result structure."

    selected = result.get("result")
    if selected is None:
        if count == 0:
            return "zero_rows", 0, None
        return "error", count, "Malformed Pick a Brick result structure."
    if not isinstance(selected, dict):
        return "error", count, "Malformed Pick a Brick result structure."
    if not exact_match:
        return "no_exact_match", count, None

    availability = selected.get("availability")
    if not isinstance(availability, str):
        return "error", count, "Malformed Pick a Brick availability."
    if availability != "AVAILABLE":
        return "not_available", count, None
    return "rows", count, None


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
