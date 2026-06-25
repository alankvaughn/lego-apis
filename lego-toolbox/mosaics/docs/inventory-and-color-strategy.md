# Inventory And Color Strategy

This is the decision space for replacing the seed `available_colors.csv` with a real default palette and inventory model.

## Recommended Default

Keep the current CSV as the offline fallback, but treat it as `starter_palette`, not as authoritative catalog data.

The best default should be:

- Offline-safe.
- Stable enough for repeatable project files.
- Mapped to normalized LEGO color identity, not just RGB.
- Enrichable with provider data when credentials or local exports are available.
- Able to distinguish known catalog colors from currently buyable colors.

## Available Provider Paths

- Rebrickable: best first catalog source for normalized parts, colors, set inventories, and external IDs.
- BrickLink: important for wanted lists, marketplace color IDs, and buying workflow.
- LEGO Pick a Brick: important for current direct availability and element IDs.
- Brick Architect / New Elementary: useful references for color naming and color history, mostly as research/corroboration.

## Proposed Data Layers

1. `starter_palette`: small local CSV used today.
2. `color_catalog`: normalized LEGO color table with provider IDs, names, RGB, and aliases.
3. `part_catalog`: known usable mosaic parts, starting with 1x1 round plates/tiles and related art parts.
4. `inventory`: user-owned or set-derived quantities.
5. `availability`: provider-backed purchasability and price.

The mosaic engine should consume a palette/inventory object, not provider-specific rows. Provider imports should normalize into shared structures before the UI sees them.

Provider-enriched palettes should preserve source identity fields rather than collapsing them
into one part/color string. Useful fields include `unit_type`, primary item number, alternate
item numbers, source part numbers, LEGO design IDs, LEGO element IDs, Rebrickable color IDs,
availability source, fetched timestamp, locale/region, currency, and price.

## First Inventory Feature

Start with importable local inventory, not live API calls in the generation loop.

Good first input formats:

- Rebrickable set inventory export.
- BrickLink wanted/inventory XML.
- Simple CSV with `lego_name`, `rgb`, and `quantity`.

The implemented V1 CSV is:

```csv
unit_type,color_name,rgb,quantity,source,notes
round_plate_1x1,Bright Red,C91A09,250,manual,
cheese_slope_1x1,White,FFFFFF,400,manual,
```

The UI can then support:

- all starter colors
- only colors I own
- colors from selected sets
- report missing colors/pieces

## Color Matching Best Practice

RGB Euclidean distance was acceptable for the earliest pass but should not be the long-term default.
The app now defaults to CIE Lab Delta E 76 distance, with RGB still available as a comparison
mode. CIEDE2000 is the likely next refinement once the diagnostics prove where Lab still makes
surprising choices.

## Palette Decision Model

The app should distinguish three palettes instead of treating "limit colors" as one idea.

### Available Palette

The colors that are plausible for the selected unit type and finish settings.

This should be an inclusive catalog-backed palette by default: known colors should remain
visible even when they are not currently available from LEGO Pick a Brick. Direct-buy status
belongs on the color as metadata, not as the only definition of whether the color exists.

Examples:

- A 1x1 round plate palette can include many opaque colors.
- A 1x1 cheese slope palette is smaller and should not propose colors that are not available for that part.
- Transparent and metallic/special colors should remain opt-in because they are harder to use predictably.

Useful palette statuses:

- known in catalog
- has LEGO element ID
- currently available on Pick a Brick
- known but not currently available on Pick a Brick
- queried provider ID returned zero rows

### Working Palette

The subset the algorithm is allowed to consider for a specific render.

This is where artistic and practical constraints belong:

- max color count
- manual include/exclude choices
- inventory-only mode
- set-derived colors
- hue-family preservation
- high-contrast or low-noise palette preferences

The old "limit colors" behavior was useful because nearest-color matching can make technically close but visually bad choices. For example, an unconstrained nearest-distance algorithm may choose several similar greens and one blue instead of a balanced palette that better reads as an image.

### Used Palette

The colors that actually appear in the generated mosaic or lenticular build map.

The UI should make these relationships visible:

- available but not considered
- considered but unused
- used in tiny quantities
- source regions with poor nearest matches
- palette warnings when the selected part type cannot represent important source colors

## Palette Diagnostics

The app now returns first-pass palette diagnostics before adding more optimization.

The current API response includes:

- unit type
- available palette count and colors
- working palette count and colors
- used palette count and colors
- available colors excluded by manual settings
- working colors that were unused
- warning when the default palette is small, such as fewer than 12 opaque colors

For lenticular builds, diagnostics should be reported separately for the normal flat mosaic and the lenticular build map because the source image and two-frame stitched build can produce different palette behavior.

The current match-quality diagnostics include the active distance model, average/max distance,
source spread, near-miss counts, the most common runner-up, and RGB comparison fields. This is
intended to explain when two cells both map to the same LEGO color but came from meaningfully
different source-color mixtures.

The app also returns an advisory recommendations layer built from those diagnostics. It surfaces
tiny-use colors, high-distance matches, noisy source colors, Lab/RGB disagreements, and strong
near-miss patterns. These are intentionally review prompts, not automatic substitutions.

Diagnostics should also report provider-source coverage when palettes are generated from live
or cached provider data. If alternate item numbers are queried, show which source IDs produced
rows and which returned zero rows.

## Palette Space Diagnostics

A useful next diagnostic is a palette map based on the actual available colors, not a generic
color wheel. The current exploratory output plots opaque Pick a Brick-available colors in Lab
`a*`/`b*` space:

- `a*` shows the green-to-red axis.
- `b*` shows the blue-to-yellow axis.
- lightness is omitted from the first 2D view.
- point size or badges can show how many selected 1x1 unit types support each color.

The app should eventually render this map in the UI and filter it by selected unit type, finish
settings, inventory constraints, and considered/used palette. The goal is to show where LEGO has
dense color information and where nearest-neighbor matching has to jump to a small number of
anchors.

Useful examples to preserve:

- Sand Blue and Earth Blue often matter as blue-gray or shadow anchors, not only as literal blues.
- Dark blues, dark greens, and dark grays can become important shadow substitutes depending on the available unit palette.
- Purple-heavy sources often need to be nudged redward or blueward because the available purple region is sparse.
- Sparse regions create sticky nearest neighbors: the mathematically closest LEGO color may become overused even when an artistically less-close anchor would read better.

## Palette Interventions

After diagnostics, add rational controls in two phases.

### A Priori Controls

Controls applied before generation:

- preserve hue diversity
- force at least one color from selected hue families
- force or protect known anchor colors for sparse palette regions
- pre-transform difficult source hues, such as nudging purples redward or blueward for the selected palette
- collapse near-duplicate colors before mapping
- prefer colors already owned or easy to buy
- cap low-value accent colors

### Post Hoc Controls

Controls applied after generation:

- identify colors under a small usage threshold
- suggest replacing tiny color counts with a nearby major color
- show similar colors that could be collapsed
- report dominant hue families
- preview substitutions before committing
- preview palette-aware substitutions, such as replacing a sticky nearest neighbor with a more intentional anchor

Next best steps:

- Upgrade from Lab Delta E 76 to CIEDE2000 if the first-pass diagnostics show meaningful wins.
- Keep a deterministic option for reproducible projects.
- Score results with both visual error and buildability.
- Treat transparent, metallic, glitter, and printed parts separately from normal opaque colors.
- Add optional dithering only after the parts-list and build-instruction UX can explain the tradeoff.

## Recommendation

Do not choose one provider as the app's permanent source of truth. Use Rebrickable as the first enrichment source because it is already represented in this repo and has strong catalog coverage, then map BrickLink and LEGO Pick a Brick IDs onto the normalized catalog for buying and availability workflows.
