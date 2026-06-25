from __future__ import annotations

import importlib.util
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def import_path(path: Path) -> Iterator[None]:
    sys.path.insert(0, str(path))
    try:
        yield
    finally:
        sys.path.remove(str(path))
        sys.modules.pop("client", None)


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module from {path}")
    module = importlib.util.module_from_spec(spec)
    with import_path(path.parent):
        spec.loader.exec_module(module)
    return module


def test_rebrickable_inventory_normalization() -> None:
    module = load_module(
        "rebrickable_inventory",
        PROJECT_ROOT / "providers" / "rebrickable" / "fetch_set_inventory.py",
    )

    normalized = module.normalize_inventory(
        {
            "set_num": "75192-1",
            "name": "Millennium Falcon",
            "year": 2017,
            "theme_id": 171,
            "num_parts": 7541,
            "set_img_url": "https://example.test/set.png",
            "set_url": "https://example.test/set",
        },
        {
            "results": [
                {
                    "quantity": 2,
                    "is_spare": False,
                    "element_id": "6302094",
                    "part": {
                        "part_num": "3023",
                        "name": "Plate 1 x 2",
                        "part_cat_id": 14,
                        "part_img_url": "https://example.test/part.png",
                        "part_url": "https://example.test/part",
                        "external_ids": {"BrickLink": ["3023"]},
                    },
                    "color": {
                        "id": 71,
                        "name": "Light Bluish Gray",
                        "rgb": "A0A5A9",
                        "is_trans": False,
                    },
                }
            ]
        },
    )

    assert normalized["source"] == "rebrickable"
    assert normalized["set"]["set_num"] == "75192-1"
    assert normalized["inventory_items"][0]["part"]["part_num"] == "3023"
    assert normalized["inventory_items"][0]["color"]["name"] == "Light Bluish Gray"


def test_pick_a_brick_selects_exact_match() -> None:
    module = load_module(
        "pick_a_brick_search",
        PROJECT_ROOT / "providers" / "lego-com" / "pick-a-brick" / "search_elements.py",
    )

    normalized = module.normalize_search_result(
        "6594904",
        {
            "data": {
                "searchElements": {
                    "total": 2,
                    "count": 2,
                    "results": [
                        {"id": "1111111", "designId": "3001", "name": "Wrong Brick"},
                        {
                            "id": "6594904",
                            "designId": "3023",
                            "name": "Plate 1 x 2",
                            "availability": "AVAILABLE",
                            "price": {
                                "centAmount": 12,
                                "formattedAmount": "$0.12",
                                "currencyCode": "USD",
                            },
                            "facets": {"color": {"name": "Red"}},
                            "siblings": [],
                        },
                    ],
                }
            }
        },
    )

    assert normalized["exact_match"] is True
    assert normalized["result"]["element_id"] == "6594904"
    assert normalized["result"]["price"]["currency_code"] == "USD"


def test_unit_color_availability_report_filters_available_rows() -> None:
    module = load_module(
        "unit_color_availability",
        PROJECT_ROOT
        / "providers"
        / "lego-com"
        / "pick-a-brick"
        / "report_unit_color_availability.py",
    )

    report = module.build_report(
        (
            {
                "unit_type": "square_tile_1x1",
                "unit_label": "1x1 square tile",
                "part_num": "3070",
                "part_name": "Tile 1 x 1",
            },
        ),
        {
            "3070": {
                "results": [
                    {
                        "color_id": 0,
                        "color_name": "Black",
                        "num_sets": 100,
                        "num_set_parts": 500,
                        "part_img_url": "https://example.test/black.jpg",
                        "elements": ["3000001", "3000002"],
                    },
                    {
                        "color_id": 4,
                        "color_name": "Red",
                        "num_sets": 80,
                        "num_set_parts": 300,
                        "part_img_url": "https://example.test/red.jpg",
                        "elements": ["3000003"],
                    },
                ]
            }
        },
        [
            {
                "searched_element_id": "3000001",
                "exact_match": True,
                "result": {
                    "element_id": "3000001",
                    "design_id": "3070",
                    "name": "FLAT TILE 1X1",
                    "availability": "AVAILABLE",
                    "color_hex": "05131D",
                    "max_order_quantity": 999,
                    "delivery_channel": "PAB",
                    "price": {
                        "cent_amount": 8,
                        "formatted_amount": "$0.08",
                        "currency_code": "USD",
                    },
                    "facets": {"color": {"name": "Black"}},
                },
            },
            {
                "searched_element_id": "3000002",
                "exact_match": True,
                "result": {
                    "element_id": "3000002",
                    "design_id": "3070",
                    "availability": "OUT_OF_STOCK",
                    "price": {"cent_amount": 7},
                    "facets": {"color": {"name": "Black"}},
                },
            },
            {
                "searched_element_id": "3000003",
                "exact_match": False,
                "result": None,
            },
        ],
        "2026-06-24T00:00:00+00:00",
        include_unavailable=False,
    )

    assert report["summary"]["available_color_rows"] == 1
    assert report["summary"]["available_by_unit_type"] == {"square_tile_1x1": 1}
    assert report["rows"][0]["rebrickable_color_name"] == "Black"
    assert report["rows"][0]["element_id"] == "3000001"
    assert report["rows"][0]["available_element_ids"] == ["3000001"]


def test_unit_color_availability_report_merges_alternate_item_numbers() -> None:
    module = load_module(
        "unit_color_availability_alternates",
        PROJECT_ROOT
        / "providers"
        / "lego-com"
        / "pick-a-brick"
        / "report_unit_color_availability.py",
    )

    unit_part = {
        "unit_type": "round_plate_1x1",
        "unit_label": "1x1 round plate",
        "part_num": "4073",
        "alternate_item_nos": ("6141", "15570"),
        "part_name": "Plate Round 1 x 1",
    }
    report = module.build_report(
        (unit_part,),
        {
            "4073": {"results": []},
            "6141": {
                "results": [
                    {
                        "color_id": 0,
                        "color_name": "Black",
                        "num_sets": 10,
                        "num_set_parts": 20,
                        "part_img_url": "https://example.test/6141-black.jpg",
                        "elements": ["614126"],
                    }
                ]
            },
            "15570": {
                "results": [
                    {
                        "color_id": 0,
                        "color_name": "Black",
                        "num_sets": 2,
                        "num_set_parts": 3,
                        "part_img_url": "https://example.test/15570-black.jpg",
                        "elements": ["6550000"],
                    },
                    {
                        "color_id": 182,
                        "color_name": "Trans-Orange",
                        "num_sets": 1,
                        "num_set_parts": 1,
                        "part_img_url": "https://example.test/trans-orange.jpg",
                        "elements": [],
                    },
                ]
            },
        },
        [
            {
                "searched_element_id": "6550000",
                "exact_match": True,
                "result": {
                    "element_id": "6550000",
                    "design_id": "15570",
                    "availability": "AVAILABLE",
                    "price": {
                        "cent_amount": 9,
                        "formatted_amount": "$0.09",
                        "currency_code": "USD",
                    },
                    "facets": {"color": {"name": "Black"}},
                },
            }
        ],
        "2026-06-24T00:00:00+00:00",
    )

    assert report["summary"]["row_count"] == 2
    assert report["summary"]["available_color_rows"] == 1
    black = next(row for row in report["rows"] if row["rebrickable_color_name"] == "Black")
    unavailable = next(
        row for row in report["rows"] if row["rebrickable_color_name"] == "Trans-Orange"
    )
    assert black["source_part_nums"] == ["15570", "6141"]
    assert black["element_ids"] == ["614126", "6550000"]
    assert black["element_id"] == "6550000"
    assert black["pab_available"] is True
    assert unavailable["availability"] == "NOT_AVAILABLE"
    assert unavailable["pab_available"] is False


def test_bricklink_wanted_list_normalization(tmp_path: Path) -> None:
    module = load_module(
        "bricklink_wanted_list",
        PROJECT_ROOT / "providers" / "bricklink" / "import_wanted_list.py",
    )
    xml_path = tmp_path / "Default Wanted List.xml"
    xml_path.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<INVENTORY>
<ITEM>
<ITEMTYPE>P</ITEMTYPE>
<ITEMID>5829</ITEMID>
<COLOR>88</COLOR>
<MAXPRICE>-1.0000</MAXPRICE>
<MINQTY>1</MINQTY>
<CONDITION>N</CONDITION>
<REMARKS/>
<NOTIFY>N</NOTIFY>
</ITEM>
<ITEM>
<ITEMTYPE>S</ITEMTYPE>
<ITEMID>col29-8</ITEMID>
<MAXPRICE>4.5000</MAXPRICE>
<MINQTY>1</MINQTY>
<CONDITION>X</CONDITION>
<REMARKS/>
<NOTIFY>N</NOTIFY>
</ITEM>
</INVENTORY>
""",
        encoding="utf-8",
    )

    normalized = module.normalize_wanted_list(xml_path)

    assert normalized["source"] == "bricklink"
    assert normalized["document_type"] == "wanted_list"
    assert normalized["summary"]["item_count"] == 2
    assert normalized["summary"]["item_types"] == {"P": 1, "S": 1}
    assert normalized["summary"]["items_missing_color"] == 1
    assert normalized["summary"]["items_without_max_price"] == 1
    assert normalized["items"][0]["item_type_name"] == "part"
    assert normalized["items"][0]["max_price"] is None
    assert normalized["items"][1]["condition_name"] == "any"
    assert normalized["items"][1]["max_price"] == "4.5000"


def test_bricklink_wanted_list_rebrickable_mapping() -> None:
    module = load_module(
        "bricklink_rebrickable_mapping",
        PROJECT_ROOT / "providers" / "bricklink" / "map_wanted_list_rebrickable.py",
    )
    bl_color_map = module.build_bricklink_color_map(
        [
            {
                "id": 70,
                "name": "Reddish Brown",
                "rgb": "582A12",
                "is_trans": False,
                "external_ids": {"BrickLink": {"ext_ids": [88]}},
            }
        ]
    )

    mapped = module.map_item(
        {
            "item_id": "5829",
            "item_type": "P",
            "color_id": 88,
            "max_price": None,
            "min_quantity": 1,
            "condition": "N",
            "condition_name": "new",
        },
        {
            "results": [
                {
                    "color_id": 70,
                    "color_name": "Reddish Brown",
                    "num_sets": 1,
                    "num_set_parts": 1,
                    "part_img_url": "https://example.test/part.jpg",
                    "elements": ["6605278"],
                }
            ]
        },
        bl_color_map,
    )

    assert mapped["status"] == "mapped"
    assert mapped["rebrickable_color"]["id"] == 70
    assert mapped["element_ids"] == ["6605278"]

    needs_color = module.map_item(
        {
            "item_id": "98138pb385",
            "item_type": "P",
            "color_id": None,
            "max_price": "0.1200",
            "min_quantity": 10,
            "condition": "N",
            "condition_name": "new",
        },
        {"results": [{"color_id": 1, "color_name": "Blue", "elements": ["1234567"]}]},
        bl_color_map,
    )

    assert needs_color["status"] == "needs_color"
    assert needs_color["element_ids"] == ["1234567"]


def test_bricklink_pick_a_brick_comparison() -> None:
    module = load_module(
        "bricklink_pick_a_brick_comparison",
        PROJECT_ROOT / "providers" / "bricklink" / "compare_wanted_list_pick_a_brick.py",
    )

    report = module.compare(
        {
            "summary": {"mapped_rows": 2},
            "rows": [
                {
                    "item_id": "6254",
                    "item_type": "P",
                    "bricklink_color_id": 80,
                    "min_quantity": 10,
                    "max_price": "0.2500",
                    "status": "mapped",
                    "reason": None,
                    "element_ids": ["6365619"],
                },
                {
                    "item_id": "5829",
                    "item_type": "P",
                    "bricklink_color_id": 88,
                    "min_quantity": 1,
                    "max_price": None,
                    "status": "mapped",
                    "reason": None,
                    "element_ids": ["6605278"],
                },
            ],
        },
        {
            "fetched_at": "2026-06-17T00:00:00+00:00",
            "results": [
                {
                    "searched_element_id": "6365619",
                    "exact_match": True,
                    "result": {
                        "element_id": "6365619",
                        "design_id": "6254",
                        "availability": "AVAILABLE",
                        "name": "ICE CREAM",
                        "price": {
                            "cent_amount": 35,
                            "formatted_amount": "$0.35",
                            "currency_code": "USD",
                        },
                    },
                },
                {
                    "searched_element_id": "6605278",
                    "exact_match": False,
                    "result": None,
                },
            ],
        },
    )

    assert report["summary"]["compared_rows"] == 2
    assert report["summary"]["available_direct_rows"] == 1
    assert report["summary"]["cap_below_direct_rows"] == 1
    assert report["summary"]["no_direct_availability_rows"] == 1
    assert report["rows"][0]["price_delta"] == "-0.1000"
    assert report["rows"][0]["recommendation"] == "bricklink_cap_is_below_direct_price"


def test_bricklink_pick_a_brick_report_rows() -> None:
    module = load_module(
        "bricklink_pick_a_brick_report",
        PROJECT_ROOT / "providers" / "bricklink" / "report_wanted_list_pick_a_brick.py",
    )

    rows = module.build_report_rows(
        {
            "rows": [
                {
                    "item_id": "90398",
                    "item_type": "P",
                    "bricklink_color_id": 1,
                    "min_quantity": 10,
                    "bricklink_max_price": "0.3000",
                    "mapping_status": "mapped",
                    "comparison_status": "cap_above_direct_price",
                    "price_delta": "0.0100",
                    "element_ids": ["6299492"],
                    "best_direct_option": {
                        "element_id": "6299492",
                        "design_id": "53017",
                        "availability": "AVAILABLE",
                        "cent_amount": 29,
                        "name": "MINI FIGURE TROPHY",
                    },
                }
            ]
        },
        under_lego_cents=1,
    )

    assert rows[0]["condition_policy"] == "N"
    assert rows[0]["lego_direct_price"] == "0.29"
    assert rows[0]["suggested_max_price"] == "0.28"
    assert rows[0]["recommendation"] == ("set BrickLink max to 0.28 if using LEGO-minus policy")
