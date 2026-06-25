#!/usr/bin/env python3
"""Read-only LEGO Pick a Brick GraphQL smoke test for element IDs."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "lego-com" / "pick-a-brick"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed" / "lego-com" / "pick-a-brick"
GRAPHQL_URL = "https://www.lego.com/api/graphql"


QUERY = """
query PickABrickElementSearch($input: ElementQueryInput!, $sku: String) {
  searchElements(input: $input) {
    total
    count
    results {
      id
      designId
      collapseDesignId
      name
      imageUrl
      maxOrderQuantity
      deliveryChannel
      colorHex
      contrastColorHex
      availability
      quantityInSet(sku: $sku)
      price {
        centAmount
        formattedAmount
        currencyCode
        formattedValue
      }
      facets {
        category {
          name
          key
        }
        subcategory {
          name
          key
        }
        color {
          name
          key
        }
        colorFamily {
          name
          key
        }
        system
      }
      siblings {
        id
        colorHex
        contrastColorHex
        availability
        price {
          formattedAmount
          formattedValue
        }
      }
    }
  }
}
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Search LEGO Pick a Brick by element ID.")
    parser.add_argument("element_ids", nargs="+", help="LEGO element IDs, e.g. 6594904")
    parser.add_argument(
        "--locale",
        default="en-us",
        help="LEGO locale for Referer header. Default: en-us",
    )
    args = parser.parse_args()

    fetched_at = datetime.now(UTC).isoformat()
    raw_results = []
    normalized_results = []

    for element_id in args.element_ids:
        try:
            payload = search_element(element_id, args.locale)
        except HTTPError as exc:
            print(f"{element_id}: LEGO returned HTTP {exc.code}")
            with suppress(Exception):
                print(exc.read().decode("utf-8")[:500])
            return 1
        except URLError as exc:
            print(f"{element_id}: could not reach LEGO: {exc.reason}")
            return 1
        except TimeoutError:
            print(f"{element_id}: timed out while contacting LEGO")
            return 1

        raw_results.append({"element_id": element_id, "response": payload})
        normalized_results.append(normalize_search_result(element_id, payload))

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    suffix = "-".join(args.element_ids)
    raw_path = RAW_DIR / f"search-elements-{suffix}.json"
    processed_path = PROCESSED_DIR / f"search-elements-{suffix}.normalized.json"

    write_json(
        raw_path,
        {
            "source": "lego-com-pick-a-brick",
            "fetched_at": fetched_at,
            "results": raw_results,
        },
    )
    write_json(
        processed_path,
        {
            "source": "lego-com-pick-a-brick",
            "fetched_at": fetched_at,
            "results": normalized_results,
        },
    )

    print_table(normalized_results)
    print(f"Raw response: {raw_path}")
    print(f"Normalized response: {processed_path}")
    return 0


def search_element(element_id: str, locale: str) -> dict:
    variables = {
        "input": {
            "page": 1,
            "perPage": 10,
            "query": element_id,
            "availability": ["AVAILABLE", "OUT_OF_STOCK"],
        },
        "sku": None,
    }
    body = json.dumps(
        {"operationName": "PickABrickElementSearch", "query": QUERY, "variables": variables}
    ).encode("utf-8")
    request = Request(
        GRAPHQL_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": "https://www.lego.com",
            "Referer": f"https://www.lego.com/{locale}/pick-and-build/pick-a-brick",
            "User-Agent": "Mozilla/5.0 lego-apis-workspace/0.1",
        },
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def normalize_search_result(element_id: str, payload: dict) -> dict:
    search = (payload.get("data") or {}).get("searchElements") or {}
    results = search.get("results") or []
    exact_matches = [item for item in results if str(item.get("id")) == str(element_id)]
    selected = exact_matches[0] if exact_matches else (results[0] if results else None)

    return {
        "searched_element_id": element_id,
        "total": search.get("total"),
        "count": search.get("count"),
        "exact_match": bool(exact_matches),
        "result": normalize_element(selected) if selected else None,
    }


def normalize_element(item: dict) -> dict:
    price = item.get("price") or {}
    facets = item.get("facets") or {}

    return {
        "element_id": item.get("id"),
        "design_id": item.get("designId"),
        "name": item.get("name"),
        "availability": item.get("availability"),
        "delivery_channel": item.get("deliveryChannel"),
        "max_order_quantity": item.get("maxOrderQuantity"),
        "image_url": item.get("imageUrl"),
        "color_hex": item.get("colorHex"),
        "price": {
            "cent_amount": price.get("centAmount"),
            "formatted_amount": price.get("formattedAmount"),
            "currency_code": price.get("currencyCode"),
            "formatted_value": price.get("formattedValue"),
        },
        "facets": facets,
        "siblings": item.get("siblings") or [],
    }


def print_table(results: list[dict]) -> None:
    print("element_id | exact | returned_id | design_id | availability | price | name")
    print("-" * 92)
    for row in results:
        item = row.get("result") or {}
        price = item.get("price") or {}
        print(
            " | ".join(
                [
                    str(row.get("searched_element_id")),
                    "yes" if row.get("exact_match") else "no",
                    str(item.get("element_id") or ""),
                    str(item.get("design_id") or ""),
                    str(item.get("availability") or ""),
                    str(price.get("formatted_amount") or ""),
                    str(item.get("name") or ""),
                ]
            )
        )


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
