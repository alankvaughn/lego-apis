#!/usr/bin/env python3
import csv
import hashlib
import json
import re
from pathlib import Path

NAIVE_DOWNLOAD_PATH = Path("/Users/alanvaughn/Desktop/naive_download.csv")
INPUT_PATHS = [
    "/Users/alanvaughn/Downloads/piecesExport-2026-06-24T044231540Z.json",
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-05-21T071922809Z.csv"
    ),
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-06-09T155632736Z.csv"
    ),
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-06-09T160944321Z.json"
    ),
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-06-09T160950810Z.json"
    ),
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-04-06T060137113Z.csv"
    ),
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-01-20T234043609Z.csv"
    ),
    "/Users/alanvaughn/Downloads/piecesExport-2026-04-19T184147492Z.csv",
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-03-07T193409607Z.csv"
    ),
    (
        "/Users/alanvaughn/Library/Mobile Documents/com~apple~CloudDocs/Downloads/"
        "piecesExport-2026-01-20T234035609Z.csv"
    ),
    "/Users/alanvaughn/Desktop/lego_pab_parts_terrain.csv",
    "/Users/alanvaughn/Desktop/lego_pab_parts_castle-stuff.csv",
    "/Users/alanvaughn/Desktop/lego_pab_parts_general.csv",
    "/Users/alanvaughn/Desktop/pab_castle_terrain_expanded_attempt.json",
    "/Users/alanvaughn/Desktop/pab_castle_terrain_conservative_verified.json",
    "/Users/alanvaughn/Desktop/pab_snapshot_elementid_name_price_bestseller.csv",
]

MASTER_OUTPUT_PATH = Path("outputs/pab_parts_master_max_quantity.csv")
UPLOAD_OUTPUT_PATH = Path("outputs/pab_upload_max_quantity.csv")
PRICE_REVIEW_OUTPUT_PATH = Path("outputs/pab_price_review_template.csv")
EXTRACTED_PRICES_OUTPUT_PATH = Path("outputs/naive_download_extracted_prices.csv")
PRICE_COMPARISON_OUTPUT_PATH = Path("outputs/pab_price_comparison_from_naive_download.csv")
BRICKLINK_COMPARISON_OUTPUT_PATH = Path("outputs/pab_bricklink_comparison_template.csv")


def read_rows(path):
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))
    return json.loads(path.read_text(encoding="utf-8-sig"))


def normalized_signature(rows):
    normalized = []
    for row in rows:
        normalized.append(
            (
                str(row.get("elementId") or row.get("elementid") or "").strip(),
                str(row.get("quantity") or "").strip(),
                str(row.get("name") or "").strip(),
                str(row.get("image") or "").strip(),
                str(row.get("price") or "").strip(),
                str(row.get("bestseller") or "").strip(),
            )
        )
    payload = json.dumps(sorted(normalized), separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_quantity(value):
    if value in (None, ""):
        return None
    return int(float(value))


def has_full_image(value):
    return value.startswith("https://")


def merge_row(master, row):
    quantity = parse_quantity(row.get("quantity"))
    if quantity is not None:
        master["quantity"] = max(master["quantity"], quantity)

    name = str(row.get("name") or "").strip()
    if name and (not master["name"] or master["name"].isupper() and not name.isupper()):
        master["name"] = name

    image = str(row.get("image") or "").strip()
    if image and (not master["image"] or has_full_image(image)):
        master["image"] = image

    price = str(row.get("price") or "").strip()
    if price:
        master["price"] = price

    bestseller = str(row.get("bestseller") or "").strip()
    if bestseller:
        master["bestseller"] = bestseller


def parse_naive_download(path):
    if not path.exists():
        return []

    lines = [
        line.strip().strip("\ufeff") for line in path.read_text(encoding="utf-8-sig").splitlines()
    ]
    lines = [line for line in lines if line]
    items = []
    index = 0
    while index < len(lines):
        bestseller = "0"
        if lines[index].upper() == "BESTSELLER":
            bestseller = "1"
            index += 1

        if index + 3 >= len(lines):
            break

        name = lines[index].strip('"')
        color = lines[index + 1]
        id_line = lines[index + 2]
        price = lines[index + 3]
        if not id_line.startswith("ID:") or not re.match(r"^\$[0-9]+(?:\.[0-9]{2})?\s*$", price):
            index += 1
            continue

        items.append(
            {
                "elementId": id_line.split(":", 1)[1].strip(),
                "lego_name": name,
                "lego_color": color,
                "lego_price_each": price.replace("$", "").strip(),
                "lego_bestseller": bestseller,
            }
        )
        index += 4
    return items


def money(value):
    if value in (None, ""):
        return None
    return float(value)


def classify_price(lego_price, snapshot_price):
    lego = money(lego_price)
    snapshot = money(snapshot_price)
    if lego is None:
        return "missing from dump"
    if snapshot is not None and snapshot > 0:
        ratio = lego / snapshot
        if ratio <= 0.85:
            return "very reasonable"
        if ratio <= 1.10:
            return "okay"
        if ratio <= 1.35:
            return "watch"
        return "expensive"
    if lego <= 0.10:
        return "very reasonable"
    if lego <= 0.25:
        return "okay"
    if lego <= 0.75:
        return "watch"
    return "expensive"


def bricklink_decision_formula(index):
    return (
        f'=IF(OR(F{index}="",K{index}=""),"enter comparable price",'
        f'IF(F{index}/K{index}<=0.75,"very reasonable",'
        f'IF(F{index}/K{index}<=1,"okay",'
        f'IF(F{index}/K{index}<=1.25,"watch","expensive"))))'
    )


def main():
    seen_signatures: dict[str, str] = {}
    skipped_duplicates = []
    parts: dict[str, dict[str, str | int]] = {}
    files_read = 0
    raw_rows = 0

    for input_path in INPUT_PATHS:
        path = Path(input_path)
        rows = read_rows(path)
        signature = normalized_signature(rows)
        if signature in seen_signatures:
            skipped_duplicates.append((path.name, seen_signatures[signature]))
            continue

        seen_signatures[signature] = path.name
        files_read += 1
        raw_rows += len(rows)

        for row in rows:
            element_id = str(row.get("elementId") or row.get("elementid") or "").strip()
            if not element_id:
                continue
            if parse_quantity(row.get("quantity")) is None and element_id not in parts:
                continue
            master = parts.setdefault(
                element_id,
                {
                    "elementId": element_id,
                    "name": "",
                    "quantity": 0,
                    "image": "",
                    "price": "",
                    "bestseller": "",
                },
            )
            merge_row(master, row)

    MASTER_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    sorted_parts = sorted(parts.values(), key=lambda item: int(item["elementId"]))

    fieldnames = ["elementId", "name", "quantity", "price", "bestseller", "image"]
    with MASTER_OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in sorted_parts:
            writer.writerow({key: row[key] for key in fieldnames})

    with UPLOAD_OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["elementId", "quantity"])
        writer.writeheader()
        for row in sorted_parts:
            writer.writerow({"elementId": row["elementId"], "quantity": row["quantity"]})

    review_fieldnames = [
        "elementId",
        "name",
        "quantity",
        "snapshot_price_each",
        "lego_price_each",
        "snapshot_total",
        "lego_total",
        "price_delta_each",
        "price_delta_pct",
        "decision",
        "bestseller",
        "image",
    ]
    with PRICE_REVIEW_OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=review_fieldnames)
        writer.writeheader()
        for index, row in enumerate(sorted_parts, start=2):
            writer.writerow(
                {
                    "elementId": row["elementId"],
                    "name": row["name"],
                    "quantity": row["quantity"],
                    "snapshot_price_each": row["price"],
                    "lego_price_each": "",
                    "snapshot_total": f'=IF(D{index}="","",C{index}*D{index})',
                    "lego_total": f'=IF(E{index}="","",C{index}*E{index})',
                    "price_delta_each": f'=IF(OR(D{index}="",E{index}=""),"",E{index}-D{index})',
                    "price_delta_pct": f'=IF(OR(D{index}="",E{index}=""),"",E{index}/D{index}-1)',
                    "decision": (
                        f'=IF(E{index}="","enter LEGO price",'
                        f'IF(D{index}<>"",'
                        f'IF(E{index}/D{index}<=0.85,"very reasonable",'
                        f'IF(E{index}/D{index}<=1.1,"okay",'
                        f'IF(E{index}/D{index}<=1.35,"watch","expensive"))),'
                        f'IF(E{index}<=0.1,"very reasonable",'
                        f'IF(E{index}<=0.25,"okay",'
                        f'IF(E{index}<=0.75,"watch","expensive")))))'
                    ),
                    "bestseller": row["bestseller"],
                    "image": row["image"],
                }
            )

    naive_prices = parse_naive_download(NAIVE_DOWNLOAD_PATH)
    if naive_prices:
        with EXTRACTED_PRICES_OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
            fieldnames = [
                "elementId",
                "lego_name",
                "lego_color",
                "lego_price_each",
                "lego_bestseller",
            ]
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(naive_prices)

        price_by_element_id = {row["elementId"]: row for row in naive_prices}
        comparison_fieldnames = [
            "elementId",
            "name",
            "lego_name",
            "lego_color",
            "quantity",
            "snapshot_price_each",
            "lego_price_each",
            "snapshot_total",
            "lego_total",
            "price_delta_each",
            "price_delta_pct",
            "decision",
            "bestseller",
            "lego_bestseller",
            "image",
        ]
        with PRICE_COMPARISON_OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=comparison_fieldnames)
            writer.writeheader()
            for row in sorted_parts:
                price_row = price_by_element_id.get(row["elementId"], {})
                snapshot_price = money(row["price"])
                lego_price = money(price_row.get("lego_price_each"))
                snapshot_total = (
                    round(row["quantity"] * snapshot_price, 2) if snapshot_price is not None else ""
                )
                lego_total = (
                    round(row["quantity"] * lego_price, 2) if lego_price is not None else ""
                )
                price_delta_each = (
                    round(lego_price - snapshot_price, 2)
                    if snapshot_price is not None and lego_price is not None
                    else ""
                )
                price_delta_pct = (
                    round((lego_price / snapshot_price) - 1, 4)
                    if snapshot_price not in (None, 0) and lego_price is not None
                    else ""
                )
                writer.writerow(
                    {
                        "elementId": row["elementId"],
                        "name": row["name"],
                        "lego_name": price_row.get("lego_name", ""),
                        "lego_color": price_row.get("lego_color", ""),
                        "quantity": row["quantity"],
                        "snapshot_price_each": row["price"],
                        "lego_price_each": price_row.get("lego_price_each", ""),
                        "snapshot_total": snapshot_total,
                        "lego_total": lego_total,
                        "price_delta_each": price_delta_each,
                        "price_delta_pct": price_delta_pct,
                        "decision": classify_price(price_row.get("lego_price_each"), row["price"]),
                        "bestseller": row["bestseller"],
                        "lego_bestseller": price_row.get("lego_bestseller", ""),
                        "image": row["image"],
                    }
                )

        bricklink_fieldnames = [
            "elementId",
            "name",
            "lego_name",
            "lego_color",
            "quantity",
            "lego_price_each",
            "lego_total",
            "comparable_source",
            "bricklink_item_no",
            "bricklink_color",
            "comparable_avg_price_each",
            "comparable_total",
            "lego_vs_comparable_each",
            "lego_vs_comparable_pct",
            "decision",
            "image",
        ]
        with BRICKLINK_COMPARISON_OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=bricklink_fieldnames)
            writer.writeheader()
            for index, row in enumerate(sorted_parts, start=2):
                price_row = price_by_element_id.get(row["elementId"], {})
                writer.writerow(
                    {
                        "elementId": row["elementId"],
                        "name": row["name"],
                        "lego_name": price_row.get("lego_name", ""),
                        "lego_color": price_row.get("lego_color", ""),
                        "quantity": row["quantity"],
                        "lego_price_each": price_row.get("lego_price_each", ""),
                        "lego_total": f'=IF(F{index}="","",E{index}*F{index})',
                        "comparable_source": "",
                        "bricklink_item_no": "",
                        "bricklink_color": "",
                        "comparable_avg_price_each": "",
                        "comparable_total": f'=IF(K{index}="","",E{index}*K{index})',
                        "lego_vs_comparable_each": (
                            f'=IF(OR(F{index}="",K{index}=""),"",F{index}-K{index})'
                        ),
                        "lego_vs_comparable_pct": (
                            f'=IF(OR(F{index}="",K{index}=""),"",F{index}/K{index}-1)'
                        ),
                        "decision": bricklink_decision_formula(index),
                        "image": row["image"],
                    }
                )

    print(f"wrote master: {MASTER_OUTPUT_PATH.resolve()}")
    print(f"wrote PAB upload: {UPLOAD_OUTPUT_PATH.resolve()}")
    print(f"wrote price review template: {PRICE_REVIEW_OUTPUT_PATH.resolve()}")
    if naive_prices:
        print(f"wrote extracted naive prices: {EXTRACTED_PRICES_OUTPUT_PATH.resolve()}")
        print(f"wrote price comparison: {PRICE_COMPARISON_OUTPUT_PATH.resolve()}")
        print(f"wrote BrickLink comparison template: {BRICKLINK_COMPARISON_OUTPUT_PATH.resolve()}")
        print(f"naive prices parsed: {len(naive_prices)}")
    print(f"files read after duplicate skips: {files_read}")
    print(f"raw rows read after duplicate skips: {raw_rows}")
    print(f"unique elementIds: {len(parts)}")
    print("skipped duplicate files:")
    for duplicate, original in skipped_duplicates:
        print(f"  {duplicate} duplicates {original}")


if __name__ == "__main__":
    main()
