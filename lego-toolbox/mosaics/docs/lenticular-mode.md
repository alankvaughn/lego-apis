# Lenticular Mode

Lenticular mosaics should be modeled as their own workflow, not as a normal flat mosaic with different parts.

## Implemented Foundation

The app now supports a `lenticular` project mode with planning metadata:

- two source-frame placeholders with image upload
- pre-distorted view-grid previews for each frame
- backend-generated pre-distorted view-grid assets for Frame 1 and Frame 2
- backend-generated physical-width stitched preview using the selected strip width and frame assignment
- LEGO-quantized lenticular build map with numbered and clean mosaic outputs
- F1/F2 orientation guide image for checking odd/even frame assignment
- build-map overlays with 16x16 plate boundaries, 4-stud vertical guides, and `<` markers for left-view columns
- lenticular parts CSV and per-cell frame/orientation metadata CSV
- simple lenticular build sheets PDF with chunk pages
- frame count
- strip width
- vertical or horizontal strip direction
- effective viewing angle
- angle-based starting pre-distortion
- left-angle and right-angle frame assignment
- odd/even column frame assignment
- cells per cycle
- cycle count
- estimated cells per frame
- warnings when the project does not look physically aligned

The normal flat mosaic output is still generated for comparison, but when project mode is lenticular the primary build assets should be the lenticular outputs. Frame 1 and Frame 2 uploads are saved in the project file, previewed as pre-distorted view grids, and written as view-grid output images for calibration. The app then maps each pre-distorted view grid independently to the LEGO palette before stitching them into an alternating-strip physical build map.

For the current two-frame vertical workflow, two 32 x 32 source frames produce a 64 x 32 physical build map. This is intentional: the apparent pre-build image can look horizontally wide, while the angled cheese-slope view resolves back toward the intended side image.

In more precise terms: pre-distort each source view independently into its target view grid, map each view grid independently to LEGO colors, then stitch the mapped columns into a doubled-width physical build. Horizontal scale is a calibration setting, not a mathematically universal constant.

The build map is intentionally simple: it assumes 1x1 cheese slopes, uses the selected unit palette, and records odd/even frame metadata per cell. The numbered build map has major 16x16 plate boundaries, lighter 4-stud vertical guides, and `<` markers only for left-view columns. The orientation guide shows the same assignment visually with F1/F2 labels. The build sheets PDF packages the current assumptions, parts page, numbered build map, orientation guide, and chunk pages. It does not yet draw slope geometry.

## Frame Assignment

Lenticular planning assumes two conceptual source frames for the first real implementation:

```text
Frame 1: placeholder for first source image
Frame 2: placeholder for second source image
```

The planner records which frame is intended for the left-angle view and which is intended for the right-angle view. It also records which frame owns odd columns and which owns even columns. This matters because the physical orientation of cheese slopes determines which side is visible from a given viewing position.

The current defaults are:

```text
left-angle view: frame 1
right-angle view: frame 2
odd columns: frame 1
even columns: frame 2
```

These assignments now drive the stitched preview, the first LEGO build map, and the simple build sheets PDF. Each frame is color-mapped independently before the build grid is stitched. A later step should make the slope orientation more visual.

## Viewing Angle And Pre-Distortion

LEGO cheese-slope lenticular builds need a pre-distortion step. Each source view often needs horizontal source sampling before stitching because the angled viewing surface can make the side view look too wide.

The app models this as an `effective_viewing_angle`, not a single perfect straight-on view. The default is 45 degrees, which gives:

```text
horizontal_scale = cos(45 degrees) = 0.707
```

So the starting recommendation is about 71% horizontal scale, or about 29% horizontal pre-distortion. This fits the practical 25-35% adjustment range that often appears during manual LEGO cheese-slope calibration.

Useful starting points:

```text
40 degrees -> 77% scale -> 23% pre-distortion
45 degrees -> 71% scale -> 29% pre-distortion
50 degrees -> 64% scale -> 36% pre-distortion
```

This is intentionally a heuristic. The real build has a range of viewer positions, slope geometry, lighting, distance, and subject composition, so the best result still needs calibration.

This is not meant to create a smaller image and then pad or fill the sides. The target view grid stays the requested size, such as 32 x 32, while the source sampling is distorted across that full grid. If the output contains added side bands, that is a prep artifact to fix, not part of the desired process.

## Future LEGO Angle Math

A later pass should model the physical viewing geometry more directly. At an off-axis view, such as rotating the build about 25 degrees, the viewer should see one source view as a narrow visible face while the other source view does not simply disappear. The opposite face can still contribute a thin sliver or distorted remnant because the viewing angle also changes the apparent width and shape of the visible slope faces.

That model should use LEGO-specific measurements: cheese-slope face angle, stud pitch, part height, strip width, viewer angle, and distance. The goal is not only to recommend a horizontal pre-distortion scale, but also to simulate what each view would actually contribute from a left or right viewing position.

Related geometry experiments, such as anamorphic x/y plus y/z builds and autostereogram depth-by-repetition mosaics, are tracked separately in `best-in-class-assessment.md`.

## Current V1 Defaults

1. Accept two source images.
2. Use 1x1 cheese slopes by default.
3. Resize/crop both frames to the same target view grid.
4. Generate pre-distorted view-grid calibration assets for both frames.
5. Map each frame independently to the selected unit palette.
6. Stitch alternating physical strips from the mapped frame grids.
7. Generate a physical build map with orientation metadata, parts CSV, chunks, and build sheets.

## Next Decisions

- What visual vocabulary should show actual slope orientation, not only F1/F2 frame assignment?
- Should multi-stud strips become first-class, and how should the UI explain their tradeoffs?
- Should future versions support more than two source frames, or keep LEGO cheese-slope V1 two-frame only?
- Should mapped frame sheets be exported separately for review in addition to the stitched physical build?
- Should horizontal pre-distortion become per-frame once calibration/test-strip workflows exist?
- What LEGO-specific angle model should drive view simulation and pre-distortion recommendations?
- How should cell-level editing work once the internal grid model is stable?

## Adjacent Backlog

Cell-level editing should come later, after the app has a stable internal grid model.

- Anamorphic multi-plane builds: one image across x/y, then a second image across y/z or another depth relationship for a 3D viewing difference.
- Autostereogram mosaics: color repetition and depth-by-repetition experiments separate from cheese-slope lenticular planning.
