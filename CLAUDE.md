# CLAUDE.md — LEGO Mosaic Studio

Project context for AI coding assistants. Keep this file up to date as work lands.

**Ground-truth rule**: Before marking any task complete, verify against the actual source files — do not rely on memory or prior session claims. The broken state described below was confirmed by reading `mosaic.py`, `api.py`, and `app.js` directly in June 2026.

---

## What This Is

A local private web app for generating LEGO mosaic build plans from photos.

- **Backend**: FastAPI + Python 3.14, lives in `Projects/active/mosaic-studio/`
- **Frontend**: vanilla JS + HTML, served as static files at `Projects/active/mosaic-studio/static/`
- **Output**: local artifacts under `Projects/active/mosaic-studio/outputs/` — never committed
- **Tests**: `Projects/active/mosaic-studio/tests/`
- **Toolchain**: `uv` for Python env, `ruff` for lint, `mypy` optional

---

## How to Run

```bash
# Start the development server (localhost:8000)
cd ../mosaic-studio
uv run python serve.py

# Run the full test suite, stop on first failure
uv run pytest tests/ -x

# Run tests with verbose output
uv run pytest tests/ -v

# Lint
uv run ruff check .
```

Do not run `playwright install` — Chromium is pre-installed in the managed environment.

---

## Key Files and Responsibilities

| File | Purpose |
|---|---|
| `Projects/active/mosaic-studio/mosaic.py` | Core image pipeline: compose, resize, filter, quantize, render, lenticular stitching |
| `Projects/active/mosaic-studio/models.py` | Dataclasses and Path constants |
| `Projects/active/mosaic-studio/api.py` | FastAPI routes, request model, response builders |
| `Projects/active/mosaic-studio/static/app.js` | Frontend logic |
| `Projects/active/mosaic-studio/static/index.html` | Single-page layout |
| `Projects/active/mosaic-studio/static/styles.css` | Styles |
| `Projects/active/mosaic-studio/data/available_colors.csv` | Master LEGO color catalog |
| `Projects/active/mosaic-studio/data/unit_palettes.csv` | Available colors per unit type |
| `Projects/active/mosaic-studio/tests/` | Integration + unit tests |

### Do Not Modify

- `Projects/active/mosaic-studio/cli.py` — standalone CLI, not part of the web app
- Anything under `Projects/active/mosaic-studio/outputs/` — generated artifacts, not source

---

## Current Broken State — Fix Before Adding Features

Commit `cda19ef` created `models.py` with the correct `LenticularPlan` (four new dimension fields) and updated the test file to use the new API, but did **not** finish the implementation in `mosaic.py` or `api.py`. **Five tests currently fail.**

```
test_lenticular_plan_estimates_frame_cells           — TypeError: unexpected kwarg 'source_frame_width'
test_lenticular_build_map_maps_frames_before_stitching — same
test_lenticular_plan_strip_width_counts_physical_cycles — same
test_lenticular_plan_horizontal_doubles_physical_height — same
test_mosaic_api_returns_lenticular_plan              — KeyError: 'source_frame_width'
```

### Fix 1 — `mosaic.py` lines 98–112: add four fields to `LenticularPlan` (before `frames`)

```python
@dataclass(frozen=True)
class LenticularPlan:
    source_frame_width: int       # ADD — width of each input source frame in studs
    source_frame_height: int      # ADD — height of each input source frame in studs
    physical_build_width: int     # ADD — stitched build width (source_frame_width × frames for vertical)
    physical_build_height: int    # ADD — stitched build height (source_frame_height × frames for horizontal)
    frames: int
    strip_width: int
    # ... rest unchanged
```

### Fix 2 — `mosaic.py` line 305: update `build_lenticular_plan` signature and body

```python
def build_lenticular_plan(
    source_frame_width: int,    # renamed from: width
    source_frame_height: int,   # renamed from: height
    unit_type: str,
    frames: int,
    strip_width: int,
    direction: str,
    effective_viewing_angle: float = 45.0,
    left_frame: int = 1,
    right_frame: int = 2,
    odd_columns_frame: int = 1,
) -> LenticularPlan:
    # Add after validation:
    physical_build_width = source_frame_width * frames if direction == "vertical" else source_frame_width
    physical_build_height = source_frame_height * frames if direction == "horizontal" else source_frame_height
    axis_length = physical_build_width if direction == "vertical" else physical_build_height
    cross_axis_length = physical_build_height if direction == "vertical" else physical_build_width
    # ... rest of body unchanged except the return:
    return LenticularPlan(
        source_frame_width=source_frame_width,
        source_frame_height=source_frame_height,
        physical_build_width=physical_build_width,
        physical_build_height=physical_build_height,
        frames=frames,
        # ... all existing fields unchanged
    )
```

### Fix 3 — `api.py` lines 272–285: remove pre-doubling, pass new kwargs

```python
# REMOVE these two lines:
# plan_width = width * 2 if request.lenticular_direction == "vertical" else width
# plan_height = height * 2 if request.lenticular_direction == "horizontal" else height

plan = build_lenticular_plan(
    source_frame_width=width,    # was: width=plan_width
    source_frame_height=height,  # was: height=plan_height
    unit_type=request.unit_type,
    # ... rest unchanged
)
```

### Fix 4 — `api.py` lines 382–403: add four keys to lenticular return dict

```python
return {
    "source_frame_width": plan.source_frame_width,      # ADD
    "source_frame_height": plan.source_frame_height,    # ADD
    "physical_build_width": plan.physical_build_width,  # ADD
    "physical_build_height": plan.physical_build_height, # ADD
    "frames": plan.frames,
    # ... rest unchanged
}
```

**Verify**: `uv run pytest tests/ -x` must be green before any other work lands.

---

## Near-Term Task Queue

Work these in order. Each is a separate commit.

---

### Task 1 — Fix lenticular dimension tests [BLOCKER, ~1 hour]

See "Current Broken State" above. No new logic — pure completion of cda19ef.

---

### Task 2 — Color Quality tab badge [30 min, JS only]

**What**: Show an amber count badge on the Color Quality tab when recommendations exist.

**CSS already present** in `styles.css`: `.tab-badge` and `.tab-badge-warning`. No HTML change needed.

**Add at the end of `renderColorQuality(quality)` in `app.js` (line 750):**

```javascript
// Badge on Color Quality tab
const tab = document.querySelector('.tab[data-tab="color-quality"]');
let badge = tab.querySelector('.tab-badge');
if (!quality || (quality.recommendations || []).length === 0) {
  badge?.remove();
} else {
  if (!badge) {
    badge = document.createElement('span');
    badge.className = 'tab-badge tab-badge-warning';
    tab.append(badge);
  }
  badge.textContent = quality.recommendations.length;
}
```

**Verify**: generate a mosaic, check that the Color Quality tab shows an amber number badge. Generate one with a clean palette and confirm the badge disappears.

---

### Task 3 — Expected output height display [1–2 hours, frontend only]

**What**: Show `{W} × {H} studs` below the source preview, updating live as width/zoom/crop settings change.

**Spec**: `docs/spec-crop-composition-ux.md` section B.

**`index.html`** — add after the `.preview-frame` div (around line 51):

```html
<p id="expected-size" class="expected-size-display"></p>
```

**`app.js`** — add module-level state and functions:

```javascript
// Module-level (near other let declarations at top)
let naturalW = 0, naturalH = 0;

// expectedSize mirrors _resize_image in mosaic.py exactly.
// crop_zoom does NOT change aspect ratio (confirmed: _compose_image is a symmetric center crop).
// Do NOT pass zoom to this function — zoom has no effect on the output size.
function expectedSize(w, h, targetWidth, cropToChunk, chunkSize) {
  const rawH = Math.round(targetWidth * (h / w));
  if (!cropToChunk) return { width: targetWidth, height: rawH, rawH };
  const snapped = Math.min(rawH, Math.max(chunkSize, Math.floor(rawH / chunkSize) * chunkSize));
  return { width: targetWidth, height: snapped, rawH };
}

function updateExpectedSize() {
  const el = document.querySelector('#expected-size');
  if (!el) return;
  if (!naturalW || !naturalH) { el.textContent = ''; return; }
  const targetWidth = numberValue('#target-width');
  const cropToChunk = document.querySelector('#crop-to-16').checked;
  const chunkSize = numberValue('#chunk-size');
  const { width, height, rawH } = expectedSize(naturalW, naturalH, targetWidth, cropToChunk, chunkSize);
  const trimNote = (height !== rawH) ? ` (trimmed from ${rawH} to fit chunks)` : '';
  el.textContent = `${width} × ${height} studs${trimNote}`;
}
```

**In the `imageInput` change handler** (line 196), after `sourcePreview.src = URL.createObjectURL(selectedFile)`:

```javascript
sourcePreview.addEventListener('load', () => {
  naturalW = sourcePreview.naturalWidth;
  naturalH = sourcePreview.naturalHeight;
  updateExpectedSize();
}, { once: true });
```

**Wire live updates** (add with other event listeners):

```javascript
document.querySelector('#target-width').addEventListener('input', updateExpectedSize);
document.querySelector('#crop-to-16').addEventListener('change', updateExpectedSize);
// Note: #crop-zoom does NOT need to trigger updateExpectedSize — zoom does not change the output size.
// The crop overlay (Task 5) DOES repaint on zoom changes.
```

**`styles.css`** — add:

```css
.expected-size-display {
  color: var(--muted);
  font-size: 0.85em;
  margin: 0.25rem 0 0;
  min-height: 1.2em;
}
```

**Verify**: load an image, confirm size appears; change width and confirm it updates; check crop-to-16 toggle; confirm trim note appears when height doesn't divide evenly.

**Important constraint**: `crop_zoom` has no effect on the height calculation. Confirmed by reading `_compose_image` — zoom is a centered symmetric crop that preserves aspect ratio. Do not add zoom to the formula.

---

### Task 4 — Lenticular physical-build note [30 min, JS only]

**What**: After a lenticular build, show the physical build dimensions alongside the source frame dimensions.

**Depends on**: Task 1 (needs `source_frame_width` and `physical_build_width` in the API response).

**In `renderLenticularPlan()` in `app.js` (line 855)**, inside the `if (plan.build_map)` block, prepend before the static UL in `lenticularSummary`:

```javascript
const noteEl = document.createElement('p');
noteEl.className = 'lenticular-build-note';
const axis = plan.direction === 'vertical' ? 'width' : 'height';
noteEl.textContent =
  `Physical build: ${plan.physical_build_width} × ${plan.physical_build_height} studs. ` +
  `Two ${plan.source_frame_width}-wide source views interleaved into the ` +
  `${plan.direction === 'vertical' ? 'doubled-width' : 'doubled-height'} build.`;
lenticularSummary.prepend(noteEl);
```

**Verify**: generate a lenticular build, check that the results panel shows the physical vs source frame note before the planning UL.

---

### Task 5 — Crop overlay canvas [3–4 hours, frontend only]

**What**: Show a live overlay on the source preview indicating which part of the image will become the mosaic.

**Spec**: `docs/spec-crop-composition-ux.md` section A.

**Implementation outline:**

1. **`styles.css`**: add `position: relative` to `.preview-frame`. Add `#crop-overlay { position: absolute; top: 0; left: 0; pointer-events: none; }`.

2. **`index.html`**: inside `.preview-frame`, after `<img id="source-preview">`:
   ```html
   <canvas id="crop-overlay"></canvas>
   ```

3. **`app.js`**: create `drawCropOverlay()`:

```javascript
function drawCropOverlay() {
  const canvas = document.querySelector('#crop-overlay');
  const img = sourcePreview;
  if (!canvas || !img.naturalWidth) return;

  // Match canvas to rendered image size
  const rect = img.getBoundingClientRect();
  canvas.width = rect.width;
  canvas.height = rect.height;
  canvas.style.width = rect.width + 'px';
  canvas.style.height = rect.height + 'px';

  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  const zoom = parseFloat(document.querySelector('#crop-zoom').value) || 1;
  const focusX = parseFloat(document.querySelector('#crop-focus-x').value) || 0.5;
  const focusY = parseFloat(document.querySelector('#crop-focus-y').value) || 0.5;

  // Crop box: 1/zoom fraction of image, centered at focus point, clamped to edges
  const boxW = canvas.width / zoom;
  const boxH = canvas.height / zoom;
  const maxLeft = canvas.width - boxW;
  const maxTop = canvas.height - boxH;
  const left = Math.max(0, Math.min(maxLeft, maxLeft * focusX));
  const top = Math.max(0, Math.min(maxTop, maxTop * focusY));

  // Dark mask outside crop box
  ctx.fillStyle = 'rgba(0,0,0,0.45)';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.clearRect(left, top, boxW, boxH);

  // White crop border
  ctx.strokeStyle = 'rgba(255,255,255,0.85)';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(left, top, boxW, boxH);

  // Focus crosshair dot
  const dotX = left + boxW * focusX;
  const dotY = top + boxH * focusY;
  ctx.fillStyle = 'rgba(255,255,255,0.9)';
  ctx.beginPath();
  ctx.arc(dotX, dotY, 4, 0, Math.PI * 2);
  ctx.fill();
}
```

4. Call `drawCropOverlay()` on: image `load` event, `#crop-zoom` input, `#crop-focus-x` input, `#crop-focus-y` input, `#target-width` input, window `resize`.

5. **Conditional focus sliders**: show `#crop-focus-x` and `#crop-focus-y` rows only when `crop_zoom > 1`:
```javascript
function updateFocusSliderVisibility() {
  const zoom = parseFloat(document.querySelector('#crop-zoom').value) || 1;
  const show = zoom > 1;
  document.querySelector('#crop-focus-x').closest('label').style.display = show ? '' : 'none';
  document.querySelector('#crop-focus-y').closest('label').style.display = show ? '' : 'none';
}
document.querySelector('#crop-zoom').addEventListener('input', updateFocusSliderVisibility);
updateFocusSliderVisibility(); // run on init
```

**Verify**: load an image, drag crop-zoom slider, confirm mask and border appear and update. At zoom=1, confirm focus sliders hide. At zoom>1, confirm focus sliders appear and moving them repositions the box.

---

## Deferred / Backlog

### `models.py` full wiring (structural, zero behavior change)

`mosaic.py` still defines all 12 dataclasses inline and never imports from `models.py`. `models.py` is orphaned — nothing imports it. Do as a standalone structural commit once Task 1 is complete:

1. Delete `mosaic.py` lines 17–178 (the two Path constants and all 12 dataclasses)
2. Add import block at the top of `mosaic.py` (after stdlib imports):
   ```python
   from models import (
       DEFAULT_COLOR_CATALOG, DEFAULT_UNIT_PALETTES,
       LegoColor, UnitPaletteColor, MosaicOptions, MosaicPart,
       InventoryItem, InventoryNeed, LenticularPlan,
       LenticularFrameAsset, LenticularStitchedAsset,
       LenticularBuildMapAsset, MosaicChunk, MosaicResult,
   )
   ```
3. Add backward-compat re-export block at the bottom of `mosaic.py`:
   ```python
   # Re-export for backward compatibility (api.py imports from mosaic)
   from models import (  # noqa: F401
       DEFAULT_COLOR_CATALOG, DEFAULT_UNIT_PALETTES,
       LegoColor, UnitPaletteColor, MosaicOptions, MosaicPart,
       InventoryItem, InventoryNeed, LenticularPlan,
       LenticularFrameAsset, LenticularStitchedAsset,
       LenticularBuildMapAsset, MosaicChunk, MosaicResult,
   )
   ```
4. Verify `uv run pytest tests/ -x` still passes.

### Palette Map diagnostic

See full spec: `docs/spec-palette-map-ux.md`.

All backend data is already in the API response under `palette_diagnostics`:
- `available_palette`, `working_palette`, `used_palette` — with RGB values for all colors
- `color_quality.colors` — per-used-color: `near_miss_cells`, `most_common_runner_up`, `avg_distance`, `count`

Pure frontend implementation (~150 lines, no library):
- `<details>` section inside Palette tab, above the used/unused/available chip grids
- 320×320 canvas: CIE Lab a*/b* coordinate space
- RGB → Lab conversion (~20 lines, standard sRGB → XYZ → Lab math)
- 32×32 grid Voronoi approximation (fill each cell with nearest dot color at 8% opacity)
- Dot rendering: size by usage count, amber ring for sticky anchors (near_miss_cells > 25% of count)
- Hover tooltips: color name, count, distance, runner-up
- Lazy render: only construct canvas when `<details>` is first opened (`toggle` event)

### Project schema migration

See full spec: `docs/spec-project-schema-migration.md`.

Current schema version is 2. Three new top-level keys planned for v3:
- `source_advisory_flags` — records crop/text advisory state for round-trip restore
- `palette_interventions` — locked/excluded/anchor colors (reserves key for roadmap step 3)
- `per_frame_horizontal_scale` — per-frame calibration override for lenticular

Defer until a roadmap item that would populate one of these keys is ready to ship.

### Chunk overlay / build-section visualization

Client-side canvas overlay on the numbered mosaic image showing chunk boundaries. All data in the API response (`chunk_size`, `width`, `height`, `chunks` list). Implement after Task 5 (crop overlay) — same canvas overlay pattern.

### Lenticular planning depth

Backlog. Cheese-slope viewing-angle math, per-frame crop settings, calibration test strips. No action until real builds reveal the gaps.

---

## Architecture Notes

### Image pipeline (`mosaic.py`)

```
_open_source_image
  → _compose_image(focus_x, focus_y, zoom)   # center crop: 1/zoom fraction, clamped at focus
  → _resize_image(target_width, crop_to_16, chunk_size)
  → _apply_filters(edge_enhance, detail_enhance)
  → _quantize_pixels(max_colors, random_state)   # KMeans in Lab space
  → generate_mosaic / _render_mosaic
```

**Height formula in `_resize_image`** (mirrors the JS `expectedSize` function):
```python
target_height = max(1, round(target_width * aspect_ratio))
# if crop_to_16:
crop_height = max(chunk_size, (height // chunk_size) * chunk_size)  # floor to chunk multiple
crop_height = min(crop_height, height)                               # never exceeds actual
```
This trims rows from the bottom/top — it does **not** pad. "Crop to chunk" means rows are removed, not added.

**`crop_zoom` does not change aspect ratio.** Zoom is a symmetric center crop. The aspect ratio entering `_resize_image` is the same as the source image regardless of zoom value.

### Lenticular pipeline

```
prepare_lenticular_frame_asset (per frame)  # horizontal pre-distortion: scale by cos(viewing_angle)
  → build_lenticular_stitched_asset         # stitch: alternate columns from each frame
  → generate_lenticular_build_map           # full LEGO mapping of the stitched image
```

**Dimension semantics:**
- `source_frame_width/height`: stud grid of each independent source view
- `physical_build_width/height`: final stitched build (`source_frame_width × frames` for vertical direction)
- For two vertical frames: 32×32 source → 64×32 physical build
- For two horizontal frames: 32×32 source → 32×64 physical build

### Color quality system

Backend (`api.py`): `_build_color_quality_recommendations` generates up to 8 recommendations, sorted by severity, across five kinds:
- `tiny-use` — color used in <8 cells or <1% of build
- `high-distance` — avg Lab ΔE ≥ 18 (or RGB ≥ 80)
- `noisy-source` — avg source spread ≥ 45 (cells contain mixed source colors)
- `near-miss` — >25% of cells had a close alternate
- `model-disagreement` — >20% of cells differ from RGB matching

Frontend: CSS for `tab-badge` and `tab-badge-warning` in `styles.css`. JS badge insertion in `renderColorQuality()` not yet implemented (Task 2).

### Project save/load

`buildProject()` / `applyProject()` in `app.js`. Current schema version: 2. Files embed source images as base64 data URLs (can produce large files for lenticular projects with multiple high-res source images). See `docs/spec-project-schema-migration.md` for the v3 plan including the 800 KB embedding cap and migration function.

---

## Docs Index

| File | Contents |
|---|---|
| `docs/architecture-ux-review.md` | Full architecture and UX review of the initial codebase |
| `docs/spec-crop-composition-ux.md` | Spec for guided crop/composition UX (Tasks 3 and 5) |
| `docs/spec-palette-map-ux.md` | Spec for the Palette Map Lab a*/b* diagnostic |
| `docs/spec-project-schema-migration.md` | Spec for schema v3 migration and image embedding |
| `docs/best-in-class-assessment.md` | Prior art and best-in-class feature assessment |
| `docs/inventory-and-color-strategy.md` | Inventory management and color strategy notes |
| `docs/lenticular-mode.md` | Lenticular mode deep-dive notes |
