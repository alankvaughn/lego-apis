from __future__ import annotations

import argparse
from pathlib import Path

from mosaic import DEFAULT_COLOR_CATALOG, MosaicOptions, generate_mosaic


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate LEGO mosaic build assets from an image.")
    parser.add_argument("image", type=Path, help="Source image path.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("lego-toolbox/output/mosaics"),
        help="Directory for generated mosaic assets.",
    )
    parser.add_argument(
        "--colors",
        type=Path,
        default=DEFAULT_COLOR_CATALOG,
        help="Color catalog CSV.",
    )
    parser.add_argument("--width", type=int, default=32, help="Target mosaic width in studs.")
    parser.add_argument(
        "--max-colors",
        type=int,
        default=8,
        help="Maximum number of image colors before LEGO color mapping.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=16,
        help="Build-panel chunk size in studs.",
    )
    parser.add_argument(
        "--stud-px",
        type=int,
        default=20,
        help="Rendered pixel size for each stud.",
    )
    parser.add_argument(
        "--crop-focus-x",
        type=float,
        default=0.5,
        help="Horizontal crop focus from 0 to 1.",
    )
    parser.add_argument(
        "--crop-focus-y",
        type=float,
        default=0.5,
        help="Vertical crop focus from 0 to 1.",
    )
    parser.add_argument(
        "--crop-zoom",
        type=float,
        default=1.0,
        help="Composition zoom before resizing.",
    )
    parser.add_argument(
        "--no-crop",
        action="store_true",
        help="Do not crop dimensions down to chunk-size multiples.",
    )
    parser.add_argument("--no-edge-enhance", action="store_true", help="Disable edge enhancement.")
    parser.add_argument(
        "--no-detail-enhance",
        action="store_true",
        help="Disable detail enhancement.",
    )
    parser.add_argument(
        "--selected-color",
        action="append",
        default=[],
        help="Restrict output to a LEGO color name. Repeat to allow multiple colors.",
    )
    parser.add_argument(
        "--unit-type",
        default="round_plate_1x1",
        help="Mosaic unit type used to choose the default color palette.",
    )
    parser.add_argument(
        "--include-transparent",
        action="store_true",
        help="Include transparent colors from the selected unit palette.",
    )
    parser.add_argument(
        "--include-special",
        action="store_true",
        help="Include metallic or other special-finish colors from the selected unit palette.",
    )
    parser.add_argument(
        "--color-distance-model",
        choices=("lab", "rgb"),
        default="lab",
        help="Color matching model. Lab is perceptual; RGB is available for comparison.",
    )
    args = parser.parse_args()

    output_dir = args.output_dir / args.image.stem
    options = MosaicOptions(
        target_width=args.width,
        max_colors=args.max_colors,
        crop_to_16=not args.no_crop,
        crop_focus_x=args.crop_focus_x,
        crop_focus_y=args.crop_focus_y,
        crop_zoom=args.crop_zoom,
        edge_enhance=not args.no_edge_enhance,
        detail_enhance=not args.no_detail_enhance,
        chunk_size=args.chunk_size,
        stud_px=args.stud_px,
        selected_colors=tuple(args.selected_color),
        unit_type=args.unit_type,
        include_transparent=args.include_transparent,
        include_special=args.include_special,
        color_distance_model=args.color_distance_model,
    )
    result = generate_mosaic(args.image, output_dir, options, args.colors)

    print(f"Generated {result.width}x{result.height} mosaic in {result.output_dir}")
    print(f"Parts list: {result.parts_csv_path}")
    print(f"Numbered mosaic: {result.numbered_mosaic_path}")
    print(f"Build sheets: {result.build_sheets_pdf_path}")
    print(f"Chunks: {len(result.chunks)}")


if __name__ == "__main__":
    main()
