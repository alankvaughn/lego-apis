# Best-in-Class Mosaic App Assessment

The old prototype proves the workflow: upload an image, choose a palette, generate a numbered mosaic, split it into build chunks, and produce a parts list. A best-in-class version should become a planning tool, not just an image filter.

## Product Goals

- Produce buildable mosaics with accurate LEGO color and part availability.
- Support normal mosaics and lenticular mosaics as first-class workflows.
- Make tradeoffs visible: size, color count, cost, availability, visual fidelity, and build complexity.
- Keep every output reproducible from a manifest.

## Current Foundation

- Local private web studio backed by a static frontend and FastAPI service.
- Core CLI/library generation path with structured output, printable build sheets, chunks, parts CSV, manifest, and project save/load.
- Unit-aware Pick a Brick-derived palettes for common 1x1 mosaic parts, with transparent and special finishes opt-in.
- Lab Delta E 76 color matching by default, RGB comparison mode, color-quality heatmaps, and advisory recommendations.
- V1 inventory CSV comparison for selected unit/color quantities.
- V1 lenticular planning for two source images, independent frame mapping, stitched physical build output, orientation guide, metadata CSV, and build sheets.

## Core Engine

- Separate image processing, color catalog, inventory, rendering, and export layers.
- Use deterministic generation by default.
- Support multiple color distance models. The current default is CIE Lab Delta E 76, with RGB available for comparison; CIEDE2000 remains a candidate refinement.
- Track both LEGO color identity and part identity instead of treating colors as plain RGB.
- Produce structured outputs that other tools can reuse: matrix, palette, parts list, manifest, and build panels.

## Inventory And Availability

- Replace `available_colors.csv` with a normalized inventory source.
- Support imported personal inventory, wanted lists, and official set inventories.
- Add provider-backed enrichment from Rebrickable, BrickLink, LEGO Pick a Brick, or other catalog sources.
- Rank candidate colors by visual fit plus availability and price.
- Export wanted lists for missing parts.

See `inventory-and-color-strategy.md` for the proposed default palette, provider strategy, and color matching best practices.

## Lenticular Workflow

- Model lenticular mosaics explicitly: source images, viewing angle/order, striping rules, panel geometry, and assembly instructions.
- Generate preview simulations for left/right or multi-frame viewing.
- Produce separate parts lists and build maps for each frame layer when needed.
- Validate dimensions against physical lenticular sheet constraints.

See `lenticular-mode.md` for the current planning model and next implementation decisions.

## Adjacent Experimental Workflows

- Anamorphic multi-plane builds: build one image across the x/y plane, then a second image across the y/z plane or another x-depth relationship so the viewer gets a 3D viewing difference rather than a two-angle lenticular flip. This should be treated as related geometry work, not the same project model as cheese-slope lenticular mosaics.
- Autostereogram mosaics: explore depth images generated through repeated color/pattern intervals, where perceived depth comes from binocular matching rather than physical slope faces or angled viewing. This is a separate project from lenticular and anamorphic builds.

## User Experience

- Continue evolving the local UI around the stable CLI/library API.
- Build an interactive preview where users can toggle palettes, compare error heatmaps, inspect chunks, and review palette-space coverage.
- Show warnings when outputs are not build-friendly: too many rare colors, too much dithering, tiny leftover chunks, or very high piece counts.
- Preserve a full project file so a mosaic can be regenerated or edited later.
- Split the planning UI into Basic and Advanced modes. Basic should guide project mode, image upload, width, unit type, max colors, and generate. Advanced should hold strip width, viewing angle, chunk size, crop controls, enhancement toggles, inventory constraints, and manual color restrictions.
- Show expected height as soon as a source image and width are selected. If the calculated aspect ratio creates an awkward size or unusable crop, offer a clear crop/positioning step before generation.
- Add a visual chunk layout preview for the selected build-map section size. The preview should show how 16, 24, or 32-stud sections tile across the final mosaic and flag partial edge chunks.
- Guide crop and composition before generation, especially when source text, borders, or fine printed details are likely to dominate the build.
- Add a palette-space diagnostic view that makes sparse color regions and sticky nearest neighbors visible for the selected unit palette.

## Output Quality

- Render clean and numbered mosaics at print-friendly resolution.
- Generate chunk pages with row/column labels and orientation markers.
- Export CSV, JSON manifest, printable PDF, and provider-specific wanted lists.
- Include color substitution suggestions and visual difference previews.

## Testing Strategy

- Unit-test color loading, nearest-color matching, quantization, chunking, and part counts.
- Golden-test small synthetic images where exact expected output is obvious.
- Add visual regression tests for rendered sheets once the UI/export layer matures.
- Keep generated large images out of git; use tiny fixtures for automated tests.

## Suggested Build Sequence

1. Add guided crop/composition UX with expected height, aspect warnings, and subject-focused preview.
2. Add the Palette Map diagnostic using Lab `a*`/`b*` projection filtered by selected unit, finish, and working palette.
3. Add substitution preview and palette interventions for tiny-use colors, sticky nearest neighbors, and protected anchor colors.
4. Improve inventory imports beyond the first manual CSV shape, including set-derived and wanted-list sources.
5. Add LEGO-specific lenticular angle math and slope-face view simulation.
6. Revisit CIEDE2000, visual regression tests, and provider-backed wanted-list/export integrations once the planning UX is stable.
