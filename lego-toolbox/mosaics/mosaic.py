from __future__ import annotations

import csv
import json
import math
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from io import StringIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, JpegImagePlugin

_ = JpegImagePlugin

DEFAULT_COLOR_CATALOG = Path(__file__).resolve().parent / "data" / "available_colors.csv"
DEFAULT_UNIT_PALETTES = Path(__file__).resolve().parent / "data" / "unit_palettes.csv"


@dataclass(frozen=True)
class LegoColor:
    lego_name: str
    rgb: tuple[int, int, int]
    rebrickable_name: str | None = None

    @property
    def hex(self) -> str:
        return f"{self.rgb[0]:02X}{self.rgb[1]:02X}{self.rgb[2]:02X}"


@dataclass(frozen=True)
class UnitPaletteColor:
    unit_type: str
    unit_label: str
    part_name: str
    color_name: str
    rgb: tuple[int, int, int]
    finish: str
    available_by_default: bool
    rebrickable_name: str | None = None
    notes: str | None = None

    @property
    def hex(self) -> str:
        return f"{self.rgb[0]:02X}{self.rgb[1]:02X}{self.rgb[2]:02X}"


@dataclass(frozen=True)
class MosaicOptions:
    target_width: int = 32
    max_colors: int = 8
    crop_to_16: bool = True
    crop_focus_x: float = 0.5
    crop_focus_y: float = 0.5
    crop_zoom: float = 1.0
    edge_enhance: bool = True
    detail_enhance: bool = True
    chunk_size: int = 16
    stud_px: int = 20
    random_state: int = 42
    selected_colors: tuple[str, ...] = ()
    unit_type: str = "cheese_slope_1x1"
    include_transparent: bool = False
    include_special: bool = False
    color_distance_model: str = "lab"


@dataclass(frozen=True)
class MosaicPart:
    index: int
    lego_name: str
    rgb: str
    count: int


@dataclass(frozen=True)
class InventoryItem:
    unit_type: str
    color_name: str
    rgb: str
    quantity: int
    source: str | None = None
    notes: str | None = None


@dataclass(frozen=True)
class InventoryNeed:
    unit_type: str
    color_name: str
    rgb: str
    needed: int
    available: int
    missing: int
    status: str


@dataclass(frozen=True)
class LenticularPlan:
    frames: int
    strip_width: int
    direction: str
    effective_viewing_angle: float
    recommended_horizontal_scale: float
    left_frame: int
    right_frame: int
    odd_columns_frame: int
    even_columns_frame: int
    cells_per_cycle: int
    cycles: int
    estimated_cells_by_frame: tuple[int, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class LenticularFrameAsset:
    frame: int
    source_filename: str
    path: Path
    width: int
    height: int
    horizontal_scale: float


@dataclass(frozen=True)
class LenticularStitchedAsset:
    path: Path
    width: int
    height: int
    strip_width: int
    direction: str


@dataclass(frozen=True)
class LenticularBuildMapAsset:
    numbered_mosaic_path: Path
    clean_mosaic_path: Path
    orientation_guide_path: Path
    parts_csv_path: Path
    cell_metadata_csv_path: Path
    cell_color_diagnostics_path: Path
    color_mapping_diagnostics_path: Path
    error_heatmap_path: Path
    source_noise_heatmap_path: Path
    build_sheets_pdf_path: Path
    width: int
    height: int
    parts: tuple[MosaicPart, ...]
    unit_type: str
    odd_columns_frame: int
    even_columns_frame: int
    chunks: tuple[MosaicChunk, ...]


@dataclass(frozen=True)
class MosaicChunk:
    row: int
    col: int
    path: Path


@dataclass(frozen=True)
class MosaicResult:
    output_dir: Path
    width: int
    height: int
    parts: tuple[MosaicPart, ...]
    numbered_mosaic_path: Path
    clean_mosaic_path: Path
    palette_path: Path
    build_sheets_pdf_path: Path
    parts_csv_path: Path
    cell_color_diagnostics_path: Path
    color_mapping_diagnostics_path: Path
    error_heatmap_path: Path
    source_noise_heatmap_path: Path
    manifest_path: Path
    chunks: tuple[MosaicChunk, ...]


def load_color_catalog(path: Path = DEFAULT_COLOR_CATALOG) -> tuple[LegoColor, ...]:
    colors: list[LegoColor] = []
    with path.open(newline="", encoding="utf-8") as csv_file:
        for row in csv.DictReader(csv_file):
            colors.append(
                LegoColor(
                    lego_name=row["lego_name"],
                    rebrickable_name=row.get("rebrickable_name") or None,
                    rgb=_parse_hex_rgb(row["rgb"]),
                )
            )
    return tuple(colors)


def load_unit_palette(path: Path = DEFAULT_UNIT_PALETTES) -> tuple[UnitPaletteColor, ...]:
    colors: list[UnitPaletteColor] = []
    with path.open(newline="", encoding="utf-8") as csv_file:
        for row in csv.DictReader(csv_file):
            colors.append(
                UnitPaletteColor(
                    unit_type=row["unit_type"],
                    unit_label=row["unit_label"],
                    part_name=row["part_name"],
                    color_name=row["color_name"],
                    rebrickable_name=row.get("rebrickable_name") or None,
                    rgb=_parse_hex_rgb(row["rgb"]),
                    finish=row["finish"],
                    available_by_default=_parse_bool(row["available_by_default"]),
                    notes=row.get("notes") or None,
                )
            )
    return tuple(colors)


def _open_source_image(path: Path) -> Image.Image:
    image = Image.open(path)
    if image.mode in {"RGBA", "LA"} or "transparency" in image.info:
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, "white")
        background.alpha_composite(rgba)
        return background.convert("RGB")
    return image.convert("RGB")


def load_colors_for_options(
    options: MosaicOptions,
    unit_palette_path: Path = DEFAULT_UNIT_PALETTES,
) -> tuple[LegoColor, ...]:
    unit_colors = [
        color
        for color in load_unit_palette(unit_palette_path)
        if color.unit_type == options.unit_type
        and (
            color.available_by_default
            or (options.include_transparent and color.finish == "transparent")
            or (options.include_special and color.finish not in {"opaque", "transparent"})
        )
    ]
    if not unit_colors:
        return load_color_catalog(DEFAULT_COLOR_CATALOG)
    return tuple(
        LegoColor(
            lego_name=color.color_name,
            rebrickable_name=color.rebrickable_name,
            rgb=color.rgb,
        )
        for color in unit_colors
    )


def load_inventory_csv_text(csv_text: str) -> tuple[InventoryItem, ...]:
    items: list[InventoryItem] = []
    reader = csv.DictReader(StringIO(csv_text))
    required = {"unit_type", "color_name", "rgb", "quantity"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        missing = ", ".join(sorted(required - set(reader.fieldnames or [])))
        raise ValueError(f"Inventory CSV is missing required columns: {missing}")

    for row in reader:
        quantity = int(row["quantity"])
        if quantity < 0:
            raise ValueError("Inventory quantities must be zero or greater.")
        items.append(
            InventoryItem(
                unit_type=row["unit_type"],
                color_name=row["color_name"],
                rgb=row["rgb"].strip().lstrip("#").upper(),
                quantity=quantity,
                source=row.get("source") or None,
                notes=row.get("notes") or None,
            )
        )
    return tuple(items)


def compare_inventory(
    parts: Iterable[MosaicPart],
    unit_type: str,
    inventory_items: Iterable[InventoryItem],
) -> tuple[InventoryNeed, ...]:
    available_by_color: Counter[tuple[str, str]] = Counter()
    for item in inventory_items:
        if item.unit_type != unit_type:
            continue
        available_by_color[(item.color_name, item.rgb)] += item.quantity

    needs: list[InventoryNeed] = []
    for part in parts:
        available = available_by_color[(part.lego_name, part.rgb)]
        missing = max(0, part.count - available)
        needs.append(
            InventoryNeed(
                unit_type=unit_type,
                color_name=part.lego_name,
                rgb=part.rgb,
                needed=part.count,
                available=available,
                missing=missing,
                status="ok" if missing == 0 else "missing",
            )
        )
    return tuple(needs)


def build_lenticular_plan(
    width: int,
    height: int,
    unit_type: str,
    frames: int,
    strip_width: int,
    direction: str,
    effective_viewing_angle: float = 45.0,
    left_frame: int = 1,
    right_frame: int = 2,
    odd_columns_frame: int = 1,
) -> LenticularPlan:
    if frames < 2:
        raise ValueError("Lenticular mode needs at least two frames.")
    if strip_width < 1:
        raise ValueError("Lenticular strip width must be at least 1.")
    if direction not in {"vertical", "horizontal"}:
        raise ValueError("Lenticular direction must be vertical or horizontal.")
    if not 0 < effective_viewing_angle < 90:
        raise ValueError("Effective viewing angle must be between 0 and 90 degrees.")
    if left_frame < 1 or left_frame > frames:
        raise ValueError("Left frame must be within the frame count.")
    if right_frame < 1 or right_frame > frames:
        raise ValueError("Right frame must be within the frame count.")
    if left_frame == right_frame:
        raise ValueError("Left and right frames must be different.")
    if odd_columns_frame < 1 or odd_columns_frame > frames:
        raise ValueError("Odd-columns frame must be within the frame count.")

    axis_length = width if direction == "vertical" else height
    cross_axis_length = height if direction == "vertical" else width
    cells_per_cycle = frames * strip_width
    cycles = math.ceil(axis_length / cells_per_cycle)
    counts = [0 for _ in range(frames)]
    recommended_horizontal_scale = math.cos(math.radians(effective_viewing_angle))
    even_columns_frame = right_frame if odd_columns_frame == left_frame else left_frame

    for axis_index in range(axis_length):
        frame_index = (axis_index // strip_width) % frames
        counts[frame_index] += cross_axis_length

    warnings = []
    if unit_type != "cheese_slope_1x1":
        warnings.append("Cheese slopes are the expected unit type for lenticular planning.")
    if direction == "vertical":
        warnings.append(
            f"Odd columns are assigned to frame {odd_columns_frame}; even columns are assigned "
            f"to frame {even_columns_frame}."
        )
        warnings.append(
            "Pre-distort each source view horizontally into its target view grid before stitching; "
            f"{recommended_horizontal_scale:.0%} is the current angle-based starting point."
        )
    else:
        warnings.append("Horizontal strip direction may need vertical pre-distortion instead.")
    if axis_length % cells_per_cycle != 0:
        warnings.append("The selected size does not divide evenly into complete lenticular cycles.")
    warnings.append(
        "Horizontal pre-distortion is a calibration heuristic based on an average viewing angle, "
        "not a single perfect straight-on view."
    )
    warnings.append(
        "The build map stitches independently mapped frame grids; it does not sample the "
        "combined preview."
    )

    return LenticularPlan(
        frames=frames,
        strip_width=strip_width,
        direction=direction,
        effective_viewing_angle=effective_viewing_angle,
        recommended_horizontal_scale=recommended_horizontal_scale,
        left_frame=left_frame,
        right_frame=right_frame,
        odd_columns_frame=odd_columns_frame,
        even_columns_frame=even_columns_frame,
        cells_per_cycle=cells_per_cycle,
        cycles=cycles,
        estimated_cells_by_frame=tuple(counts),
        warnings=tuple(warnings),
    )


def prepare_lenticular_frame_asset(
    image_path: Path,
    output_path: Path,
    frame: int,
    source_filename: str,
    output_width: int,
    output_height: int,
    stud_px: int,
    horizontal_scale: float,
    crop_focus_x: float,
    crop_focus_y: float,
    crop_zoom: float,
) -> LenticularFrameAsset:
    if output_width < 1 or output_height < 1:
        raise ValueError("Lenticular frame output dimensions must be at least 1 stud.")
    if stud_px < 1:
        raise ValueError("Lenticular frame pixel scale must be at least 1.")
    if not 0 < horizontal_scale <= 1:
        raise ValueError("Lenticular horizontal scale must be between 0 and 1.")

    output_size = (output_width * stud_px, output_height * stud_px)
    source = _open_source_image(image_path)
    composed = _compose_image(source, crop_focus_x, crop_focus_y, crop_zoom)
    sampling_size = (max(1, round(output_size[0] / horizontal_scale)), output_size[1])
    sampled = _cover_resize(composed, sampling_size, crop_focus_x, crop_focus_y)
    predistorted = sampled.resize(
        output_size,
        resample=Image.Resampling.BICUBIC,
    )
    predistorted.save(output_path)
    return LenticularFrameAsset(
        frame=frame,
        source_filename=source_filename,
        path=output_path,
        width=output_size[0],
        height=output_size[1],
        horizontal_scale=horizontal_scale,
    )


def build_lenticular_stitched_asset(
    frame_assets: Iterable[LenticularFrameAsset],
    output_path: Path,
    strip_width: int,
    direction: str,
    stud_px: int,
    odd_columns_frame: int,
    even_columns_frame: int,
) -> LenticularStitchedAsset:
    assets_by_frame = {asset.frame: asset for asset in frame_assets}
    required_frames = {odd_columns_frame, even_columns_frame}
    if not required_frames.issubset(assets_by_frame):
        missing = ", ".join(str(frame) for frame in sorted(required_frames - set(assets_by_frame)))
        raise ValueError(f"Missing pre-distorted lenticular view asset(s): {missing}")
    if strip_width < 1:
        raise ValueError("Lenticular strip width must be at least 1.")
    if direction not in {"vertical", "horizontal"}:
        raise ValueError("Lenticular direction must be vertical or horizontal.")
    if stud_px < 1:
        raise ValueError("Lenticular pixel scale must be at least 1.")

    odd_image = Image.open(assets_by_frame[odd_columns_frame].path).convert("RGB")
    even_image = Image.open(assets_by_frame[even_columns_frame].path).convert("RGB")
    if odd_image.size != even_image.size:
        raise ValueError("Pre-distorted lenticular view assets must have the same dimensions.")

    width, height = odd_image.size
    strip_px = strip_width * stud_px
    output_size = (width * 2, height) if direction == "vertical" else (width, height * 2)
    stitched = Image.new("RGB", output_size, "white")
    axis_length = width if direction == "vertical" else height
    output_axis_start = 0

    for axis_start in range(0, axis_length, strip_px):
        axis_end = min(axis_start + strip_px, axis_length)
        segment_length = axis_end - axis_start
        source_box = (
            (axis_start, 0, axis_end, height)
            if direction == "vertical"
            else (0, axis_start, width, axis_end)
        )
        for source in (odd_image, even_image):
            paste_box = (
                (output_axis_start, 0, output_axis_start + segment_length, height)
                if direction == "vertical"
                else (0, output_axis_start, width, output_axis_start + segment_length)
            )
            stitched.paste(source.crop(source_box), paste_box)
            output_axis_start += segment_length

    stitched.save(output_path)
    return LenticularStitchedAsset(
        path=output_path,
        width=stitched.width,
        height=stitched.height,
        strip_width=strip_width,
        direction=direction,
    )


def generate_lenticular_build_map(
    frame_assets: Iterable[LenticularFrameAsset],
    output_dir: Path,
    options: MosaicOptions,
    plan: LenticularPlan,
    color_catalog_path: Path = DEFAULT_COLOR_CATALOG,
) -> LenticularBuildMapAsset:
    _validate_options(options)
    colors = _colors_for_generation(options, color_catalog_path)
    if not colors:
        raise ValueError("No LEGO colors are available for this lenticular build map.")

    frame_pixels, source_frame_pixels, source_frame_spreads = _map_lenticular_frames_to_lego(
        frame_assets,
        options,
        plan,
        colors,
    )
    mosaic_pixels = _stitch_lenticular_frame_pixels(frame_pixels, plan)
    source_pixels = _stitch_lenticular_frame_pixels(source_frame_pixels, plan)
    source_spread = _stitch_lenticular_frame_spreads(source_frame_spreads, plan)
    parts = _build_parts(mosaic_pixels, colors)
    color_indices = {part.rgb: part.index for part in parts}

    output_dir.mkdir(parents=True, exist_ok=True)
    numbered_path = output_dir / "lenticular_mosaic_numbered.png"
    clean_path = output_dir / "lenticular_mosaic_clean.png"
    orientation_guide_path = output_dir / "lenticular_orientation_guide.png"
    parts_csv_path = output_dir / "lenticular_parts_list.csv"
    cell_metadata_path = output_dir / "lenticular_cell_metadata.csv"
    (
        cell_color_diagnostics_path,
        color_mapping_diagnostics_path,
        error_heatmap_path,
        source_noise_heatmap_path,
    ) = _write_color_quality_outputs(
        source_pixels,
        mosaic_pixels,
        colors,
        output_dir,
        "lenticular",
        source_spread,
        options.color_distance_model,
    )
    build_sheets_path = output_dir / "lenticular_build_sheets.pdf"

    _render_mosaic(mosaic_pixels, color_indices, numbered_path, options.stud_px, numbered=True)
    _add_lenticular_build_overlay(numbered_path, plan, options.stud_px)
    _render_mosaic(mosaic_pixels, color_indices, clean_path, options.stud_px, numbered=False)
    _render_lenticular_orientation_guide(
        width=mosaic_pixels.shape[1],
        height=mosaic_pixels.shape[0],
        plan=plan,
        output_path=orientation_guide_path,
        stud_px=options.stud_px,
    )
    _write_parts_csv(parts, parts_csv_path)
    _write_lenticular_cell_metadata_csv(
        mosaic_pixels,
        cell_metadata_path,
        plan,
    )
    chunks = _render_chunks(
        mosaic_pixels,
        color_indices,
        output_dir,
        options,
        filename_prefix="lenticular_chunk",
    )
    for chunk in chunks:
        _add_lenticular_build_overlay(
            chunk.path,
            plan,
            options.stud_px,
            row_offset=(chunk.row - 1) * options.chunk_size,
            col_offset=(chunk.col - 1) * options.chunk_size,
        )

    height, width, _ = mosaic_pixels.shape
    result = LenticularBuildMapAsset(
        numbered_mosaic_path=numbered_path,
        clean_mosaic_path=clean_path,
        orientation_guide_path=orientation_guide_path,
        parts_csv_path=parts_csv_path,
        cell_metadata_csv_path=cell_metadata_path,
        cell_color_diagnostics_path=cell_color_diagnostics_path,
        color_mapping_diagnostics_path=color_mapping_diagnostics_path,
        error_heatmap_path=error_heatmap_path,
        source_noise_heatmap_path=source_noise_heatmap_path,
        build_sheets_pdf_path=build_sheets_path,
        width=width,
        height=height,
        parts=tuple(parts),
        unit_type=options.unit_type,
        odd_columns_frame=plan.odd_columns_frame,
        even_columns_frame=plan.even_columns_frame,
        chunks=tuple(chunks),
    )
    _write_lenticular_build_sheets_pdf(result, plan)
    return result


def _map_lenticular_frames_to_lego(
    frame_assets: Iterable[LenticularFrameAsset],
    options: MosaicOptions,
    plan: LenticularPlan,
    colors: tuple[LegoColor, ...],
) -> tuple[dict[int, np.ndarray], dict[int, np.ndarray], dict[int, np.ndarray]]:
    assets_by_frame = {asset.frame: asset for asset in frame_assets}
    required_frames = {plan.odd_columns_frame, plan.even_columns_frame}
    if not required_frames.issubset(assets_by_frame):
        missing = ", ".join(str(frame) for frame in sorted(required_frames - set(assets_by_frame)))
        raise ValueError(f"Missing pre-distorted lenticular view asset(s): {missing}")

    frame_pixels: dict[int, np.ndarray] = {}
    source_frame_pixels: dict[int, np.ndarray] = {}
    source_frame_spreads: dict[int, np.ndarray] = {}
    expected_shape = None
    for frame in sorted(required_frames):
        asset = assets_by_frame[frame]
        source = Image.open(asset.path).convert("RGB")
        grid_width = max(1, round(source.width / options.stud_px))
        grid_height = max(1, round(source.height / options.stud_px))
        grid_image = source.resize((grid_width, grid_height), Image.Resampling.BICUBIC)
        quantized_pixels = _quantize_pixels(grid_image, options.max_colors, options.random_state)
        source_spread = _estimate_cell_spread(source, grid_width, grid_height)
        mapped_pixels = _map_to_lego_colors(
            quantized_pixels,
            colors,
            options.color_distance_model,
        )
        if expected_shape is None:
            expected_shape = mapped_pixels.shape
        elif mapped_pixels.shape != expected_shape:
            raise ValueError("Mapped lenticular frame grids must have the same dimensions.")
        frame_pixels[frame] = mapped_pixels
        source_frame_pixels[frame] = quantized_pixels
        source_frame_spreads[frame] = source_spread
    return frame_pixels, source_frame_pixels, source_frame_spreads


def _stitch_lenticular_frame_pixels(
    frame_pixels: dict[int, np.ndarray],
    plan: LenticularPlan,
) -> np.ndarray:
    odd_pixels = frame_pixels[plan.odd_columns_frame]
    even_pixels = frame_pixels[plan.even_columns_frame]
    height, width, channels = odd_pixels.shape

    if plan.direction == "vertical":
        stitched = np.empty((height, width * 2, channels), dtype=odd_pixels.dtype)
        output_col = 0
        for source_col in range(0, width, plan.strip_width):
            source_end = min(source_col + plan.strip_width, width)
            segment_width = source_end - source_col
            stitched[:, output_col : output_col + segment_width] = odd_pixels[
                :,
                source_col:source_end,
            ]
            output_col += segment_width
            stitched[:, output_col : output_col + segment_width] = even_pixels[
                :,
                source_col:source_end,
            ]
            output_col += segment_width
        return stitched

    stitched = np.empty((height * 2, width, channels), dtype=odd_pixels.dtype)
    output_row = 0
    for source_row in range(0, height, plan.strip_width):
        source_end = min(source_row + plan.strip_width, height)
        segment_height = source_end - source_row
        stitched[output_row : output_row + segment_height, :] = odd_pixels[
            source_row:source_end,
            :,
        ]
        output_row += segment_height
        stitched[output_row : output_row + segment_height, :] = even_pixels[
            source_row:source_end,
            :,
        ]
        output_row += segment_height
    return stitched


def _stitch_lenticular_frame_spreads(
    frame_spreads: dict[int, np.ndarray],
    plan: LenticularPlan,
) -> np.ndarray:
    stitched = _stitch_lenticular_frame_pixels(
        {frame: spread[:, :, None].astype(np.float32) for frame, spread in frame_spreads.items()},
        plan,
    )
    return stitched[:, :, 0]


def generate_mosaic(
    image_path: Path,
    output_dir: Path,
    options: MosaicOptions | None = None,
    color_catalog_path: Path = DEFAULT_COLOR_CATALOG,
) -> MosaicResult:
    options = options or MosaicOptions()
    _validate_options(options)

    colors = _colors_for_generation(options, color_catalog_path)
    if not colors:
        raise ValueError("No LEGO colors are available for this mosaic.")

    output_dir.mkdir(parents=True, exist_ok=True)

    source = _open_source_image(image_path)
    composed = _compose_image(source, options.crop_focus_x, options.crop_focus_y, options.crop_zoom)
    resized = _resize_image(composed, options.target_width, options.crop_to_16, options.chunk_size)
    filtered = _apply_filters(resized, options.edge_enhance, options.detail_enhance)
    quantized_pixels = _quantize_pixels(filtered, options.max_colors, options.random_state)
    mosaic_pixels = _map_to_lego_colors(
        quantized_pixels,
        colors,
        options.color_distance_model,
    )
    source_spread = _estimate_cell_spread(composed, filtered.width, filtered.height)

    parts = _build_parts(mosaic_pixels, colors)
    color_indices = {part.rgb: part.index for part in parts}
    width, height = filtered.size

    numbered_mosaic_path = output_dir / "mosaic_numbered.png"
    clean_mosaic_path = output_dir / "mosaic_clean.png"
    palette_path = output_dir / "palette.png"
    build_sheets_pdf_path = output_dir / "build_sheets.pdf"
    parts_csv_path = output_dir / "parts_list.csv"
    (
        cell_color_diagnostics_path,
        color_mapping_diagnostics_path,
        error_heatmap_path,
        source_noise_heatmap_path,
    ) = _write_color_quality_outputs(
        quantized_pixels,
        mosaic_pixels,
        colors,
        output_dir,
        "mosaic",
        source_spread,
        options.color_distance_model,
    )
    manifest_path = output_dir / "manifest.json"

    _render_mosaic(
        mosaic_pixels,
        color_indices,
        numbered_mosaic_path,
        options.stud_px,
        numbered=True,
    )
    _render_mosaic(
        mosaic_pixels,
        color_indices,
        clean_mosaic_path,
        options.stud_px,
        numbered=False,
    )
    _render_palette(parts, palette_path)
    _write_parts_csv(parts, parts_csv_path)
    chunks = _render_chunks(mosaic_pixels, color_indices, output_dir, options)

    result = MosaicResult(
        output_dir=output_dir,
        width=width,
        height=height,
        parts=tuple(parts),
        numbered_mosaic_path=numbered_mosaic_path,
        clean_mosaic_path=clean_mosaic_path,
        palette_path=palette_path,
        build_sheets_pdf_path=build_sheets_pdf_path,
        parts_csv_path=parts_csv_path,
        cell_color_diagnostics_path=cell_color_diagnostics_path,
        color_mapping_diagnostics_path=color_mapping_diagnostics_path,
        error_heatmap_path=error_heatmap_path,
        source_noise_heatmap_path=source_noise_heatmap_path,
        manifest_path=manifest_path,
        chunks=tuple(chunks),
    )
    _write_build_sheets_pdf(result)
    _write_manifest(result)
    return result


def _validate_options(options: MosaicOptions) -> None:
    if options.target_width < 1:
        raise ValueError("target_width must be at least 1.")
    if options.max_colors < 1:
        raise ValueError("max_colors must be at least 1.")
    if not 0 <= options.crop_focus_x <= 1:
        raise ValueError("crop_focus_x must be between 0 and 1.")
    if not 0 <= options.crop_focus_y <= 1:
        raise ValueError("crop_focus_y must be between 0 and 1.")
    if options.crop_zoom < 1:
        raise ValueError("crop_zoom must be at least 1.")
    if options.chunk_size < 1:
        raise ValueError("chunk_size must be at least 1.")
    if options.stud_px < 8:
        raise ValueError("stud_px must be at least 8 for readable output.")
    if options.color_distance_model not in {"lab", "rgb"}:
        raise ValueError("color_distance_model must be 'lab' or 'rgb'.")


def _colors_for_generation(
    options: MosaicOptions,
    color_catalog_path: Path,
) -> tuple[LegoColor, ...]:
    if color_catalog_path == DEFAULT_COLOR_CATALOG:
        colors = load_colors_for_options(options)
    else:
        colors = load_color_catalog(color_catalog_path)
    if options.selected_colors:
        selected = set(options.selected_colors)
        colors = tuple(color for color in colors if color.lego_name in selected)
    return colors


def _parse_hex_rgb(value: str) -> tuple[int, int, int]:
    cleaned = value.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Invalid RGB hex value: {value!r}")
    return tuple(int(cleaned[i : i + 2], 16) for i in (0, 2, 4))


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "y"}


def _compose_image(
    image: Image.Image,
    focus_x: float,
    focus_y: float,
    zoom: float,
) -> Image.Image:
    if zoom <= 1:
        return image

    width, height = image.size
    crop_width = max(1, round(width / zoom))
    crop_height = max(1, round(height / zoom))
    center_x = round(width * focus_x)
    center_y = round(height * focus_y)
    left = min(max(0, center_x - crop_width // 2), width - crop_width)
    top = min(max(0, center_y - crop_height // 2), height - crop_height)
    return image.crop((left, top, left + crop_width, top + crop_height))


def _resize_image(
    image: Image.Image,
    target_width: int,
    crop_to_16: bool,
    chunk_size: int,
) -> Image.Image:
    original_width, original_height = image.size
    aspect_ratio = original_height / original_width
    target_height = max(1, round(target_width * aspect_ratio))
    resized = image.resize((target_width, target_height), resample=Image.Resampling.BICUBIC)

    if not crop_to_16:
        return resized

    width, height = resized.size
    crop_width = max(chunk_size, (width // chunk_size) * chunk_size)
    crop_height = max(chunk_size, (height // chunk_size) * chunk_size)
    crop_width = min(crop_width, width)
    crop_height = min(crop_height, height)
    left = (width - crop_width) // 2
    top = (height - crop_height) // 2
    return resized.crop((left, top, left + crop_width, top + crop_height))


def _cover_resize(
    image: Image.Image,
    target_size: tuple[int, int],
    focus_x: float,
    focus_y: float,
) -> Image.Image:
    target_width, target_height = target_size
    scale = max(target_width / image.width, target_height / image.height)
    resized_width = max(1, math.ceil(image.width * scale))
    resized_height = max(1, math.ceil(image.height * scale))
    resized = image.resize((resized_width, resized_height), resample=Image.Resampling.BICUBIC)
    max_left = max(0, resized_width - target_width)
    max_top = max(0, resized_height - target_height)
    left = round(max_left * focus_x)
    top = round(max_top * focus_y)
    return resized.crop((left, top, left + target_width, top + target_height))


def _apply_filters(image: Image.Image, edge_enhance: bool, detail_enhance: bool) -> Image.Image:
    filtered = image.filter(ImageFilter.SHARPEN)
    if edge_enhance:
        filtered = filtered.filter(ImageFilter.EDGE_ENHANCE)
    if detail_enhance:
        filtered = filtered.filter(ImageFilter.DETAIL)
    return filtered


def _quantize_pixels(image: Image.Image, max_colors: int, random_state: int) -> np.ndarray:
    pixels = np.asarray(image, dtype=np.uint8)
    flat = pixels.reshape(-1, 3)
    unique = np.unique(flat, axis=0)
    cluster_count = min(max_colors, len(unique))
    if cluster_count == len(unique):
        return pixels

    try:
        from sklearn.cluster import KMeans

        kmeans = KMeans(n_clusters=cluster_count, n_init="auto", random_state=random_state)
        labels = kmeans.fit_predict(flat)
        centers = np.clip(np.rint(kmeans.cluster_centers_), 0, 255).astype(np.uint8)
        return centers[labels].reshape(pixels.shape)
    except Exception:
        palette_image = image.quantize(colors=cluster_count, method=Image.Quantize.MEDIANCUT)
        return np.asarray(palette_image.convert("RGB"), dtype=np.uint8)


def _map_to_lego_colors(
    pixels: np.ndarray,
    colors: tuple[LegoColor, ...],
    distance_model: str = "lab",
) -> np.ndarray:
    palette = np.array([color.rgb for color in colors], dtype=np.int32)
    flat = pixels.reshape(-1, 3).astype(np.int32)
    distances = _color_distances(flat, palette, distance_model)
    mapped = palette[np.argmin(distances, axis=1)].astype(np.uint8)
    return mapped.reshape(pixels.shape)


def _color_distances(
    source_rgb: np.ndarray,
    palette_rgb: np.ndarray,
    distance_model: str,
) -> np.ndarray:
    if distance_model == "rgb":
        source = source_rgb.astype(np.float64)
        palette = palette_rgb.astype(np.float64)
        return np.sqrt(((source[:, None, :] - palette[None, :, :]) ** 2).sum(axis=2))
    if distance_model == "lab":
        source_lab = _rgb_array_to_lab(source_rgb)
        palette_lab = _rgb_array_to_lab(palette_rgb)
        return np.sqrt(((source_lab[:, None, :] - palette_lab[None, :, :]) ** 2).sum(axis=2))
    raise ValueError("Color distance model must be 'lab' or 'rgb'.")


def _rgb_array_to_lab(rgb: np.ndarray) -> np.ndarray:
    values = np.asarray(rgb, dtype=np.float64) / 255.0
    linear = np.where(
        values <= 0.04045,
        values / 12.92,
        ((values + 0.055) / 1.055) ** 2.4,
    )
    xyz = (
        linear
        @ np.array(
            [
                [0.4124564, 0.3575761, 0.1804375],
                [0.2126729, 0.7151522, 0.0721750],
                [0.0193339, 0.1191920, 0.9503041],
            ]
        ).T
    )
    xyz = xyz / np.array([0.95047, 1.0, 1.08883])
    epsilon = 216 / 24389
    kappa = 24389 / 27
    f_xyz = np.where(xyz > epsilon, np.cbrt(xyz), (kappa * xyz + 16) / 116)
    lightness = 116 * f_xyz[:, 1] - 16
    a_channel = 500 * (f_xyz[:, 0] - f_xyz[:, 1])
    b_channel = 200 * (f_xyz[:, 1] - f_xyz[:, 2])
    return np.stack([lightness, a_channel, b_channel], axis=1)


def _write_color_quality_outputs(
    source_pixels: np.ndarray,
    mapped_pixels: np.ndarray,
    colors: tuple[LegoColor, ...],
    output_dir: Path,
    filename_prefix: str,
    source_spread: np.ndarray | None = None,
    distance_model: str = "lab",
) -> tuple[Path, Path, Path, Path]:
    cell_csv_path = output_dir / f"{filename_prefix}_cell_color_diagnostics.csv"
    color_csv_path = output_dir / f"{filename_prefix}_color_mapping_diagnostics.csv"
    error_heatmap_path = output_dir / f"{filename_prefix}_error_heatmap.png"
    noise_heatmap_path = output_dir / f"{filename_prefix}_source_noise_heatmap.png"

    palette = np.array([color.rgb for color in colors], dtype=np.int32)
    color_by_hex = {color.hex: color for color in colors}
    source_flat = source_pixels.reshape(-1, 3).astype(np.int32)
    mapped_flat = mapped_pixels.reshape(-1, 3).astype(np.int32)
    distances = _color_distances(source_flat, palette, distance_model)
    rgb_distances = _color_distances(source_flat, palette, "rgb")
    order = np.argsort(distances, axis=1)
    rgb_order = np.argsort(rgb_distances, axis=1)
    chosen_indices = order[:, 0]
    runner_indices = order[:, 1] if len(colors) > 1 else order[:, 0]
    rgb_runner_indices = rgb_order[:, 0]
    chosen_distances = distances[np.arange(len(source_flat)), chosen_indices]
    runner_distances = distances[np.arange(len(source_flat)), runner_indices]
    rgb_chosen_distances = rgb_distances[np.arange(len(source_flat)), chosen_indices]
    rgb_runner_distances = rgb_distances[np.arange(len(source_flat)), rgb_runner_indices]
    margins = runner_distances - chosen_distances
    spread_flat = (
        source_spread.reshape(-1).astype(float)
        if source_spread is not None
        else np.zeros(len(source_flat), dtype=float)
    )

    height, width, _ = source_pixels.shape
    with cell_csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "row",
                "col",
                "source_rgb",
                "source_spread",
                "distance_model",
                "chosen_color",
                "chosen_rgb",
                "distance",
                "rgb_distance",
                "runner_up_color",
                "runner_up_rgb",
                "runner_up_distance",
                "rgb_runner_up_color",
                "rgb_runner_up_rgb",
                "rgb_runner_up_distance",
                "margin",
            ],
        )
        writer.writeheader()
        for index, source_rgb in enumerate(source_flat):
            chosen_hex = _rgb_to_hex(mapped_flat[index])
            runner = colors[int(runner_indices[index])]
            rgb_runner = colors[int(rgb_runner_indices[index])]
            writer.writerow(
                {
                    "row": index // width + 1,
                    "col": index % width + 1,
                    "source_rgb": _rgb_to_hex(source_rgb),
                    "source_spread": round(float(spread_flat[index]), 2),
                    "distance_model": distance_model,
                    "chosen_color": color_by_hex[chosen_hex].lego_name,
                    "chosen_rgb": chosen_hex,
                    "distance": round(float(chosen_distances[index]), 2),
                    "rgb_distance": round(float(rgb_chosen_distances[index]), 2),
                    "runner_up_color": runner.lego_name,
                    "runner_up_rgb": runner.hex,
                    "runner_up_distance": round(float(runner_distances[index]), 2),
                    "rgb_runner_up_color": rgb_runner.lego_name,
                    "rgb_runner_up_rgb": rgb_runner.hex,
                    "rgb_runner_up_distance": round(float(rgb_runner_distances[index]), 2),
                    "margin": round(float(margins[index]), 2),
                }
            )

    total_cells = max(1, len(source_flat))
    rows_by_color: list[dict[str, object]] = []
    mapped_hexes = np.array([_rgb_to_hex(pixel) for pixel in mapped_flat])
    for rgb_hex, color in sorted(color_by_hex.items(), key=lambda item: item[1].lego_name):
        indices = np.flatnonzero(mapped_hexes == rgb_hex)
        if len(indices) == 0:
            continue
        runner_names = [colors[int(runner_indices[index])].lego_name for index in indices]
        rgb_runner_names = [colors[int(rgb_runner_indices[index])].lego_name for index in indices]
        most_common_runner = Counter(runner_names).most_common(1)[0][0]
        most_common_rgb_runner = Counter(rgb_runner_names).most_common(1)[0][0]
        avg_source = np.rint(source_flat[indices].mean(axis=0)).astype(int)
        rgb_disagreements = int(
            np.count_nonzero(chosen_indices[indices] != rgb_runner_indices[indices])
        )
        rows_by_color.append(
            {
                "lego_name": color.lego_name,
                "rgb": rgb_hex,
                "count": len(indices),
                "percent": round((len(indices) / total_cells) * 100, 2),
                "avg_source_rgb": _rgb_to_hex(avg_source),
                "distance_model": distance_model,
                "avg_distance": round(float(chosen_distances[indices].mean()), 2),
                "max_distance": round(float(chosen_distances[indices].max()), 2),
                "avg_rgb_distance": round(float(rgb_chosen_distances[indices].mean()), 2),
                "rgb_disagreement_cells": rgb_disagreements,
                "avg_source_spread": round(float(spread_flat[indices].mean()), 2),
                "near_miss_cells": int(np.count_nonzero(margins[indices] < 15)),
                "most_common_runner_up": most_common_runner,
                "most_common_rgb_runner_up": most_common_rgb_runner,
            }
        )

    with color_csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "lego_name",
                "rgb",
                "count",
                "percent",
                "avg_source_rgb",
                "distance_model",
                "avg_distance",
                "max_distance",
                "avg_rgb_distance",
                "rgb_disagreement_cells",
                "avg_source_spread",
                "near_miss_cells",
                "most_common_runner_up",
                "most_common_rgb_runner_up",
            ],
        )
        writer.writeheader()
        writer.writerows(rows_by_color)

    _render_scalar_heatmap(chosen_distances.reshape(height, width), error_heatmap_path)
    _render_scalar_heatmap(spread_flat.reshape(height, width), noise_heatmap_path)
    return cell_csv_path, color_csv_path, error_heatmap_path, noise_heatmap_path


def _render_scalar_heatmap(values: np.ndarray, output_path: Path) -> None:
    values = values.astype(float)
    if values.size == 0:
        Image.new("RGB", (1, 1), "white").save(output_path)
        return
    max_value = float(values.max())
    normalized = np.zeros_like(values) if max_value <= 0 else values / max_value
    red = np.full(values.shape, 215, dtype=np.uint8)
    green = np.clip(245 - normalized * 190, 40, 245).astype(np.uint8)
    blue = np.clip(245 - normalized * 215, 30, 245).astype(np.uint8)
    heatmap = np.stack([red, green, blue], axis=2)
    Image.fromarray(heatmap, mode="RGB").resize(
        (values.shape[1] * 12, values.shape[0] * 12),
        Image.Resampling.NEAREST,
    ).save(output_path)


def _estimate_cell_spread(
    image: Image.Image,
    width: int,
    height: int,
    samples: int = 4,
) -> np.ndarray:
    sampled = image.resize((width * samples, height * samples), Image.Resampling.BICUBIC)
    pixels = np.asarray(sampled, dtype=np.float32).reshape(height, samples, width, samples, 3)
    pixels = pixels.transpose(0, 2, 1, 3, 4).reshape(height, width, samples * samples, 3)
    return pixels.std(axis=2).mean(axis=2)


def _build_parts(pixels: np.ndarray, colors: tuple[LegoColor, ...]) -> list[MosaicPart]:
    color_by_hex = {color.hex: color for color in colors}
    counts = Counter(_rgb_to_hex(pixel) for pixel in pixels.reshape(-1, 3))
    ordered = sorted(counts.items(), key=lambda item: (-item[1], color_by_hex[item[0]].lego_name))
    return [
        MosaicPart(
            index=index,
            lego_name=color_by_hex[rgb_hex].lego_name,
            rgb=rgb_hex,
            count=count,
        )
        for index, (rgb_hex, count) in enumerate(ordered, start=1)
    ]


def _render_mosaic(
    pixels: np.ndarray,
    color_indices: dict[str, int],
    output_path: Path,
    stud_px: int,
    numbered: bool,
) -> None:
    height, width, _ = pixels.shape
    radius = stud_px // 2
    image = Image.new("RGB", (width * stud_px, height * stud_px), "white")
    draw = ImageDraw.Draw(image)
    font = _load_font(max(8, stud_px // 2))

    for row in range(height):
        for col in range(width):
            color = tuple(int(channel) for channel in pixels[row, col])
            center_x = col * stud_px + radius
            center_y = row * stud_px + radius
            bounds = (
                center_x - radius,
                center_y - radius,
                center_x + radius - 1,
                center_y + radius - 1,
            )
            draw.ellipse(bounds, fill=color, outline="black")
            if numbered:
                label = str(color_indices[_rgb_to_hex(color)])
                _draw_centered_text(draw, (center_x, center_y), label, font, _text_color(color))
    image.save(output_path)


def _render_lenticular_orientation_guide(
    width: int,
    height: int,
    plan: LenticularPlan,
    output_path: Path,
    stud_px: int,
) -> None:
    header_height = max(56, stud_px * 3)
    image = Image.new("RGB", (width * stud_px, height * stud_px + header_height), "white")
    draw = ImageDraw.Draw(image)
    font = _load_font(max(8, stud_px // 2))
    title_font = _load_font(max(12, stud_px))
    small_font = _load_font(max(8, stud_px // 2))
    frame_fills = {
        plan.odd_columns_frame: (224, 238, 255),
        plan.even_columns_frame: (255, 237, 219),
    }

    third_width = image.width // 3
    _draw_centered_text(
        draw,
        (third_width // 2, header_height // 3),
        f"Frame {plan.left_frame} View",
        title_font,
        (20, 28, 40),
    )
    _draw_centered_text(
        draw,
        (image.width // 2, header_height // 3),
        "Build",
        title_font,
        (20, 28, 40),
    )
    _draw_centered_text(
        draw,
        (image.width - third_width // 2, header_height // 3),
        f"Frame {plan.right_frame} View",
        title_font,
        (20, 28, 40),
    )
    _draw_centered_text(
        draw,
        (image.width // 2, (header_height * 2) // 3),
        "<- stand here     cheese slopes face consistently     stand here ->",
        small_font,
        (90, 98, 112),
    )

    for row in range(height):
        for col in range(width):
            frame = _lenticular_frame_for_cell(row, col, plan)
            left = col * stud_px
            top = header_height + row * stud_px
            bounds = (left, top, left + stud_px - 1, top + stud_px - 1)
            fill = frame_fills.get(frame, (238, 238, 238))
            draw.rectangle(bounds, fill=fill, outline=(90, 98, 112))
            _draw_centered_text(
                draw,
                (left + stud_px // 2, top + stud_px // 2),
                f"F{frame}",
                font,
                (20, 28, 40),
            )

    image.save(output_path)


def _add_lenticular_build_overlay(
    image_path: Path,
    plan: LenticularPlan,
    stud_px: int,
    row_offset: int = 0,
    col_offset: int = 0,
) -> None:
    original = Image.open(image_path).convert("RGB")
    marker_band_px = max(stud_px, 18)
    image = Image.new("RGB", (original.width, original.height + marker_band_px), "white")
    image.paste(original, (0, marker_band_px))
    draw = ImageDraw.Draw(image, "RGBA")
    width_studs = original.width // stud_px
    height_studs = original.height // stud_px
    minor_width = max(1, stud_px // 12)
    major_width = max(2, stud_px // 6)

    for col in range(4, width_studs, 4):
        if col % 16 == 0:
            continue
        x = col * stud_px
        draw.line((x, 0, x, image.height), fill=(255, 255, 255, 130), width=minor_width)

    for col in range(16, width_studs, 16):
        x = col * stud_px
        draw.line((x, 0, x, image.height), fill=(255, 255, 255, 230), width=major_width)
        draw.line(
            (x + major_width, 0, x + major_width, image.height),
            fill=(25, 25, 25, 170),
            width=1,
        )

    for row in range(16, height_studs, 16):
        y = marker_band_px + row * stud_px
        draw.line((0, y, image.width, y), fill=(255, 255, 255, 230), width=major_width)
        draw.line(
            (0, y + major_width, image.width, y + major_width),
            fill=(25, 25, 25, 170),
            width=1,
        )

    marker_font = _load_font(max(14, round(stud_px * 0.9)))
    for col in range(width_studs):
        frame = _lenticular_frame_for_cell(row_offset, col_offset + col, plan)
        if frame != plan.left_frame:
            continue
        center_x = col * stud_px + stud_px // 2
        center_y = marker_band_px // 2
        _draw_centered_text(draw, (center_x, center_y), "<", marker_font, (0, 0, 0, 255))

    image.save(image_path)


def _render_palette(parts: Iterable[MosaicPart], output_path: Path) -> None:
    parts = tuple(parts)
    row_height = 32
    swatch = 22
    width = 420
    height = max(80, 28 + len(parts) * row_height)
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    font = _load_font(14)
    title_font = _load_font(16)
    draw.text((16, 8), "LEGO Color Palette", fill="black", font=title_font)

    for offset, part in enumerate(parts):
        y = 36 + offset * row_height
        rgb = _parse_hex_rgb(part.rgb)
        draw.rectangle((16, y, 16 + swatch, y + swatch), fill=rgb, outline="black")
        _draw_centered_text(
            draw,
            (16 + swatch // 2, y + swatch // 2),
            str(part.index),
            font,
            _text_color(rgb),
        )
        draw.text(
            (50, y + 3),
            f"{part.index}: {part.lego_name} ({part.count})",
            fill="black",
            font=font,
        )
    image.save(output_path)


def _render_chunks(
    pixels: np.ndarray,
    color_indices: dict[str, int],
    output_dir: Path,
    options: MosaicOptions,
    filename_prefix: str = "chunk",
) -> list[MosaicChunk]:
    height, width, _ = pixels.shape
    chunks: list[MosaicChunk] = []
    rows = math.ceil(height / options.chunk_size)
    cols = math.ceil(width / options.chunk_size)
    for row in range(rows):
        for col in range(cols):
            top = row * options.chunk_size
            left = col * options.chunk_size
            chunk = pixels[top : top + options.chunk_size, left : left + options.chunk_size]
            path = output_dir / f"{filename_prefix}_{row + 1:02d}_{col + 1:02d}.png"
            _render_mosaic(chunk, color_indices, path, options.stud_px, numbered=True)
            chunks.append(MosaicChunk(row=row + 1, col=col + 1, path=path))
    return chunks


def _write_parts_csv(parts: Iterable[MosaicPart], output_path: Path) -> None:
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["index", "lego_name", "rgb", "count"])
        writer.writeheader()
        for part in parts:
            writer.writerow(asdict(part))


def _write_lenticular_cell_metadata_csv(
    pixels: np.ndarray,
    output_path: Path,
    plan: LenticularPlan,
) -> None:
    height, width, _ = pixels.shape
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "row",
                "col",
                "frame",
                "view",
                "rgb",
                "orientation_hint",
            ],
        )
        writer.writeheader()
        for row in range(height):
            for col in range(width):
                frame = _lenticular_frame_for_cell(row, col, plan)
                view = (
                    "left"
                    if frame == plan.left_frame
                    else "right"
                    if frame == plan.right_frame
                    else "alternate"
                )
                orientation_hint = (
                    "odd-column slope orientation"
                    if frame == plan.odd_columns_frame
                    else "even-column slope orientation"
                )
                writer.writerow(
                    {
                        "row": row + 1,
                        "col": col + 1,
                        "frame": frame,
                        "view": view,
                        "rgb": _rgb_to_hex(pixels[row, col]),
                        "orientation_hint": orientation_hint,
                    }
                )


def _lenticular_frame_for_cell(row: int, col: int, plan: LenticularPlan) -> int:
    axis_index = col if plan.direction == "vertical" else row
    strip_index = axis_index // plan.strip_width
    return plan.odd_columns_frame if strip_index % 2 == 0 else plan.even_columns_frame


def _write_manifest(result: MosaicResult) -> None:
    payload = {
        "width": result.width,
        "height": result.height,
        "parts": [asdict(part) for part in result.parts],
        "files": {
            "numbered_mosaic": result.numbered_mosaic_path.name,
            "clean_mosaic": result.clean_mosaic_path.name,
            "palette": result.palette_path.name,
            "build_sheets_pdf": result.build_sheets_pdf_path.name,
            "parts_csv": result.parts_csv_path.name,
            "cell_color_diagnostics": result.cell_color_diagnostics_path.name,
            "color_mapping_diagnostics": result.color_mapping_diagnostics_path.name,
            "error_heatmap": result.error_heatmap_path.name,
            "source_noise_heatmap": result.source_noise_heatmap_path.name,
            "chunks": [
                {"row": chunk.row, "col": chunk.col, "file": chunk.path.name}
                for chunk in result.chunks
            ],
        },
    }
    result.manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_build_sheets_pdf(result: MosaicResult) -> None:
    pages = [
        _build_overview_page(result),
        _build_parts_page(result.parts),
    ]

    for chunk in result.chunks:
        pages.append(
            _build_image_page(
                title=f"Chunk Row {chunk.row}, Column {chunk.col}",
                image_path=chunk.path,
                footer="Orient each chunk with row 1 at the top and column 1 at the left.",
                chunk=chunk,
                chunks=result.chunks,
            )
        )

    first_page, *remaining_pages = [page.convert("RGB") for page in pages]
    first_page.save(result.build_sheets_pdf_path, save_all=True, append_images=remaining_pages)


def _write_lenticular_build_sheets_pdf(
    result: LenticularBuildMapAsset,
    plan: LenticularPlan,
) -> None:
    pages = [
        _build_lenticular_overview_page(result, plan),
        _build_parts_page(result.parts),
        _build_image_page(
            title="Lenticular Build Map",
            image_path=result.numbered_mosaic_path,
            footer=(
                "Build row 1 at the top and column 1 at the left; "
                "use metadata CSV for frame assignment."
            ),
        ),
        _build_image_page(
            title="Lenticular Orientation Guide",
            image_path=result.orientation_guide_path,
            footer="F1/F2 labels show the frame assignment for each build cell.",
        ),
    ]
    for chunk in result.chunks:
        pages.append(
            _build_image_page(
                title=f"Lenticular Chunk Row {chunk.row}, Column {chunk.col}",
                image_path=chunk.path,
                footer=(
                    "Orient row 1 at the top and column 1 at the left; "
                    "odd/even frame assignment follows the overview."
                ),
                chunk=chunk,
                chunks=result.chunks,
            )
        )
    first_page, *remaining_pages = [page.convert("RGB") for page in pages]
    first_page.save(result.build_sheets_pdf_path, save_all=True, append_images=remaining_pages)


def _build_overview_page(result: MosaicResult) -> Image.Image:
    page = _new_pdf_page()
    draw = ImageDraw.Draw(page)
    title_font = _load_font(34)
    body_font = _load_font(18)
    draw.text((64, 54), "LEGO Mosaic Build Sheets", fill="black", font=title_font)
    summary = (
        f"{result.width} x {result.height} studs | "
        f"{sum(part.count for part in result.parts)} pieces | "
        f"{len(result.parts)} colors"
    )
    draw.text((64, 104), summary, fill="black", font=body_font)
    _paste_fit(page, Image.open(result.clean_mosaic_path).convert("RGB"), (64, 150, 748, 650))
    _paste_fit(page, Image.open(result.palette_path).convert("RGB"), (64, 680, 748, 1000))
    return page


def _build_lenticular_overview_page(
    result: LenticularBuildMapAsset,
    plan: LenticularPlan,
) -> Image.Image:
    page = _new_pdf_page()
    draw = ImageDraw.Draw(page)
    title_font = _load_font(34)
    body_font = _load_font(18)
    small_font = _load_font(15)
    draw.text((64, 54), "LEGO Lenticular Build Sheets", fill="black", font=title_font)
    summary = (
        f"{result.width} x {result.height} studs | "
        f"{sum(part.count for part in result.parts)} pieces | "
        f"{len(result.parts)} colors | {result.unit_type}"
    )
    draw.text((64, 104), summary, fill="black", font=body_font)
    assumptions = [
        f"{plan.frames} frames, {plan.strip_width}-stud {plan.direction} strips",
        f"Left view: frame {plan.left_frame}; right view: frame {plan.right_frame}",
        (
            f"Odd columns: frame {plan.odd_columns_frame}; "
            f"even columns: frame {plan.even_columns_frame}"
        ),
        f"Effective viewing angle: {plan.effective_viewing_angle:g} degrees",
        "Simple V1 assumption: 1x1 cheese slopes, alternating strip orientation.",
    ]
    y = 150
    for line in assumptions:
        draw.text((64, y), line, fill="black", font=small_font)
        y += 28
    _paste_fit(page, Image.open(result.clean_mosaic_path).convert("RGB"), (64, 310, 748, 930))
    draw.text(
        (64, 980),
        "Use the cell metadata CSV when checking frame and orientation assignments.",
        fill="black",
        font=small_font,
    )
    return page


def _build_parts_page(parts: Iterable[MosaicPart]) -> Image.Image:
    page = _new_pdf_page()
    draw = ImageDraw.Draw(page)
    title_font = _load_font(30)
    body_font = _load_font(16)
    draw.text((64, 54), "Parts List", fill="black", font=title_font)
    y = 116
    for part in parts:
        rgb = _parse_hex_rgb(part.rgb)
        draw.rectangle((64, y, 90, y + 26), fill=rgb, outline="black")
        _draw_centered_text(draw, (77, y + 13), str(part.index), body_font, _text_color(rgb))
        draw.text((108, y + 3), f"{part.lego_name}", fill="black", font=body_font)
        draw.text((600, y + 3), f"{part.count}", fill="black", font=body_font)
        y += 34
        if y > 980:
            draw.text(
                (64, y),
                "Additional colors omitted from this preview page.",
                fill="black",
                font=body_font,
            )
            break
    return page


def _build_image_page(
    title: str,
    image_path: Path,
    footer: str,
    chunk: MosaicChunk | None = None,
    chunks: Iterable[MosaicChunk] = (),
) -> Image.Image:
    page = _new_pdf_page()
    draw = ImageDraw.Draw(page)
    title_font = _load_font(30)
    body_font = _load_font(16)
    draw.text((64, 54), title, fill="black", font=title_font)
    image_box = (64, 116, 748, 830) if chunk else (64, 116, 748, 930)
    _paste_fit(page, Image.open(image_path).convert("RGB"), image_box)
    if chunk:
        _draw_chunk_locator(page, chunk, tuple(chunks), (64, 850, 748, 950))
    draw.text((64, 980), footer, fill="black", font=body_font)
    return page


def _new_pdf_page() -> Image.Image:
    return Image.new("RGB", (816, 1056), "white")


def _draw_chunk_locator(
    page: Image.Image,
    current_chunk: MosaicChunk,
    chunks: tuple[MosaicChunk, ...],
    box: tuple[int, int, int, int],
) -> None:
    if not chunks:
        return

    draw = ImageDraw.Draw(page)
    rows = max(chunk.row for chunk in chunks)
    cols = max(chunk.col for chunk in chunks)
    left, top, right, bottom = box
    max_width = right - left
    max_height = bottom - top
    gap = 1
    cell_size = max(
        6,
        min(
            (max_width - (cols - 1) * gap) // cols,
            (max_height - (rows - 1) * gap) // rows,
            28,
        ),
    )
    grid_width = cols * cell_size + (cols - 1) * gap
    grid_height = rows * cell_size + (rows - 1) * gap
    grid_left = left + (max_width - grid_width) // 2
    grid_top = top + (max_height - grid_height) // 2

    present = {(chunk.row, chunk.col) for chunk in chunks}
    for row in range(1, rows + 1):
        for col in range(1, cols + 1):
            x = grid_left + (col - 1) * (cell_size + gap)
            y = grid_top + (row - 1) * (cell_size + gap)
            bounds = (x, y, x + cell_size, y + cell_size)
            fill = (255, 255, 255) if (row, col) in present else (245, 247, 251)
            outline = (210, 216, 224)
            width = 1
            if row == current_chunk.row and col == current_chunk.col:
                fill = (255, 230, 95)
                outline = (215, 24, 42)
                width = 3
            for offset in range(width):
                draw.rectangle(
                    (
                        bounds[0] + offset,
                        bounds[1] + offset,
                        bounds[2] - offset,
                        bounds[3] - offset,
                    ),
                    fill=fill if offset == 0 else None,
                    outline=outline,
                )


def _paste_fit(page: Image.Image, image: Image.Image, box: tuple[int, int, int, int]) -> None:
    left, top, right, bottom = box
    max_width = right - left
    max_height = bottom - top
    scale = min(max_width / image.width, max_height / image.height)
    fit_size = (
        max(1, round(image.width * scale)),
        max(1, round(image.height * scale)),
    )
    fitted = image.resize(fit_size, Image.Resampling.LANCZOS)
    x = left + (max_width - fitted.width) // 2
    y = top + (max_height - fitted.height) // 2
    page.paste(fitted, (x, y))


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    center: tuple[int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int] | str,
) -> None:
    bbox = draw.textbbox(center, text, font=font, anchor="mm")
    draw.text(
        ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2),
        text,
        fill=fill,
        font=font,
        anchor="mm",
    )


def _load_font(size: int) -> ImageFont.ImageFont:
    for name in ("Arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _text_color(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    brightness = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000
    return (0, 0, 0) if brightness >= 140 else (255, 255, 255)


def _rgb_to_hex(rgb: np.ndarray | tuple[int, int, int]) -> str:
    red, green, blue = (int(channel) for channel in rgb)
    return f"{red:02X}{green:02X}{blue:02X}"
