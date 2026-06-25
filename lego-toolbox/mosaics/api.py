from __future__ import annotations

import base64
import binascii
import csv
import re
import uuid
from pathlib import Path
from typing import TypedDict, cast

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from mosaic import (
    DEFAULT_COLOR_CATALOG,
    DEFAULT_UNIT_PALETTES,
    LenticularFrameAsset,
    MosaicOptions,
    build_lenticular_plan,
    build_lenticular_stitched_asset,
    compare_inventory,
    generate_lenticular_build_map,
    generate_mosaic,
    load_colors_for_options,
    load_inventory_csv_text,
    load_unit_palette,
    prepare_lenticular_frame_asset,
)
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parents[1]
STATIC_DIR = APP_DIR / "static"
OUTPUT_ROOT = PROJECT_ROOT / "lego-toolbox" / "output" / "mosaics" / "app"
UPLOAD_ROOT = OUTPUT_ROOT / "_uploads"
MAX_IMAGE_BYTES = 10 * 1024 * 1024

app = FastAPI(title="LEGO Mosaic Studio", version="0.1.0")
OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/outputs", StaticFiles(directory=OUTPUT_ROOT), name="outputs")


class ColorQualityRow(TypedDict):
    lego_name: str
    rgb: str
    count: int
    percent: float
    avg_source_rgb: str
    distance_model: str
    avg_distance: float
    max_distance: float
    avg_rgb_distance: float
    rgb_disagreement_cells: int
    avg_source_spread: float
    near_miss_cells: int
    most_common_runner_up: str
    most_common_rgb_runner_up: str


class MosaicRequest(BaseModel):
    filename: str = Field(default="source.png", max_length=160)
    image_data: str
    target_width: int = Field(default=32, ge=1, le=256)
    max_colors: int = Field(default=8, ge=1, le=64)
    crop_to_16: bool = True
    crop_focus_x: float = Field(default=0.5, ge=0, le=1)
    crop_focus_y: float = Field(default=0.5, ge=0, le=1)
    crop_zoom: float = Field(default=1.0, ge=1, le=8)
    edge_enhance: bool = True
    detail_enhance: bool = True
    chunk_size: int = Field(default=16, ge=1, le=64)
    stud_px: int = Field(default=20, ge=8, le=80)
    selected_colors: list[str] = Field(default_factory=list)
    unit_type: str = "cheese_slope_1x1"
    include_transparent: bool = False
    include_special: bool = False
    color_distance_model: str = Field(default="lab", pattern="^(lab|rgb)$")
    inventory_csv: str | None = None
    project_mode: str = "flat"
    lenticular_frames: int = Field(default=2, ge=2, le=8)
    lenticular_strip_width: int = Field(default=1, ge=1, le=8)
    lenticular_direction: str = "vertical"
    lenticular_effective_viewing_angle: float = Field(default=45.0, gt=0, lt=90)
    lenticular_left_frame: int = Field(default=1, ge=1, le=8)
    lenticular_right_frame: int = Field(default=2, ge=1, le=8)
    lenticular_odd_columns_frame: int = Field(default=1, ge=1, le=8)
    lenticular_frame_1_filename: str | None = Field(default=None, max_length=160)
    lenticular_frame_1_image_data: str | None = None
    lenticular_frame_2_filename: str | None = Field(default=None, max_length=160)
    lenticular_frame_2_image_data: str | None = None


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/unit-types")
def unit_types() -> list[dict[str, str]]:
    seen: dict[str, str] = {}
    for color in load_unit_palette(DEFAULT_UNIT_PALETTES):
        seen.setdefault(color.unit_type, color.unit_label)
    return [{"unit_type": unit_type, "unit_label": label} for unit_type, label in seen.items()]


@app.get("/api/colors")
def colors(
    unit_type: str = "cheese_slope_1x1",
    include_transparent: bool = Query(default=False),
    include_special: bool = Query(default=False),
) -> list[dict[str, str | bool | None]]:
    options = MosaicOptions(
        unit_type=unit_type,
        include_transparent=include_transparent,
        include_special=include_special,
    )
    return [
        {
            "lego_name": color.lego_name,
            "rebrickable_name": color.rebrickable_name,
            "rgb": color.hex,
            "unit_type": unit_type,
        }
        for color in load_colors_for_options(options)
    ]


@app.post("/api/mosaics")
def create_mosaic(request: MosaicRequest) -> dict[str, object]:
    image_bytes = _decode_image_data(request.image_data)
    job_id = uuid.uuid4().hex[:12]
    source_name = _safe_source_name(request.filename)
    upload_path = UPLOAD_ROOT / f"{job_id}_{source_name}"
    output_dir = OUTPUT_ROOT / job_id
    upload_path.write_bytes(image_bytes)

    options = MosaicOptions(
        target_width=request.target_width,
        max_colors=request.max_colors,
        crop_to_16=request.crop_to_16,
        crop_focus_x=request.crop_focus_x,
        crop_focus_y=request.crop_focus_y,
        crop_zoom=request.crop_zoom,
        edge_enhance=request.edge_enhance,
        detail_enhance=request.detail_enhance,
        chunk_size=request.chunk_size,
        stud_px=request.stud_px,
        selected_colors=tuple(request.selected_colors),
        unit_type=request.unit_type,
        include_transparent=request.include_transparent,
        include_special=request.include_special,
        color_distance_model=request.color_distance_model,
    )

    try:
        result = generate_mosaic(upload_path, output_dir, options, DEFAULT_COLOR_CATALOG)
        inventory = _build_inventory_response(request, result.parts)
        palette_diagnostics = _build_palette_diagnostics(request, result.parts)
        lenticular_plan = _build_lenticular_response(
            request,
            result.width,
            result.height,
            result.output_dir,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "job_id": job_id,
        "width": result.width,
        "height": result.height,
        "total_pieces": sum(part.count for part in result.parts),
        "unit_type": request.unit_type,
        "inventory": inventory,
        "palette_diagnostics": palette_diagnostics,
        "color_quality": _build_color_quality_response(
            result.color_mapping_diagnostics_path,
            result.error_heatmap_path,
            result.source_noise_heatmap_path,
        ),
        "project_mode": request.project_mode,
        "lenticular_plan": lenticular_plan,
        "parts": [
            {
                "index": part.index,
                "lego_name": part.lego_name,
                "rgb": part.rgb,
                "count": part.count,
            }
            for part in result.parts
        ],
        "files": {
            "numbered_mosaic": _output_url(result.numbered_mosaic_path),
            "clean_mosaic": _output_url(result.clean_mosaic_path),
            "palette": _output_url(result.palette_path),
            "build_sheets_pdf": _output_url(result.build_sheets_pdf_path),
            "parts_csv": _output_url(result.parts_csv_path),
            "cell_color_diagnostics_csv": _output_url(result.cell_color_diagnostics_path),
            "color_mapping_diagnostics_csv": _output_url(result.color_mapping_diagnostics_path),
            "error_heatmap": _output_url(result.error_heatmap_path),
            "source_noise_heatmap": _output_url(result.source_noise_heatmap_path),
            "manifest": _output_url(result.manifest_path),
            "chunks": [
                {
                    "row": chunk.row,
                    "col": chunk.col,
                    "url": _output_url(chunk.path),
                }
                for chunk in result.chunks
            ],
        },
    }


def _decode_image_data(value: str) -> bytes:
    payload = value.split(",", 1)[1] if "," in value[:80] else value
    try:
        image_bytes = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Image data must be valid base64.") from exc
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Image data is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 10 MB local limit.")
    return image_bytes


def _safe_source_name(filename: str) -> str:
    name = Path(filename or "source.png").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return cleaned or "source.png"


def _output_url(path: Path) -> str:
    relative = path.relative_to(OUTPUT_ROOT)
    return "/outputs/" + relative.as_posix()


def _build_inventory_response(
    request: MosaicRequest,
    parts: tuple,
) -> dict[str, object] | None:
    if not request.inventory_csv:
        return None

    inventory_items = load_inventory_csv_text(request.inventory_csv)
    needs = compare_inventory(parts, request.unit_type, inventory_items)
    total_needed = sum(need.needed for need in needs)
    total_available_for_needed_colors = sum(min(need.needed, need.available) for need in needs)
    total_missing = sum(need.missing for need in needs)
    return {
        "summary": {
            "total_needed": total_needed,
            "total_available_for_needed_colors": total_available_for_needed_colors,
            "total_missing": total_missing,
            "missing_color_count": sum(1 for need in needs if need.missing > 0),
        },
        "needs": [
            {
                "unit_type": need.unit_type,
                "color_name": need.color_name,
                "rgb": need.rgb,
                "needed": need.needed,
                "available": need.available,
                "missing": need.missing,
                "status": need.status,
            }
            for need in needs
        ],
    }


def _build_lenticular_response(
    request: MosaicRequest,
    width: int,
    height: int,
    output_dir: Path,
) -> dict[str, object] | None:
    if request.project_mode != "lenticular":
        return None

    plan = build_lenticular_plan(
        source_frame_width=width,
        source_frame_height=height,
        unit_type=request.unit_type,
        frames=request.lenticular_frames,
        strip_width=request.lenticular_strip_width,
        direction=request.lenticular_direction,
        effective_viewing_angle=request.lenticular_effective_viewing_angle,
        left_frame=request.lenticular_left_frame,
        right_frame=request.lenticular_right_frame,
        odd_columns_frame=request.lenticular_odd_columns_frame,
    )
    prepared_frame_assets = _prepare_lenticular_frame_assets(
        request,
        plan,
        output_dir,
        width,
        height,
    )
    stitched_preview_asset = None
    build_map_asset = None
    if {plan.odd_columns_frame, plan.even_columns_frame}.issubset(
        {asset.frame for asset in prepared_frame_assets}
    ):
        stitched = build_lenticular_stitched_asset(
            frame_assets=prepared_frame_assets,
            output_path=output_dir / "stitched_preview.png",
            strip_width=plan.strip_width,
            direction=plan.direction,
            stud_px=request.stud_px,
            odd_columns_frame=plan.odd_columns_frame,
            even_columns_frame=plan.even_columns_frame,
        )
        stitched_preview_asset = {
            "url": _output_url(stitched.path),
            "width": stitched.width,
            "height": stitched.height,
            "strip_width": stitched.strip_width,
            "direction": stitched.direction,
            "odd_columns_frame": plan.odd_columns_frame,
            "even_columns_frame": plan.even_columns_frame,
        }
        build_map = generate_lenticular_build_map(
            frame_assets=prepared_frame_assets,
            output_dir=output_dir,
            options=MosaicOptions(
                target_width=request.target_width,
                max_colors=request.max_colors,
                crop_to_16=request.crop_to_16,
                crop_focus_x=request.crop_focus_x,
                crop_focus_y=request.crop_focus_y,
                crop_zoom=request.crop_zoom,
                edge_enhance=request.edge_enhance,
                detail_enhance=request.detail_enhance,
                chunk_size=request.chunk_size,
                stud_px=request.stud_px,
                selected_colors=tuple(request.selected_colors),
                unit_type=request.unit_type,
                include_transparent=request.include_transparent,
                include_special=request.include_special,
                color_distance_model=request.color_distance_model,
            ),
            plan=plan,
            color_catalog_path=DEFAULT_COLOR_CATALOG,
        )
        build_map_asset = {
            "numbered_mosaic": _output_url(build_map.numbered_mosaic_path),
            "clean_mosaic": _output_url(build_map.clean_mosaic_path),
            "orientation_guide": _output_url(build_map.orientation_guide_path),
            "parts_csv": _output_url(build_map.parts_csv_path),
            "cell_metadata_csv": _output_url(build_map.cell_metadata_csv_path),
            "cell_color_diagnostics_csv": _output_url(build_map.cell_color_diagnostics_path),
            "color_mapping_diagnostics_csv": _output_url(build_map.color_mapping_diagnostics_path),
            "error_heatmap": _output_url(build_map.error_heatmap_path),
            "source_noise_heatmap": _output_url(build_map.source_noise_heatmap_path),
            "build_sheets_pdf": _output_url(build_map.build_sheets_pdf_path),
            "width": build_map.width,
            "height": build_map.height,
            "unit_type": build_map.unit_type,
            "total_pieces": sum(part.count for part in build_map.parts),
            "color_count": len(build_map.parts),
            "palette_diagnostics": _build_palette_diagnostics(request, build_map.parts),
            "color_quality": _build_color_quality_response(
                build_map.color_mapping_diagnostics_path,
                build_map.error_heatmap_path,
                build_map.source_noise_heatmap_path,
            ),
            "inventory": _build_inventory_response(request, build_map.parts),
            "odd_columns_frame": build_map.odd_columns_frame,
            "even_columns_frame": build_map.even_columns_frame,
            "chunks": [
                {
                    "row": chunk.row,
                    "col": chunk.col,
                    "url": _output_url(chunk.path),
                }
                for chunk in build_map.chunks
            ],
            "parts": [
                {
                    "index": part.index,
                    "lego_name": part.lego_name,
                    "rgb": part.rgb,
                    "count": part.count,
                }
                for part in build_map.parts
            ],
        }
    return {
        "source_frame_width": plan.source_frame_width,
        "source_frame_height": plan.source_frame_height,
        "physical_build_width": plan.physical_build_width,
        "physical_build_height": plan.physical_build_height,
        "frames": plan.frames,
        "strip_width": plan.strip_width,
        "direction": plan.direction,
        "effective_viewing_angle": plan.effective_viewing_angle,
        "recommended_horizontal_scale": plan.recommended_horizontal_scale,
        "left_frame": plan.left_frame,
        "right_frame": plan.right_frame,
        "odd_columns_frame": plan.odd_columns_frame,
        "even_columns_frame": plan.even_columns_frame,
        "recommended_horizontal_predistortion_percent": round(
            (1 - plan.recommended_horizontal_scale) * 100,
            1,
        ),
        "cells_per_cycle": plan.cells_per_cycle,
        "cycles": plan.cycles,
        "estimated_cells_by_frame": list(plan.estimated_cells_by_frame),
        "prepared_frames": [_lenticular_frame_response(asset) for asset in prepared_frame_assets],
        "stitched_preview": stitched_preview_asset,
        "build_map": build_map_asset,
        "warnings": list(plan.warnings),
    }


def _prepare_lenticular_frame_assets(
    request: MosaicRequest,
    plan,
    output_dir: Path,
    width: int,
    height: int,
) -> list[LenticularFrameAsset]:
    assets = []
    uploads = (
        (1, request.lenticular_frame_1_filename, request.lenticular_frame_1_image_data),
        (2, request.lenticular_frame_2_filename, request.lenticular_frame_2_image_data),
    )
    for frame, filename, image_data in uploads:
        if not image_data:
            continue

        source_name = _safe_source_name(filename or f"frame_{frame}.png")
        source_path = output_dir / f"frame_{frame}_source_{source_name}"
        source_path.write_bytes(_decode_image_data(image_data))
        asset = prepare_lenticular_frame_asset(
            image_path=source_path,
            output_path=output_dir / f"frame_{frame}_predistorted.png",
            frame=frame,
            source_filename=source_name,
            output_width=width,
            output_height=height,
            stud_px=request.stud_px,
            horizontal_scale=plan.recommended_horizontal_scale,
            crop_focus_x=request.crop_focus_x,
            crop_focus_y=request.crop_focus_y,
            crop_zoom=request.crop_zoom,
        )
        assets.append(asset)
    return assets


def _build_palette_diagnostics(
    request: MosaicRequest,
    parts: tuple,
) -> dict[str, object]:
    available_options = MosaicOptions(
        unit_type=request.unit_type,
        include_transparent=request.include_transparent,
        include_special=request.include_special,
    )
    available_palette = load_colors_for_options(available_options)
    selected = set(request.selected_colors)
    working_palette = (
        tuple(color for color in available_palette if color.lego_name in selected)
        if selected
        else available_palette
    )
    used_names = {part.lego_name for part in parts}
    working_names = {color.lego_name for color in working_palette}
    available_names = {color.lego_name for color in available_palette}
    warnings = []

    if len(available_palette) < 12:
        warnings.append(
            "This unit type has a limited default palette; "
            "source colors may be heavily approximated."
        )
    if selected and not working_palette:
        warnings.append("No selected colors matched the available palette.")
    if selected - available_names:
        missing = ", ".join(sorted(selected - available_names))
        warnings.append(f"Selected colors not available for this unit type: {missing}.")
    tiny_parts = [part for part in parts if part.count / max(1, sum(p.count for p in parts)) < 0.01]
    if tiny_parts:
        names = ", ".join(part.lego_name for part in tiny_parts[:4])
        warnings.append(f"Some colors are used under 1% of the build: {names}.")

    return {
        "unit_type": request.unit_type,
        "include_transparent": request.include_transparent,
        "include_special": request.include_special,
        "max_colors": request.max_colors,
        "available_count": len(available_palette),
        "working_count": len(working_palette),
        "used_count": len(parts),
        "available_palette": [_palette_color_response(color) for color in available_palette],
        "working_palette": [_palette_color_response(color) for color in working_palette],
        "used_palette": [
            {
                "lego_name": part.lego_name,
                "rgb": part.rgb,
                "count": part.count,
            }
            for part in parts
        ],
        "available_not_considered": [
            _palette_color_response(color)
            for color in available_palette
            if color.lego_name not in working_names
        ],
        "considered_not_used": [
            _palette_color_response(color)
            for color in working_palette
            if color.lego_name not in used_names
        ],
        "warnings": warnings,
    }


def _build_color_quality_response(
    color_mapping_path: Path,
    error_heatmap_path: Path,
    source_noise_heatmap_path: Path,
) -> dict[str, object]:
    rows: list[ColorQualityRow] = []
    with color_mapping_path.open(newline="", encoding="utf-8") as csv_file:
        for csv_row in csv.DictReader(csv_file):
            item: ColorQualityRow = {
                "lego_name": csv_row["lego_name"],
                "rgb": csv_row["rgb"],
                "count": int(csv_row["count"]),
                "percent": float(csv_row["percent"]),
                "avg_source_rgb": csv_row["avg_source_rgb"],
                "distance_model": csv_row.get("distance_model", "rgb"),
                "avg_distance": float(csv_row["avg_distance"]),
                "max_distance": float(csv_row["max_distance"]),
                "avg_rgb_distance": float(
                    csv_row.get("avg_rgb_distance") or csv_row["avg_distance"]
                ),
                "rgb_disagreement_cells": int(csv_row.get("rgb_disagreement_cells") or 0),
                "avg_source_spread": float(csv_row["avg_source_spread"]),
                "near_miss_cells": int(csv_row["near_miss_cells"]),
                "most_common_runner_up": csv_row["most_common_runner_up"],
                "most_common_rgb_runner_up": csv_row.get(
                    "most_common_rgb_runner_up",
                    csv_row["most_common_runner_up"],
                ),
            }
            rows.append(item)

    total_cells = sum(row["count"] for row in rows)
    warnings = []
    recommendations = _build_color_quality_recommendations(rows)
    for row in rows:
        if row["count"] < 8 or row["percent"] < 1:
            warnings.append(
                f"{row['lego_name']} is used in only {row['count']} cells ({row['percent']:.2f}%)."
            )
        high_distance_threshold = 18 if row["distance_model"] == "lab" else 80
        if row["avg_distance"] >= high_distance_threshold:
            warnings.append(
                f"{row['lego_name']} has high average color distance ({row['avg_distance']:.1f})."
            )
        if row["rgb_disagreement_cells"] > max(2, row["count"] * 0.2):
            warnings.append(
                f"{row['lego_name']} often differs from RGB matching; "
                f"common RGB choice is {row['most_common_rgb_runner_up']}."
            )
        if row["avg_source_spread"] >= 45:
            warnings.append(
                f"{row['lego_name']} represents noisy source cells "
                f"(average spread {row['avg_source_spread']:.1f})."
            )
        if row["near_miss_cells"] > max(2, row["count"] * 0.25):
            warnings.append(
                f"{row['lego_name']} has many near-miss cells; "
                f"common alternate is {row['most_common_runner_up']}."
            )

    return {
        "total_cells": total_cells,
        "distance_model": rows[0]["distance_model"] if rows else "lab",
        "colors": rows,
        "warnings": warnings,
        "recommendations": recommendations,
        "error_heatmap": _output_url(error_heatmap_path),
        "source_noise_heatmap": _output_url(source_noise_heatmap_path),
    }


def _build_color_quality_recommendations(rows: list[ColorQualityRow]) -> list[dict[str, object]]:
    recommendations: list[dict[str, object]] = []
    for row in rows:
        count = int(row["count"])
        percent = float(row["percent"])
        avg_distance = float(row["avg_distance"])
        max_distance = float(row["max_distance"])
        avg_source_spread = float(row["avg_source_spread"])
        near_miss_cells = int(row["near_miss_cells"])
        rgb_disagreement_cells = int(row["rgb_disagreement_cells"])
        distance_threshold = 18 if row["distance_model"] == "lab" else 80

        if count < 8 or percent < 1:
            recommendations.append(
                _color_recommendation(
                    row,
                    "tiny-use",
                    "Review tiny-use color",
                    (
                        f"Used in only {count} cells ({percent:.2f}%). "
                        "This may be a low-value accent unless it marks important detail."
                    ),
                    "Consider collapsing into the active runner-up if the detail is not important.",
                    int(100 - min(percent, 10) * 5),
                )
            )
        if avg_distance >= distance_threshold or max_distance >= distance_threshold * 1.8:
            recommendations.append(
                _color_recommendation(
                    row,
                    "high-distance",
                    "Inspect weak match",
                    (
                        f"Average distance is {avg_distance:.1f} and max distance is "
                        f"{max_distance:.1f}."
                    ),
                    (
                        "Try enabling nearby colors, transparent/special colors, "
                        "or a different unit palette."
                    ),
                    int(avg_distance * 3),
                )
            )
        if avg_source_spread >= 45:
            recommendations.append(
                _color_recommendation(
                    row,
                    "noisy-source",
                    "Inspect noisy source cells",
                    (
                        f"Average source spread is {avg_source_spread:.1f}; cells mapped here "
                        "may contain mixed source colors."
                    ),
                    "Review the source noise heatmap before deciding whether this is real detail.",
                    int(avg_source_spread * 2),
                )
            )
        if near_miss_cells > max(2, count * 0.25):
            near_miss_ratio = near_miss_cells / max(1, count)
            recommendations.append(
                _color_recommendation(
                    row,
                    "near-miss",
                    "Compare near-miss color",
                    (
                        f"{near_miss_cells} cells have a close alternate match. "
                        f"Common alternate: {row['most_common_runner_up']}."
                    ),
                    f"Compare against {row['most_common_runner_up']} before changing the palette.",
                    int(30 + min(near_miss_ratio, 1) * 25),
                )
            )
        if rgb_disagreement_cells > max(2, count * 0.2):
            recommendations.append(
                _color_recommendation(
                    row,
                    "model-disagreement",
                    "Compare Lab vs RGB",
                    (
                        f"{rgb_disagreement_cells} cells differ from RGB matching. "
                        f"Common RGB choice: {row['most_common_rgb_runner_up']}."
                    ),
                    (
                        "Switch to RGB distance for a comparison render if "
                        f"{row['lego_name']} looks odd."
                    ),
                    int(rgb_disagreement_cells * 3),
                )
            )

    recommendations.sort(key=lambda item: (-cast(int, item["severity"]), str(item["lego_name"])))
    return recommendations[:8]


def _color_recommendation(
    row: ColorQualityRow,
    kind: str,
    title: str,
    reason: str,
    suggestion: str,
    severity: int,
) -> dict[str, object]:
    return {
        "kind": kind,
        "title": title,
        "lego_name": row["lego_name"],
        "rgb": row["rgb"],
        "count": row["count"],
        "percent": row["percent"],
        "reason": reason,
        "suggestion": suggestion,
        "candidate_color": row["most_common_runner_up"],
        "candidate_rgb_color": row["most_common_rgb_runner_up"],
        "severity": min(max(severity, 1), 999),
    }


def _palette_color_response(color) -> dict[str, str | None]:
    return {
        "lego_name": color.lego_name,
        "rgb": color.hex,
        "rebrickable_name": color.rebrickable_name,
    }


def _lenticular_frame_response(asset: LenticularFrameAsset) -> dict[str, object]:
    predistortion_percent = round((1 - asset.horizontal_scale) * 100, 1)
    return {
        "frame": asset.frame,
        "source_filename": asset.source_filename,
        "url": _output_url(asset.path),
        "width": asset.width,
        "height": asset.height,
        "horizontal_scale": asset.horizontal_scale,
        "predistortion_percent": predistortion_percent,
    }
