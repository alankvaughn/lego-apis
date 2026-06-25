from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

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
    source_frame_width: int
    source_frame_height: int
    physical_build_width: int
    physical_build_height: int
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
