#!/usr/bin/env python3
"""Wanted-list price guardrails pipeline: import, map, price, suggest, emit.

Offline, deterministic, fail-closed. Consumes a BrickLink wanted-list XML export
plus owner-refreshed provider reports (Rebrickable part mapping, the color ID
crosswalk, and the watched-element Pick a Brick report); emits a review CSV, a
BrickLink-importable updated XML, a mapping-audit artifact, and a run summary.
The source XML is opened read-only and never written.

Spec: docs/product/spec-wanted-list-guardrails-mvp.md (APPROVED 2026-07-11).
Runbook: docs/product/wanted-list-runbook.md.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib.util
import io
import json
import shutil
import sys
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import ModuleType
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMPORT_WANTED_LIST_PATH = PROJECT_ROOT / "providers" / "bricklink" / "import_wanted_list.py"
DEFAULT_POLICY_PATH = PROJECT_ROOT / "config" / "wanted-list-policy.json"
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "wanted-list-guardrails"

SCHEMA_VERSION = 1
MAPPING_AUDIT_DOCUMENT_TYPE = "wanted_list_mapping_audit"
RUN_SUMMARY_DOCUMENT_TYPE = "wanted_list_guardrails_run_summary"

CONFIDENCE_NAMES = ("exact", "assumed", "ambiguous", "unmapped")
CHANGE_NAMES = ("lower", "raise", "no_change", "set")
KNOWN_POLICY_MODES = ("minus_cents", "minus_percent")
IMPLEMENTED_POLICY_MODES = ("minus_cents",)

REVIEW_CSV_COLUMNS = (
    "item_id",
    "item_type",
    "bricklink_color_id",
    "min_quantity",
    "condition_policy",
    "current_max_price",
    "lego_direct_price",
    "suggested_max_price",
    "price_delta",
    "availability",
    "element_id",
    "design_id",
    "name",
    "comparison_status",
    "recommendation",
    "confidence",
    "change",
    "explanation",
)

XML_FIELD_ORDER = (
    "ITEMTYPE",
    "ITEMID",
    "COLOR",
    "MAXPRICE",
    "MINQTY",
    "CONDITION",
    "REMARKS",
    "NOTIFY",
)


class GuardrailsError(ValueError):
    """Raised when a pipeline input violates the guardrails contract."""


def load_import_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "bricklink_import_wanted_list", IMPORT_WANTED_LIST_PATH
    )
    if spec is None or spec.loader is None:
        raise GuardrailsError(f"Could not load importer at {IMPORT_WANTED_LIST_PATH}.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Policy


def load_policy(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise GuardrailsError(f"Missing policy file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise GuardrailsError(f"Malformed policy file {path}: {exc}") from exc
    return validate_policy(payload)


def validate_policy(payload: object) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise GuardrailsError("Policy must be a JSON object.")
    policy_version = payload.get("policy_version")
    if not isinstance(policy_version, int) or isinstance(policy_version, bool):
        raise GuardrailsError("Policy must carry an integer policy_version.")
    mode = payload.get("mode")
    if mode not in KNOWN_POLICY_MODES:
        raise GuardrailsError(
            f"Unknown policy mode {mode!r}; known modes: {', '.join(KNOWN_POLICY_MODES)}."
        )
    if mode not in IMPLEMENTED_POLICY_MODES:
        raise GuardrailsError(
            f"Policy mode {mode!r} is recognized but not implemented in this version."
        )
    value = payload.get("value")
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise GuardrailsError("Policy value must be a non-negative integer (cents).")
    currency = payload.get("currency")
    if not isinstance(currency, str) or len(currency) != 3 or not currency.isupper():
        raise GuardrailsError("Policy currency must be an ISO-4217 uppercase code.")
    return {
        "policy_version": policy_version,
        "mode": mode,
        "value": value,
        "currency": currency,
    }


# ---------------------------------------------------------------------------
# Import stage


def price_string_to_cents(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        price = Decimal(value)
    except InvalidOperation as exc:
        raise GuardrailsError(f"Invalid max price value: {value!r}.") from exc
    if price < 0:
        return None
    cents = price * 100
    if cents != cents.to_integral_value():
        raise GuardrailsError(
            f"Max price {value!r} is not representable in whole cents; refusing to round."
        )
    return int(cents)


def build_import_rows(normalized: Mapping[str, Any], currency: str) -> list[dict[str, Any]]:
    items = normalized.get("items")
    if not isinstance(items, list):
        raise GuardrailsError("Normalized wanted list must contain an items list.")
    rows = []
    for row_index, item in enumerate(items):
        if not isinstance(item, Mapping):
            raise GuardrailsError(f"Wanted-list item {row_index} is not an object.")
        max_price_cents = price_string_to_cents(item.get("max_price"))
        rows.append(
            {
                "row_index": row_index,
                "item_id": str(item.get("item_id") or ""),
                "item_type": str(item.get("item_type") or ""),
                "bricklink_color_id": item.get("color_id"),
                "condition": str(item.get("condition") or ""),
                "max_price_cents": max_price_cents,
                "currency": currency if max_price_cents is not None else None,
                "min_quantity": item.get("min_quantity"),
                "remarks": str(item.get("remarks") or ""),
                "notify": str(item.get("notify") or ""),
            }
        )
    return rows


def import_stage(xml_path: Path, import_module: ModuleType, currency: str) -> list[dict[str, Any]]:
    try:
        normalized = import_module.normalize_wanted_list(xml_path)
    except FileNotFoundError as exc:
        raise GuardrailsError(f"Missing wanted-list XML: {xml_path}") from exc
    except ValueError as exc:
        raise GuardrailsError(f"Invalid wanted-list XML {xml_path}: {exc}") from exc
    return build_import_rows(normalized, currency)


# ---------------------------------------------------------------------------
# Map stage


def load_part_mapping(path: Path) -> dict[tuple[str, int | None], dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise GuardrailsError(f"Missing part-mapping report: {path}") from exc
    except json.JSONDecodeError as exc:
        raise GuardrailsError(f"Malformed part-mapping report {path}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("rows"), list):
        raise GuardrailsError("Part-mapping report must contain a rows list.")

    mapping: dict[tuple[str, int | None], dict[str, Any]] = {}
    for row in payload["rows"]:
        if not isinstance(row, Mapping):
            raise GuardrailsError("Every part-mapping row must be an object.")
        item_id = str(row.get("item_id") or "")
        color_id = row.get("bricklink_color_id")
        if color_id is not None and (not isinstance(color_id, int) or isinstance(color_id, bool)):
            raise GuardrailsError(f"Part-mapping row for {item_id!r} has a non-integer color.")
        key = (item_id, color_id)
        previous = mapping.get(key)
        if previous is not None:
            if previous != dict(row):
                raise GuardrailsError(f"Conflicting part-mapping rows for {key!r}.")
            continue
        mapping[key] = dict(row)
    return mapping


def load_crosswalk(path: Path) -> dict[int, list[int]]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise GuardrailsError(f"Missing color crosswalk: {path}") from exc
    reader = csv.DictReader(io.StringIO(text))
    required = {"rebrickable_color_id", "bricklink_color_id"}
    if reader.fieldnames is None or not required.issubset(set(reader.fieldnames)):
        raise GuardrailsError(
            "Color crosswalk must have rebrickable_color_id and bricklink_color_id columns."
        )
    fan_out: dict[int, set[int]] = {}
    for record in reader:
        try:
            bricklink_color_id = int(record["bricklink_color_id"])
            rebrickable_color_id = int(record["rebrickable_color_id"])
        except (TypeError, ValueError) as exc:
            raise GuardrailsError(f"Malformed crosswalk row: {record!r}.") from exc
        fan_out.setdefault(bricklink_color_id, set()).add(rebrickable_color_id)
    return {key: sorted(values) for key, values in fan_out.items()}


def normalize_element_ids(row: Mapping[str, Any]) -> list[str]:
    element_ids = row.get("element_ids")
    if element_ids is None:
        return []
    if not isinstance(element_ids, list):
        raise GuardrailsError(f"Part-mapping element_ids must be a list: {element_ids!r}.")
    return sorted({str(element_id) for element_id in element_ids})


def map_row(
    row: Mapping[str, Any],
    part_mapping: Mapping[tuple[str, int | None], Mapping[str, Any]],
    crosswalk: Mapping[int, list[int]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Map one imported row; returns (mapped row, audit lookups)."""
    mapped: dict[str, Any] = {
        **row,
        "design_id": None,
        "element_id": None,
        "rebrickable_color_id": None,
        "confidence": "unmapped",
        "review_reason": None,
    }
    lookups: list[dict[str, Any]] = []

    if row["item_type"] != "P":
        mapped["review_reason"] = "skipped_non_part"
        return mapped, lookups

    bricklink_color_id = row["bricklink_color_id"]
    candidates: list[int] = []
    if bricklink_color_id is not None:
        candidates = list(crosswalk.get(bricklink_color_id, []))
        lookups.append(
            {
                "kind": "crosswalk",
                "key": str(bricklink_color_id),
                "result": "rows" if candidates else "zero_rows",
                "candidate_count": len(candidates),
            }
        )

    mapping_key = (row["item_id"], bricklink_color_id)
    mapping_row = part_mapping.get(mapping_key)
    lookups.append(
        {
            "kind": "part_mapping",
            "key": f"{mapping_key[0]}:{mapping_key[1]}",
            "result": "rows" if mapping_row is not None else "zero_rows",
            "candidate_count": 1 if mapping_row is not None else 0,
        }
    )

    if bricklink_color_id is not None:
        if not candidates:
            mapped["review_reason"] = "color_not_in_crosswalk"
            return mapped, lookups
        if len(candidates) > 1:
            mapped["confidence"] = "ambiguous"
            mapped["review_reason"] = "crosswalk_fanout"
            return mapped, lookups
        mapped["rebrickable_color_id"] = candidates[0]

    if mapping_row is None:
        mapped["review_reason"] = "missing_mapping_row"
        return mapped, lookups

    status = mapping_row.get("status")
    if status == "mapped":
        element_ids = normalize_element_ids(mapping_row)
        mapped["design_id"] = design_id_from_mapping(mapping_row)
        if not element_ids:
            mapped["review_reason"] = "no_element_ids"
        elif len(element_ids) > 1:
            mapped["confidence"] = "ambiguous"
            mapped["review_reason"] = "multiple_element_ids"
        else:
            mapped["element_id"] = element_ids[0]
            mapped["confidence"] = "exact"
        return mapped, lookups

    if status == "needs_color":
        raw_candidates = mapping_row.get("candidates")
        color_candidates = raw_candidates if isinstance(raw_candidates, list) else []
        if len(color_candidates) == 1 and isinstance(color_candidates[0], Mapping):
            candidate = color_candidates[0]
            candidate_elements = sorted(
                {str(element_id) for element_id in candidate.get("element_ids") or []}
            )
            if len(candidate_elements) == 1:
                mapped["confidence"] = "assumed"
                mapped["review_reason"] = "missing_color_single_candidate"
                mapped["element_id"] = candidate_elements[0]
                mapped["rebrickable_color_id"] = candidate.get("rebrickable_color_id")
                return mapped, lookups
            mapped["confidence"] = "ambiguous"
            mapped["review_reason"] = "missing_color_multiple_elements"
            return mapped, lookups
        if len(color_candidates) > 1:
            mapped["confidence"] = "ambiguous"
            mapped["review_reason"] = "missing_color_multiple_candidates"
            return mapped, lookups
        mapped["review_reason"] = "missing_color_no_candidates"
        return mapped, lookups

    mapped["review_reason"] = "mapping_row_unmapped"
    return mapped, lookups


def design_id_from_mapping(mapping_row: Mapping[str, Any]) -> str | None:
    design_id = mapping_row.get("design_id")
    if design_id is None:
        return None
    return str(design_id)


def map_stage(
    rows: Sequence[Mapping[str, Any]],
    part_mapping: Mapping[tuple[str, int | None], Mapping[str, Any]],
    crosswalk: Mapping[int, list[int]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    mapped_rows = []
    audit_rows = []
    for row in rows:
        mapped, lookups = map_row(row, part_mapping, crosswalk)
        mapped_rows.append(mapped)
        audit_rows.append(
            {
                "row_index": mapped["row_index"],
                "item_id": mapped["item_id"],
                "item_type": mapped["item_type"],
                "bricklink_color_id": mapped["bricklink_color_id"],
                "confidence": mapped["confidence"],
                "review_reason": mapped["review_reason"],
                "lookups": lookups,
            }
        )

    if len(mapped_rows) != len(rows):
        raise GuardrailsError("Mapping stage lost rows; accounting invariant violated.")

    audit = {
        "document_type": MAPPING_AUDIT_DOCUMENT_TYPE,
        "schema_version": SCHEMA_VERSION,
        "row_count": len(audit_rows),
        "summary": {
            "confidence": {
                name: sum(1 for row in audit_rows if row["confidence"] == name)
                for name in CONFIDENCE_NAMES
            },
            "review_reasons": summarize_review_reasons(audit_rows),
        },
        "rows": audit_rows,
    }
    return mapped_rows, audit


def summarize_review_reasons(audit_rows: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in audit_rows:
        reason = row["review_reason"]
        if reason is not None:
            counts[reason] = counts.get(reason, 0) + 1
    return dict(sorted(counts.items()))


# ---------------------------------------------------------------------------
# Price stage


def load_watched_report(path: Path, currency: str) -> tuple[dict[str, dict[str, Any]], dict]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise GuardrailsError(f"Missing watched-element report: {path}") from exc
    except json.JSONDecodeError as exc:
        raise GuardrailsError(f"Malformed watched-element report {path}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
        raise GuardrailsError("Watched-element report must contain a records list.")
    provenance = {
        "provider_fetched_at": payload.get("provider_fetched_at"),
        "locale": payload.get("locale"),
    }
    if not isinstance(provenance["provider_fetched_at"], str):
        raise GuardrailsError("Watched-element report must carry provider_fetched_at.")

    records: dict[str, dict[str, Any]] = {}
    for record in payload["records"]:
        if not isinstance(record, Mapping):
            raise GuardrailsError("Every watched-element record must be an object.")
        element_id = str(record.get("element_id") or "")
        if not element_id:
            raise GuardrailsError("Watched-element record is missing element_id.")
        if element_id in records:
            raise GuardrailsError(f"Duplicate watched-element records for element {element_id!r}.")
        record_currency = record.get("currency")
        if record_currency is not None and record_currency != currency:
            raise GuardrailsError(
                f"Watched-element record {element_id!r} currency {record_currency!r} "
                f"does not match policy currency {currency!r}."
            )
        pab_available = record.get("pab_available")
        if not isinstance(pab_available, bool):
            raise GuardrailsError(
                f"Watched-element record {element_id!r} has malformed pab_available."
            )
        price_cents = record.get("price_cents")
        if price_cents is not None and (
            not isinstance(price_cents, int) or isinstance(price_cents, bool) or price_cents < 0
        ):
            raise GuardrailsError(
                f"Watched-element record {element_id!r} has malformed price_cents."
            )
        if pab_available and price_cents is None:
            raise GuardrailsError(
                f"Watched-element record {element_id!r} is available but has no price."
            )
        records[element_id] = dict(record)
    return records, provenance


def price_stage(
    mapped_rows: Sequence[Mapping[str, Any]],
    watched_records: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    priced_rows = []
    for row in mapped_rows:
        priced = {
            **row,
            "price_status": None,
            "lego_price_cents": None,
            "availability": None,
            "pab_name": None,
            "pab_design_id": None,
        }
        if row["item_type"] != "P":
            priced["price_status"] = "skipped"
        elif row["confidence"] != "exact":
            priced["price_status"] = "not_priceable"
        else:
            record = watched_records.get(str(row["element_id"]))
            if record is None:
                priced["price_status"] = "element_not_in_report"
            else:
                priced["price_status"] = "priced" if record["pab_available"] else "not_buyable"
                priced["availability"] = provenance_availability(record)
                priced["pab_name"] = provenance_field(record, "returned_name")
                priced["pab_design_id"] = provenance_field(record, "returned_design_id")
                if record["pab_available"]:
                    priced["lego_price_cents"] = record["price_cents"]
        priced_rows.append(priced)
    return priced_rows


def provenance_availability(record: Mapping[str, Any]) -> str | None:
    availability = provenance_field(record, "availability")
    if availability is not None:
        return availability
    return "AVAILABLE" if record.get("pab_available") else None


def provenance_field(record: Mapping[str, Any], field: str) -> str | None:
    provenance = record.get("provenance")
    if isinstance(provenance, Mapping):
        value = provenance.get(field)
        if isinstance(value, str):
            return value
    return None


# ---------------------------------------------------------------------------
# Suggest stage


def apply_policy(price_cents: int, policy: Mapping[str, Any]) -> int:
    if policy["mode"] != "minus_cents":
        raise GuardrailsError(f"Policy mode {policy['mode']!r} is not implemented.")
    suggested = price_cents - int(policy["value"])
    return max(suggested, 0)


def suggest_stage(
    priced_rows: Sequence[Mapping[str, Any]],
    policy: Mapping[str, Any],
    provenance: Mapping[str, Any],
) -> list[dict[str, Any]]:
    suggested_rows = []
    for row in priced_rows:
        suggested = {
            **row,
            "suggested_max_price_cents": None,
            "change": None,
            "explanation": explanation_for_unpriced(row),
            "provider_fetched_at": None,
            "locale": None,
        }
        if row["price_status"] == "priced":
            lego_price_cents = row["lego_price_cents"]
            suggested_cents = apply_policy(lego_price_cents, policy)
            current_cents = row["max_price_cents"]
            if current_cents is None:
                change = "set"
            elif suggested_cents < current_cents:
                change = "lower"
            elif suggested_cents > current_cents:
                change = "raise"
            else:
                change = "no_change"
            suggested["suggested_max_price_cents"] = suggested_cents
            suggested["change"] = change
            suggested["explanation"] = explanation_for_priced(
                lego_price_cents, suggested_cents, current_cents, change, policy
            )
            suggested["provider_fetched_at"] = provenance["provider_fetched_at"]
            suggested["locale"] = provenance["locale"]
        suggested_rows.append(suggested)
    return suggested_rows


def explanation_for_priced(
    lego_price_cents: int,
    suggested_cents: int,
    current_cents: int | None,
    change: str,
    policy: Mapping[str, Any],
) -> str:
    policy_text = f"{policy['mode']}({policy['value']})"
    lego = format_cents(lego_price_cents)
    suggested = format_cents(suggested_cents)
    if current_cents is None:
        return (
            f"LEGO direct {lego}; policy {policy_text} suggests {suggested}; "
            "no current max price, so this sets one."
        )
    current = format_cents(current_cents)
    if change == "no_change":
        return (
            f"LEGO direct {lego}; policy {policy_text} suggests {suggested}; "
            f"current max {current} already matches."
        )
    return (
        f"LEGO direct {lego}; policy {policy_text} suggests {suggested}; "
        f"current max {current}, so {change} it."
    )


def explanation_for_unpriced(row: Mapping[str, Any]) -> str:
    price_status = row.get("price_status")
    if price_status == "skipped":
        return "Non-part item preserved unchanged; manual review."
    if price_status == "not_priceable":
        reason = row.get("review_reason") or row.get("confidence")
        return f"Not priceable: mapping confidence {row['confidence']} ({reason})."
    if price_status == "element_not_in_report":
        return (
            f"Element {row.get('element_id')} is not in the watched-element report; "
            "refresh the watch list to cover it."
        )
    if price_status == "not_buyable":
        return f"Element {row.get('element_id')} is not currently buyable on Pick a Brick."
    return "No suggestion."


def format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    magnitude = abs(cents)
    return f"{sign}{magnitude // 100}.{magnitude % 100:02d}"


# ---------------------------------------------------------------------------
# Emit stage


def review_csv_rows(suggested_rows: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    rows = []
    for row in suggested_rows:
        has_suggestion = row["suggested_max_price_cents"] is not None
        rows.append(
            {
                "item_id": row["item_id"],
                "item_type": row["item_type"],
                "bricklink_color_id": blank_none(row["bricklink_color_id"]),
                "min_quantity": "" if has_suggestion else blank_none(row["min_quantity"]),
                "condition_policy": "N" if has_suggestion else blank_none(row["condition"]),
                "current_max_price": format_optional_cents(row["max_price_cents"]),
                "lego_direct_price": format_optional_cents(row["lego_price_cents"]),
                "suggested_max_price": format_optional_cents(row["suggested_max_price_cents"]),
                "price_delta": price_delta(row),
                "availability": blank_none(row["availability"]),
                "element_id": blank_none(row["element_id"]),
                "design_id": blank_none(row["design_id"] or row["pab_design_id"]),
                "name": blank_none(row["pab_name"]),
                "comparison_status": blank_none(row["price_status"]),
                "recommendation": recommendation(row),
                "confidence": blank_none(row["confidence"]),
                "change": blank_none(row["change"]),
                "explanation": row["explanation"],
            }
        )
    return rows


def price_delta(row: Mapping[str, Any]) -> str:
    suggested = row["suggested_max_price_cents"]
    current = row["max_price_cents"]
    if suggested is None or current is None:
        return ""
    return format_cents(suggested - current)


def recommendation(row: Mapping[str, Any]) -> str:
    if row["suggested_max_price_cents"] is not None:
        if row["change"] == "no_change":
            return "keep current max price"
        return f"set BrickLink max to {format_cents(row['suggested_max_price_cents'])}"
    return "manual review"


def blank_none(value: object) -> str:
    return "" if value is None else str(value)


def format_optional_cents(cents: int | None) -> str:
    return "" if cents is None else format_cents(cents)


def write_review_csv(path: Path, suggested_rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_CSV_COLUMNS, lineterminator="\r\n")
        writer.writeheader()
        writer.writerows(review_csv_rows(suggested_rows))


def xml_item_fields(row: Mapping[str, Any]) -> list[tuple[str, str]]:
    has_suggestion = row["suggested_max_price_cents"] is not None
    fields: list[tuple[str, str]] = [
        ("ITEMTYPE", row["item_type"]),
        ("ITEMID", row["item_id"]),
    ]
    if row["bricklink_color_id"] is not None:
        fields.append(("COLOR", str(row["bricklink_color_id"])))
    if has_suggestion:
        fields.append(("MAXPRICE", cents_to_bricklink_price(row["suggested_max_price_cents"])))
        fields.append(("CONDITION", "N"))
    else:
        if row["max_price_cents"] is not None:
            fields.append(("MAXPRICE", cents_to_bricklink_price(row["max_price_cents"])))
        if row["min_quantity"] is not None:
            fields.append(("MINQTY", str(row["min_quantity"])))
        if row["condition"]:
            fields.append(("CONDITION", row["condition"]))
    if row["remarks"]:
        fields.append(("REMARKS", row["remarks"]))
    if row["notify"]:
        fields.append(("NOTIFY", row["notify"]))

    order = {name: index for index, name in enumerate(XML_FIELD_ORDER)}
    return sorted(fields, key=lambda field: order[field[0]])


def cents_to_bricklink_price(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}00"


def build_updated_xml(suggested_rows: Sequence[Mapping[str, Any]]) -> str:
    lines = ["<INVENTORY>"]
    for row in suggested_rows:
        lines.append(" <ITEM>")
        for tag, value in xml_item_fields(row):
            lines.append(f"  <{tag}>{html.escape(value)}</{tag}>")
        lines.append(" </ITEM>")
    lines.append("</INVENTORY>")
    return "\n".join(lines) + "\n"


def build_run_summary(
    input_paths: Mapping[str, Path],
    policy: Mapping[str, Any],
    provenance: Mapping[str, Any],
    suggested_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    return {
        "document_type": RUN_SUMMARY_DOCUMENT_TYPE,
        "schema_version": SCHEMA_VERSION,
        "inputs": {
            name: {"path": str(path), "sha256": sha256_path(path)}
            for name, path in sorted(input_paths.items())
        },
        "policy": dict(policy),
        "watched_report_provenance": dict(provenance),
        "row_accounting": {
            "input_rows": len(suggested_rows),
            "price_status": {
                status: sum(1 for row in suggested_rows if row["price_status"] == status)
                for status in (
                    "priced",
                    "not_buyable",
                    "element_not_in_report",
                    "not_priceable",
                    "skipped",
                )
            },
            "confidence": {
                name: sum(1 for row in suggested_rows if row["confidence"] == name)
                for name in CONFIDENCE_NAMES
            },
            "changes": {
                name: sum(1 for row in suggested_rows if row["change"] == name)
                for name in CHANGE_NAMES
            },
        },
    }


def emit_stage(
    output_dir: Path,
    suggested_rows: Sequence[Mapping[str, Any]],
    mapping_audit: Mapping[str, Any],
    run_summary: Mapping[str, Any],
) -> None:
    temp_dir = output_dir.parent / f".{output_dir.name}.tmp"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True)
    try:
        write_review_csv(temp_dir / "review.csv", suggested_rows)
        (temp_dir / "updated-wanted-list.xml").write_text(
            build_updated_xml(suggested_rows), encoding="utf-8"
        )
        write_json(temp_dir / "mapping-audit.json", mapping_audit)
        write_json(temp_dir / "run-summary.json", run_summary)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    if output_dir.exists():
        shutil.rmtree(output_dir)
    temp_dir.replace(output_dir)


def write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# Pipeline


def run_pipeline(
    wanted_list_path: Path,
    part_mapping_path: Path,
    crosswalk_path: Path,
    watched_report_path: Path,
    policy_path: Path,
    output_dir: Path,
) -> dict[str, Any]:
    policy = load_policy(policy_path)
    import_module = load_import_module()
    import_rows = import_stage(wanted_list_path, import_module, policy["currency"])
    part_mapping = load_part_mapping(part_mapping_path)
    crosswalk = load_crosswalk(crosswalk_path)
    mapped_rows, mapping_audit = map_stage(import_rows, part_mapping, crosswalk)
    watched_records, provenance = load_watched_report(watched_report_path, policy["currency"])
    priced_rows = price_stage(mapped_rows, watched_records)
    suggested_rows = suggest_stage(priced_rows, policy, provenance)

    if len(suggested_rows) != len(import_rows):
        raise GuardrailsError("Pipeline lost rows; accounting invariant violated.")

    run_summary = build_run_summary(
        {
            "wanted_list": wanted_list_path,
            "part_mapping": part_mapping_path,
            "crosswalk": crosswalk_path,
            "watched_report": watched_report_path,
            "policy": policy_path,
        },
        policy,
        provenance,
        suggested_rows,
    )
    emit_stage(output_dir, suggested_rows, mapping_audit, run_summary)
    return run_summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Suggest BrickLink wanted-list max-price updates from offline reports."
    )
    parser.add_argument("--wanted-list", type=Path, required=True)
    parser.add_argument("--part-mapping", type=Path, required=True)
    parser.add_argument("--crosswalk", type=Path, required=True)
    parser.add_argument("--watched-report", type=Path, required=True)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY_PATH)
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Defaults to outputs/wanted-list-guardrails/<wanted-list-stem>/.",
    )
    args = parser.parse_args()

    output_dir = args.output_dir or DEFAULT_OUTPUT_ROOT / args.wanted_list.stem
    try:
        run_summary = run_pipeline(
            args.wanted_list,
            args.part_mapping,
            args.crosswalk,
            args.watched_report,
            args.policy,
            output_dir,
        )
    except GuardrailsError as exc:
        print(f"Guardrails pipeline failed: {exc}", file=sys.stderr)
        return 1

    accounting = run_summary["row_accounting"]
    print(f"Input rows: {accounting['input_rows']}")
    for status, count in accounting["price_status"].items():
        print(f"{status}: {count}")
    print(f"Output directory: {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
