from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MOSAICS_DIR = PROJECT_ROOT / "lego-toolbox" / "mosaics"


def load_mosaic_module():
    sys.path.insert(0, str(MOSAICS_DIR))
    try:
        spec = importlib.util.spec_from_file_location("mosaic", MOSAICS_DIR / "mosaic.py")
        if spec is None or spec.loader is None:
            raise RuntimeError("Could not load mosaic module")
        module = importlib.util.module_from_spec(spec)
        sys.modules["mosaic"] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(MOSAICS_DIR))


def load_api_module():
    sys.path.insert(0, str(MOSAICS_DIR))
    try:
        spec = importlib.util.spec_from_file_location("mosaic_api", MOSAICS_DIR / "api.py")
        if spec is None or spec.loader is None:
            raise RuntimeError("Could not load mosaic API module")
        module = importlib.util.module_from_spec(spec)
        sys.modules["mosaic_api"] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(MOSAICS_DIR))


def test_color_catalog_loads_seed_colors() -> None:
    mosaic = load_mosaic_module()

    colors = mosaic.load_color_catalog(MOSAICS_DIR / "data" / "available_colors.csv")

    assert len(colors) >= 30
    assert colors[0].lego_name == "Aqua"
    assert colors[0].rgb == (179, 215, 209)


def test_generate_mosaic_counts_parts_and_chunks(tmp_path: Path) -> None:
    mosaic = load_mosaic_module()
    image_path = tmp_path / "source.png"
    image = Image.new("RGB", (2, 2))
    image.putdata([(0, 0, 0), (255, 255, 255), (255, 0, 0), (255, 0, 0)])
    image.save(image_path)

    result = mosaic.generate_mosaic(
        image_path,
        tmp_path / "out",
        mosaic.MosaicOptions(
            target_width=2,
            max_colors=3,
            crop_to_16=False,
            edge_enhance=False,
            detail_enhance=False,
            chunk_size=1,
            stud_px=8,
            selected_colors=("Black", "White", "Bright Red"),
        ),
        MOSAICS_DIR / "data" / "available_colors.csv",
    )

    assert result.width == 2
    assert result.height == 2
    assert sum(part.count for part in result.parts) == 4
    assert len(result.chunks) == 4
    assert result.numbered_mosaic_path.exists()
    assert result.clean_mosaic_path.exists()
    assert result.palette_path.exists()
    assert result.build_sheets_pdf_path.exists()
    assert result.manifest_path.exists()
    assert result.cell_color_diagnostics_path.exists()
    assert result.color_mapping_diagnostics_path.exists()
    assert result.error_heatmap_path.exists()
    assert result.source_noise_heatmap_path.exists()

    with result.parts_csv_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert {row["lego_name"] for row in rows} <= {"Black", "White", "Bright Red"}
    assert sum(int(row["count"]) for row in rows) == 4
    with result.color_mapping_diagnostics_path.open(newline="", encoding="utf-8") as csv_file:
        diagnostic_rows = list(csv.DictReader(csv_file))
    assert {row["distance_model"] for row in diagnostic_rows} == {"lab"}
    assert all("avg_rgb_distance" in row for row in diagnostic_rows)
    assert all("rgb_disagreement_cells" in row for row in diagnostic_rows)


def test_color_mapping_uses_non_overflowing_distance_math() -> None:
    mosaic = load_mosaic_module()
    colors = (
        mosaic.LegoColor("Black", (5, 19, 29)),
        mosaic.LegoColor("Bright Blue", (0, 85, 191)),
        mosaic.LegoColor("Medium Stone Grey", (160, 165, 169)),
    )
    pixels = np.array([[[0, 160, 255]]], dtype=np.uint8)

    mapped = mosaic._map_to_lego_colors(pixels, colors, "rgb")

    assert tuple(int(channel) for channel in mapped[0, 0]) == (0, 85, 191)


def test_lenticular_frame_predistortion_keeps_target_grid_size(tmp_path: Path) -> None:
    mosaic = load_mosaic_module()
    source_path = tmp_path / "source.png"
    Image.new("RGB", (8, 8), (0, 85, 191)).save(source_path)

    asset = mosaic.prepare_lenticular_frame_asset(
        image_path=source_path,
        output_path=tmp_path / "predistorted.png",
        frame=1,
        source_filename="source.png",
        output_width=8,
        output_height=8,
        stud_px=1,
        horizontal_scale=0.5,
        crop_focus_x=0.5,
        crop_focus_y=0.5,
        crop_zoom=1,
    )

    image = Image.open(asset.path).convert("RGB")
    assert image.size == (8, 8)
    assert image.getpixel((0, 0)) == (0, 85, 191)
    assert image.getpixel((7, 7)) == (0, 85, 191)


def test_lenticular_frame_predistortion_flattens_transparency_to_white(tmp_path: Path) -> None:
    mosaic = load_mosaic_module()
    source_path = tmp_path / "transparent_source.png"
    image = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    for x in range(2, 6):
        for y in range(2, 6):
            image.putpixel((x, y), (0, 85, 191, 255))
    image.save(source_path)

    asset = mosaic.prepare_lenticular_frame_asset(
        image_path=source_path,
        output_path=tmp_path / "predistorted.png",
        frame=1,
        source_filename="transparent_source.png",
        output_width=8,
        output_height=8,
        stud_px=1,
        horizontal_scale=1,
        crop_focus_x=0.5,
        crop_focus_y=0.5,
        crop_zoom=1,
    )

    result = Image.open(asset.path).convert("RGB")
    assert result.getpixel((0, 0)) == (255, 255, 255)
    assert result.getpixel((4, 4)) == (0, 85, 191)


def test_mosaic_api_generates_result_from_base64_image(tmp_path: Path) -> None:
    import base64
    import io

    api = load_api_module()
    client = TestClient(api.app)
    image = Image.new("RGB", (2, 2))
    image.putdata([(0, 0, 0), (255, 255, 255), (255, 0, 0), (255, 0, 0)])
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    image_data = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

    response = client.post(
        "/api/mosaics",
        json={
            "filename": "source.png",
            "image_data": image_data,
            "target_width": 2,
            "max_colors": 3,
            "crop_to_16": False,
            "crop_focus_x": 0.5,
            "crop_focus_y": 0.5,
            "crop_zoom": 1.5,
            "edge_enhance": False,
            "detail_enhance": False,
            "chunk_size": 1,
            "stud_px": 8,
            "selected_colors": ["Black", "White", "Bright Red"],
            "inventory_csv": (
                "unit_type,color_name,rgb,quantity,source,notes\n"
                "cheese_slope_1x1,Black,05131D,1,test,\n"
                "cheese_slope_1x1,White,FFFFFF,1,test,\n"
                "cheese_slope_1x1,Bright Red,C91A09,1,test,\n"
            ),
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["width"] == 2
    assert payload["height"] == 2
    assert payload["total_pieces"] == 4
    assert len(payload["files"]["chunks"]) == 4
    assert payload["files"]["chunks"][0]["row"] == 1
    assert payload["files"]["chunks"][0]["col"] == 1
    assert payload["files"]["build_sheets_pdf"].endswith("/build_sheets.pdf")
    assert payload["files"]["numbered_mosaic"].startswith("/outputs/")
    assert payload["inventory"]["summary"]["total_needed"] == 4
    assert payload["inventory"]["summary"]["total_missing"] > 0
    diagnostics = payload["palette_diagnostics"]
    assert diagnostics["unit_type"] == "cheese_slope_1x1"
    assert diagnostics["available_count"] >= diagnostics["working_count"]
    assert diagnostics["working_count"] == 3
    assert diagnostics["used_count"] == len(payload["parts"])
    assert diagnostics["used_palette"]
    assert any(
        color["lego_name"] == "Bright Blue" for color in diagnostics["available_not_considered"]
    )
    quality = payload["color_quality"]
    assert quality["total_cells"] == 4
    assert quality["colors"]
    assert isinstance(quality["recommendations"], list)
    if quality["recommendations"]:
        assert {"kind", "title", "candidate_color"} <= set(quality["recommendations"][0])
    assert quality["error_heatmap"].endswith("/mosaic_error_heatmap.png")
    assert quality["source_noise_heatmap"].endswith("/mosaic_source_noise_heatmap.png")


def test_mosaic_api_lists_colors() -> None:
    api = load_api_module()
    client = TestClient(api.app)

    response = client.get("/api/colors")

    assert response.status_code == 200
    colors = response.json()
    assert any(color["lego_name"] == "Black" and color["rgb"] == "000001" for color in colors)
    assert all(not color["lego_name"].startswith("Trans-") for color in colors)


def test_mosaic_api_filters_colors_by_unit_and_finish() -> None:
    api = load_api_module()
    client = TestClient(api.app)

    response = client.get(
        "/api/colors",
        params={"unit_type": "cheese_slope_1x1", "include_transparent": "true"},
    )

    assert response.status_code == 200
    colors = response.json()
    assert any(color["lego_name"] == "Transparent" for color in colors)
    assert any(color["lego_name"] == "Bright Green" for color in colors)
    assert any(color["lego_name"] == "Earth Green" for color in colors)
    assert all(color["unit_type"] == "cheese_slope_1x1" for color in colors)


def test_inventory_csv_compare() -> None:
    mosaic = load_mosaic_module()
    inventory = mosaic.load_inventory_csv_text(
        "unit_type,color_name,rgb,quantity,source,notes\n"
        "round_tile_1x1,Black,05131D,10,test,\n"
        "round_tile_1x1,White,FFFFFF,1,test,\n"
    )

    needs = mosaic.compare_inventory(
        (
            mosaic.MosaicPart(index=1, lego_name="Black", rgb="05131D", count=5),
            mosaic.MosaicPart(index=2, lego_name="White", rgb="FFFFFF", count=3),
        ),
        "round_tile_1x1",
        inventory,
    )

    assert needs[0].status == "ok"
    assert needs[0].missing == 0
    assert needs[1].status == "missing"
    assert needs[1].missing == 2


def test_lenticular_plan_estimates_frame_cells() -> None:
    mosaic = load_mosaic_module()

    plan = mosaic.build_lenticular_plan(
        source_frame_width=4,
        source_frame_height=4,
        unit_type="cheese_slope_1x1",
        frames=2,
        strip_width=1,
        direction="vertical",
        effective_viewing_angle=45,
        left_frame=1,
        right_frame=2,
        odd_columns_frame=1,
    )

    assert plan.cells_per_cycle == 2
    assert plan.cycles == 4
    assert plan.source_frame_width == 4
    assert plan.source_frame_height == 4
    assert plan.physical_build_width == 8
    assert plan.physical_build_height == 4
    assert plan.estimated_cells_by_frame == (16, 16)
    assert round(plan.recommended_horizontal_scale, 3) == 0.707
    assert plan.left_frame == 1
    assert plan.right_frame == 2
    assert plan.odd_columns_frame == 1
    assert plan.even_columns_frame == 2


def test_lenticular_stitched_asset_alternates_vertical_strips(tmp_path: Path) -> None:
    mosaic = load_mosaic_module()
    frame_1_path = tmp_path / "frame_1.png"
    frame_2_path = tmp_path / "frame_2.png"
    Image.new("RGB", (4, 2), (255, 0, 0)).save(frame_1_path)
    Image.new("RGB", (4, 2), (0, 0, 255)).save(frame_2_path)

    result = mosaic.build_lenticular_stitched_asset(
        frame_assets=(
            mosaic.LenticularFrameAsset(1, "red.png", frame_1_path, 4, 2, 1.0),
            mosaic.LenticularFrameAsset(2, "blue.png", frame_2_path, 4, 2, 1.0),
        ),
        output_path=tmp_path / "stitched.png",
        strip_width=1,
        direction="vertical",
        stud_px=1,
        odd_columns_frame=1,
        even_columns_frame=2,
    )

    pixels = Image.open(result.path).convert("RGB")
    assert pixels.size == (8, 2)
    assert pixels.getpixel((0, 0)) == (255, 0, 0)
    assert pixels.getpixel((1, 0)) == (0, 0, 255)
    assert pixels.getpixel((2, 0)) == (255, 0, 0)
    assert pixels.getpixel((3, 0)) == (0, 0, 255)


def test_lenticular_build_map_maps_frames_before_stitching(tmp_path: Path) -> None:
    mosaic = load_mosaic_module()
    frame_1_path = tmp_path / "frame_1.png"
    frame_2_path = tmp_path / "frame_2.png"
    Image.new("RGB", (16, 8), (201, 26, 9)).save(frame_1_path)
    Image.new("RGB", (16, 8), (0, 85, 191)).save(frame_2_path)
    plan = mosaic.build_lenticular_plan(
        source_frame_width=2,
        source_frame_height=1,
        unit_type="cheese_slope_1x1",
        frames=2,
        strip_width=1,
        direction="vertical",
    )

    result = mosaic.generate_lenticular_build_map(
        frame_assets=(
            mosaic.LenticularFrameAsset(1, "red.png", frame_1_path, 16, 8, 1.0),
            mosaic.LenticularFrameAsset(2, "blue.png", frame_2_path, 16, 8, 1.0),
        ),
        output_dir=tmp_path,
        options=mosaic.MosaicOptions(
            target_width=2,
            max_colors=2,
            crop_to_16=False,
            chunk_size=2,
            stud_px=8,
            unit_type="cheese_slope_1x1",
            selected_colors=("Bright Red", "Bright Blue"),
        ),
        plan=plan,
    )

    counts = {part.lego_name: part.count for part in result.parts}
    assert result.width == 4
    assert result.height == 1
    assert counts == {"Bright Blue": 2, "Bright Red": 2}


def test_lenticular_plan_strip_width_counts_physical_cycles() -> None:
    mosaic = load_mosaic_module()

    plan = mosaic.build_lenticular_plan(
        source_frame_width=32,
        source_frame_height=32,
        unit_type="cheese_slope_1x1",
        frames=2,
        strip_width=2,
        direction="vertical",
    )

    assert plan.cells_per_cycle == 4
    assert plan.cycles == 16
    assert plan.physical_build_width == 64
    assert plan.physical_build_height == 32
    assert plan.estimated_cells_by_frame == (1024, 1024)


def test_lenticular_plan_horizontal_doubles_physical_height() -> None:
    mosaic = load_mosaic_module()

    plan = mosaic.build_lenticular_plan(
        source_frame_width=32,
        source_frame_height=32,
        unit_type="cheese_slope_1x1",
        frames=2,
        strip_width=1,
        direction="horizontal",
    )

    assert plan.physical_build_width == 32
    assert plan.physical_build_height == 64
    assert plan.cycles == 32
    assert plan.estimated_cells_by_frame == (1024, 1024)


def test_mosaic_api_returns_lenticular_plan() -> None:
    import base64
    import io

    api = load_api_module()
    client = TestClient(api.app)
    image = Image.new("RGB", (4, 4), (255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    image_data = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

    response = client.post(
        "/api/mosaics",
        json={
            "filename": "lenticular.png",
            "image_data": image_data,
            "target_width": 4,
            "max_colors": 2,
            "crop_to_16": False,
            "edge_enhance": False,
            "detail_enhance": False,
            "chunk_size": 2,
            "stud_px": 8,
            "unit_type": "cheese_slope_1x1",
            "selected_colors": ["White", "Black"],
            "project_mode": "lenticular",
            "lenticular_frames": 2,
            "lenticular_strip_width": 1,
            "lenticular_direction": "vertical",
            "lenticular_effective_viewing_angle": 45,
            "lenticular_left_frame": 1,
            "lenticular_right_frame": 2,
            "lenticular_odd_columns_frame": 1,
            "lenticular_frame_1_filename": "left.png",
            "lenticular_frame_1_image_data": image_data,
            "lenticular_frame_2_filename": "right.png",
            "lenticular_frame_2_image_data": image_data,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["project_mode"] == "lenticular"
    assert payload["lenticular_plan"]["frames"] == 2
    assert payload["lenticular_plan"]["source_frame_width"] == 4
    assert payload["lenticular_plan"]["source_frame_height"] == 4
    assert payload["lenticular_plan"]["physical_build_width"] == 8
    assert payload["lenticular_plan"]["physical_build_height"] == 4
    assert payload["lenticular_plan"]["cells_per_cycle"] == 2
    assert payload["lenticular_plan"]["recommended_horizontal_predistortion_percent"] == 29.3
    assert payload["lenticular_plan"]["odd_columns_frame"] == 1
    assert payload["lenticular_plan"]["even_columns_frame"] == 2
    prepared_frames = payload["lenticular_plan"]["prepared_frames"]
    assert [frame["frame"] for frame in prepared_frames] == [1, 2]
    assert prepared_frames[0]["url"].endswith("/frame_1_predistorted.png")
    assert prepared_frames[1]["url"].endswith("/frame_2_predistorted.png")
    assert prepared_frames[0]["predistortion_percent"] == 29.3
    assert (api.OUTPUT_ROOT / prepared_frames[0]["url"].removeprefix("/outputs/")).exists()
    assert (api.OUTPUT_ROOT / prepared_frames[1]["url"].removeprefix("/outputs/")).exists()
    stitched_preview = payload["lenticular_plan"]["stitched_preview"]
    assert stitched_preview["url"].endswith("/stitched_preview.png")
    assert stitched_preview["odd_columns_frame"] == 1
    assert stitched_preview["even_columns_frame"] == 2
    assert (api.OUTPUT_ROOT / stitched_preview["url"].removeprefix("/outputs/")).exists()
    build_map = payload["lenticular_plan"]["build_map"]
    assert build_map["numbered_mosaic"].endswith("/lenticular_mosaic_numbered.png")
    assert build_map["clean_mosaic"].endswith("/lenticular_mosaic_clean.png")
    assert build_map["orientation_guide"].endswith("/lenticular_orientation_guide.png")
    assert build_map["parts_csv"].endswith("/lenticular_parts_list.csv")
    assert build_map["cell_metadata_csv"].endswith("/lenticular_cell_metadata.csv")
    assert build_map["cell_color_diagnostics_csv"].endswith(
        "/lenticular_cell_color_diagnostics.csv"
    )
    assert build_map["color_mapping_diagnostics_csv"].endswith(
        "/lenticular_color_mapping_diagnostics.csv"
    )
    assert build_map["error_heatmap"].endswith("/lenticular_error_heatmap.png")
    assert build_map["source_noise_heatmap"].endswith("/lenticular_source_noise_heatmap.png")
    assert build_map["build_sheets_pdf"].endswith("/lenticular_build_sheets.pdf")
    assert build_map["unit_type"] == "cheese_slope_1x1"
    assert build_map["width"] == 8
    assert build_map["height"] == 4
    assert build_map["palette_diagnostics"]["available_count"] == 40
    assert build_map["palette_diagnostics"]["used_count"] == build_map["color_count"]
    assert isinstance(build_map["palette_diagnostics"]["warnings"], list)
    assert build_map["color_quality"]["colors"]
    assert build_map["color_quality"]["error_heatmap"].endswith("/lenticular_error_heatmap.png")
    assert build_map["inventory"] is None
    assert build_map["odd_columns_frame"] == 1
    assert build_map["even_columns_frame"] == 2
    assert len(build_map["chunks"]) == 8
    assert build_map["chunks"][0]["url"].endswith("/lenticular_chunk_01_01.png")
    assert (api.OUTPUT_ROOT / build_map["numbered_mosaic"].removeprefix("/outputs/")).exists()
    assert (api.OUTPUT_ROOT / build_map["orientation_guide"].removeprefix("/outputs/")).exists()
    assert (api.OUTPUT_ROOT / build_map["build_sheets_pdf"].removeprefix("/outputs/")).exists()
    assert (api.OUTPUT_ROOT / build_map["chunks"][0]["url"].removeprefix("/outputs/")).exists()
    metadata_path = api.OUTPUT_ROOT / build_map["cell_metadata_csv"].removeprefix("/outputs/")
    assert metadata_path.exists()
    with metadata_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert rows[0]["frame"] == "1"
    assert rows[1]["frame"] == "2"
