const imageInput = document.querySelector("#image-input");
const primaryImageLabel = document.querySelector("#primary-image-label");
const sourcePreview = document.querySelector("#source-preview");
const sourceSizeSummary = document.querySelector("#source-size-summary");
const form = document.querySelector("#mosaic-form");
const generateButton = document.querySelector("#generate-button");
const previewButton = document.querySelector("#preview-button");
const statusBox = document.querySelector("#status");
const results = document.querySelector("#results");
const colorList = document.querySelector("#color-list");
const partsTable = document.querySelector("#parts-table");
const assetLinks = document.querySelector("#asset-links");
const chunkGrid = document.querySelector("#chunk-grid");
const saveProjectButton = document.querySelector("#save-project-button");
const loadProjectButton = document.querySelector("#load-project-button");
const projectInput = document.querySelector("#project-input");
const chunkDialog = document.querySelector("#chunk-dialog");
const chunkDialogTitle = document.querySelector("#chunk-dialog-title");
const chunkDialogImage = document.querySelector("#chunk-dialog-image");
const chunkBuiltCheckbox = document.querySelector("#chunk-built-checkbox");
const chunkDownloadLink = document.querySelector("#chunk-download-link");
const unitTypeSelect = document.querySelector("#unit-type");
const colorDistanceModelSelect = document.querySelector("#color-distance-model");
const includeTransparentInput = document.querySelector("#include-transparent");
const includeSpecialInput = document.querySelector("#include-special");
const limitInventoryColorsInput = document.querySelector("#limit-inventory-colors");
const inventoryInput = document.querySelector("#inventory-input");
const clearInventoryButton = document.querySelector("#clear-inventory-button");
const inventoryStatus = document.querySelector("#inventory-status");
const inventorySummary = document.querySelector("#inventory-summary");
const inventoryTable = document.querySelector("#inventory-table");
const paletteDiagnosticsSummary = document.querySelector("#palette-diagnostics-summary");
const paletteDiagnosticsWarnings = document.querySelector("#palette-diagnostics-warnings");
const paletteUsedList = document.querySelector("#palette-used-list");
const paletteUnusedList = document.querySelector("#palette-unused-list");
const paletteNotConsideredList = document.querySelector("#palette-not-considered-list");
const colorQualitySummary = document.querySelector("#color-quality-summary");
const colorQualityBadge = document.querySelector("#color-quality-badge");
const colorQualityRecommendations = document.querySelector("#color-quality-recommendations");
const colorQualityWarnings = document.querySelector("#color-quality-warnings");
const colorQualityHeatmaps = document.querySelector("#color-quality-heatmaps");
const colorQualityList = document.querySelector("#color-quality-list");
const projectModeSelect = document.querySelector("#project-mode");
const lenticularPanel = document.querySelector("#lenticular-panel");
const lenticularFramesInput = document.querySelector("#lenticular-frames");
const lenticularStripWidthInput = document.querySelector("#lenticular-strip-width");
const lenticularDirectionSelect = document.querySelector("#lenticular-direction");
const lenticularEffectiveAngleInput = document.querySelector("#lenticular-effective-angle");
const lenticularLeftFrameSelect = document.querySelector("#lenticular-left-frame");
const lenticularRightFrameSelect = document.querySelector("#lenticular-right-frame");
const lenticularOddColumnsFrameSelect = document.querySelector("#lenticular-odd-columns-frame");
const lenticularFrame2Input = document.querySelector("#lenticular-frame-2-input");
const lenticularFrame2Preview = document.querySelector("#lenticular-frame-2-preview");
const lenticularSummary = document.querySelector("#lenticular-summary");
const lenticularBuildNote = document.querySelector("#lenticular-build-note");
const lenticularPreparedFrames = document.querySelector("#lenticular-prepared-frames");
const lenticularTable = document.querySelector("#lenticular-table");
const lenticularWarnings = document.querySelector("#lenticular-warnings");

let selectedFile = null;
let selectedImageData = null;
let sourceImageSize = null;
let sourceFilename = null;
let latestResult = null;
let pendingProject = null;
let previewMode = false;
let activeChunkKey = null;
let inventoryCsvText = null;
let inventoryFilename = null;
let lenticularFrames = {
  2: { filename: null, imageData: null },
};
const builtChunks = new Set(JSON.parse(localStorage.getItem("mosaicBuiltChunks") || "[]"));

async function loadUnitTypes() {
  const response = await fetch("/api/unit-types");
  const unitTypes = await response.json();
  unitTypeSelect.innerHTML = "";

  for (const unitType of unitTypes) {
    const option = document.createElement("option");
    option.value = unitType.unit_type;
    option.textContent = unitType.unit_label;
    unitTypeSelect.append(option);
  }

  if ([...unitTypeSelect.options].some((option) => option.value === "cheese_slope_1x1")) {
    unitTypeSelect.value = "cheese_slope_1x1";
  }
}

async function loadColors(selectedColorNames = null) {
  const params = new URLSearchParams({
    unit_type: unitTypeSelect.value || "cheese_slope_1x1",
    include_transparent: String(includeTransparentInput.checked),
    include_special: String(includeSpecialInput.checked),
  });
  const response = await fetch(`/api/colors?${params}`);
  let colors = await response.json();
  colorList.innerHTML = "";
  const selected = selectedColorNames ? new Set(selectedColorNames) : null;
  const inventoryColors = inventoryColorNamesForUnit(unitTypeSelect.value);

  if (limitInventoryColorsInput.checked) {
    colors = colors.filter((color) => inventoryColors.has(color.lego_name));
  }

  for (const color of colors) {
    const id = `color-${color.lego_name.replaceAll(/\W+/g, "-")}`;
    const checked = selected ? selected.has(color.lego_name) : true;
    const inventoryNote = inventoryColors.has(color.lego_name) ? '<small class="inventory-owned">In inventory</small>' : "";
    const label = document.createElement("label");
    label.className = "color-option";
    label.innerHTML = `
      <input type="checkbox" name="selected-color" id="${id}" value="${escapeHtml(color.lego_name)}" ${checked ? "checked" : ""}>
      <span class="swatch" style="background:#${color.rgb}"></span>
      <span>${escapeHtml(color.lego_name)}</span>
      ${inventoryNote}
    `;
    colorList.append(label);
  }

  if (colors.length === 0) {
    const message = document.createElement("p");
    message.className = "helper-text";
    message.textContent = limitInventoryColorsInput.checked
      ? "No loaded inventory colors match the selected LEGO unit type."
      : "No colors are available for the selected LEGO unit type.";
    colorList.append(message);
  }

  if (pendingProject) {
    const project = pendingProject;
    pendingProject = null;
    applyProject(project);
  }
}

unitTypeSelect.addEventListener("change", () => {
  loadColors().catch((error) => setStatus(`Could not load colors: ${error.message}`, true));
});

includeTransparentInput.addEventListener("change", () => {
  loadColors(selectedColors()).catch((error) =>
    setStatus(`Could not load colors: ${error.message}`, true),
  );
});

includeSpecialInput.addEventListener("change", () => {
  loadColors(selectedColors()).catch((error) =>
    setStatus(`Could not load colors: ${error.message}`, true),
  );
});

limitInventoryColorsInput.addEventListener("change", () => {
  loadColors(selectedColors()).catch((error) =>
    setStatus(`Could not load colors: ${error.message}`, true),
  );
});

projectModeSelect.addEventListener("change", () => {
  updateProjectMode();
});

lenticularEffectiveAngleInput.addEventListener("input", () => {
  updateLenticularFramePreviews();
});

lenticularFrame2Input.addEventListener("change", () => {
  loadLenticularFrame(2, lenticularFrame2Input, lenticularFrame2Preview);
});

inventoryInput.addEventListener("change", async () => {
  const file = inventoryInput.files[0];
  if (!file) {
    return;
  }
  try {
    inventoryCsvText = await file.text();
    inventoryFilename = file.name;
    inventoryStatus.textContent = `Loaded ${file.name}`;
    loadColors(selectedColors()).catch((error) =>
      setStatus(`Could not load colors: ${error.message}`, true),
    );
  } catch (error) {
    setStatus(`Could not load inventory: ${error.message}`, true);
  }
});

clearInventoryButton.addEventListener("click", () => {
  inventoryCsvText = null;
  inventoryFilename = null;
  inventoryInput.value = "";
  inventoryStatus.textContent = "No inventory loaded.";
  loadColors(selectedColors()).catch((error) =>
    setStatus(`Could not load colors: ${error.message}`, true),
  );
});

imageInput.addEventListener("change", () => {
  selectedFile = imageInput.files[0] || null;
  selectedImageData = null;
  sourceImageSize = null;
  sourceFilename = selectedFile?.name || null;
  if (!selectedFile) {
    sourcePreview.style.display = "none";
    updateSourceSizeSummary();
    return;
  }
  sourcePreview.onload = () => {
    sourceImageSize = {
      width: sourcePreview.naturalWidth,
      height: sourcePreview.naturalHeight,
    };
    updateSourceSizeSummary();
  };
  sourcePreview.src = URL.createObjectURL(selectedFile);
  sourcePreview.style.display = "block";
});

for (const input of [
  document.querySelector("#target-width"),
  document.querySelector("#chunk-size"),
  document.querySelector("#crop-to-16"),
  document.querySelector("#crop-zoom"),
]) {
  input.addEventListener("input", updateSourceSizeSummary);
  input.addEventListener("change", updateSourceSizeSummary);
}

document.querySelector("#select-all").addEventListener("click", () => {
  document.querySelectorAll("input[name='selected-color']").forEach((input) => {
    input.checked = true;
  });
});

document.querySelector("#select-none").addEventListener("click", () => {
  document.querySelectorAll("input[name='selected-color']").forEach((input) => {
    input.checked = false;
  });
});

saveProjectButton.addEventListener("click", () => {
  const project = buildProject();
  if (!project.source.image_data && !selectedFile) {
    setStatus("Choose an image before saving a project.", true);
    return;
  }

  if (selectedFile && !project.source.image_data) {
    fileToDataUrl(selectedFile)
      .then((imageData) => {
        selectedImageData = imageData;
        downloadProject(buildProject());
      })
      .catch((error) => setStatus(error.message, true));
    return;
  }

  downloadProject(project);
});

loadProjectButton.addEventListener("click", () => {
  projectInput.click();
});

previewButton.addEventListener("click", () => {
  previewMode = true;
  form.requestSubmit();
});

projectInput.addEventListener("change", async () => {
  const file = projectInput.files[0];
  if (!file) {
    return;
  }

  try {
    const project = JSON.parse(await file.text());
    if (colorList.children.length === 0) {
      pendingProject = project;
    } else {
      applyProject(project);
    }
  } catch (error) {
    setStatus(`Could not load project: ${error.message}`, true);
  } finally {
    projectInput.value = "";
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedFile && !selectedImageData) {
    setStatus(
      projectModeSelect.value === "lenticular"
        ? "Choose a Frame 1 image first."
        : "Choose an image first.",
      true,
    );
    return;
  }
  if (projectModeSelect.value === "lenticular" && !lenticularFrames[2]?.imageData) {
    setStatus("Choose a Frame 2 image for lenticular planning.", true);
    return;
  }

  setLoading(true, previewMode);
  setStatus(previewMode ? "Generating preview..." : "Generating mosaic...");

  try {
    const imageData = selectedImageData || (await fileToDataUrl(selectedFile));
    selectedImageData = imageData;
    const payload = {
      filename: sourceFilename || selectedFile?.name || "source.png",
      image_data: imageData,
      ...currentSettings({ preview: previewMode }),
    };
    if (payload.project_mode === "lenticular") {
      payload.lenticular_frame_1_filename = sourceFilename || selectedFile?.name || "frame_1.png";
      payload.lenticular_frame_1_image_data = imageData;
      payload.lenticular_frame_2_filename = lenticularFrames[2]?.filename || null;
      payload.lenticular_frame_2_image_data = lenticularFrames[2]?.imageData || null;
    }

    const response = await fetch("/api/mosaics", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Mosaic generation failed.");
    }

    latestResult = await response.json();
    latestResult.mode = previewMode ? "preview" : "full";
    renderResults(latestResult);
    setStatus(previewMode ? "Preview generated." : "Mosaic generated.");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    setLoading(false, previewMode);
    previewMode = false;
  }
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((button) => button.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.add("hidden"));
    tab.classList.add("active");
    document.querySelector(`#${tab.dataset.tab}-tab`).classList.remove("hidden");
  });
});

function renderResults(data) {
  results.classList.remove("hidden");
  if (!data.job_id) {
    setStatus("Project result links are restored from file. Regenerate if outputs are missing.");
  }
  const display = activeDisplayResult(data);
  document.querySelector("#numbered-mosaic").src = display.numberedMosaic;
  document.querySelector("#result-source-preview").src =
    selectedImageData || sourcePreview.src || "";
  document.querySelector("#mosaic-size").textContent = `${display.width} x ${display.height}`;
  document.querySelector("#piece-count").textContent = display.totalPieces.toLocaleString();
  document.querySelector("#color-count").textContent = display.parts.length;
  renderInventory(display.inventory);
  renderPaletteDiagnostics(display.paletteDiagnostics);
  renderColorQuality(display.colorQuality);
  renderLenticularPlan(data.lenticular_plan);

  partsTable.innerHTML = "";
  for (const part of display.parts) {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${part.index}</td>
      <td>
        <span class="part-name">
          <span class="swatch" style="background:#${part.rgb}"></span>
          ${escapeHtml(part.lego_name)}
        </span>
      </td>
      <td>${part.count.toLocaleString()}</td>
    `;
    partsTable.append(row);
  }

  assetLinks.innerHTML = "";
  for (const [label, url] of display.assets) {
    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    link.textContent = label;
    assetLinks.append(link);
  }

  chunkGrid.innerHTML = "";
  for (const chunk of display.chunks) {
    const key = chunkKey(display.jobKey, chunk);
    const card = document.createElement("button");
    card.type = "button";
    card.className = builtChunks.has(key) ? "chunk-card built" : "chunk-card";
    card.innerHTML = `
      <span>Row ${chunk.row}, Column ${chunk.col}</span>
      <img src="${chunk.url}" alt="Mosaic chunk row ${chunk.row}, column ${chunk.col}">
    `;
    card.addEventListener("click", () => openChunkDialog(display.jobKey, chunk));
    chunkGrid.append(card);
  }
}

function activeDisplayResult(data) {
  const buildMap = data.project_mode === "lenticular" ? data.lenticular_plan?.build_map : null;
  if (buildMap) {
    const assets = [
      ["Numbered lenticular build map", buildMap.numbered_mosaic],
      ["Clean lenticular build map", buildMap.clean_mosaic],
      ["Orientation guide", buildMap.orientation_guide],
      ["Lenticular build sheets PDF", buildMap.build_sheets_pdf],
      ["Lenticular parts CSV", buildMap.parts_csv],
      ["Cell metadata CSV", buildMap.cell_metadata_csv],
      ["Cell color diagnostics CSV", buildMap.cell_color_diagnostics_csv],
      ["Color mapping diagnostics CSV", buildMap.color_mapping_diagnostics_csv],
      ["Error heatmap", buildMap.error_heatmap],
      ["Source noise heatmap", buildMap.source_noise_heatmap],
    ];
    return {
      numberedMosaic: buildMap.numbered_mosaic,
      width: buildMap.width,
      height: buildMap.height,
      totalPieces: buildMap.total_pieces,
      parts: buildMap.parts || [],
      inventory: buildMap.inventory,
      paletteDiagnostics: buildMap.palette_diagnostics,
      colorQuality: buildMap.color_quality,
      assets,
      chunks: buildMap.chunks || [],
      jobKey: `${data.job_id || "saved"}:lenticular`,
    };
  }

  return {
    numberedMosaic: data.files.numbered_mosaic,
    width: data.width,
    height: data.height,
    totalPieces: data.total_pieces,
    parts: data.parts || [],
    inventory: data.inventory,
    paletteDiagnostics: data.palette_diagnostics,
    colorQuality: data.color_quality,
    assets: [
      ["Numbered mosaic", data.files.numbered_mosaic],
      ["Clean mosaic", data.files.clean_mosaic],
      ["Palette", data.files.palette],
      ["Build sheets PDF", data.files.build_sheets_pdf],
      ["Parts CSV", data.files.parts_csv],
      ["Cell color diagnostics CSV", data.files.cell_color_diagnostics_csv],
      ["Color mapping diagnostics CSV", data.files.color_mapping_diagnostics_csv],
      ["Error heatmap", data.files.error_heatmap],
      ["Source noise heatmap", data.files.source_noise_heatmap],
      ["Manifest", data.files.manifest],
    ],
    chunks: data.files.chunks || [],
    jobKey: `${data.job_id || "saved"}:flat`,
  };
}

document.querySelector("#close-chunk-dialog").addEventListener("click", () => {
  chunkDialog.close();
});

chunkBuiltCheckbox.addEventListener("change", () => {
  if (!activeChunkKey) {
    return;
  }
  if (chunkBuiltCheckbox.checked) {
    builtChunks.add(activeChunkKey);
  } else {
    builtChunks.delete(activeChunkKey);
  }
  localStorage.setItem("mosaicBuiltChunks", JSON.stringify([...builtChunks]));
  if (latestResult) {
    renderResults(latestResult);
  }
});

function openChunkDialog(jobId, chunk) {
  activeChunkKey = chunkKey(jobId, chunk);
  chunkDialogTitle.textContent = `Chunk Row ${chunk.row}, Column ${chunk.col}`;
  chunkDialogImage.src = chunk.url;
  chunkBuiltCheckbox.checked = builtChunks.has(activeChunkKey);
  chunkDownloadLink.href = chunk.url;
  chunkDialog.showModal();
}

function chunkKey(jobId, chunk) {
  return `${jobId}:${chunk.row}:${chunk.col}`;
}

function buildProject() {
  return {
    schema: "lego-mosaic-project",
    schema_version: 2,
    saved_at: new Date().toISOString(),
    app: "LEGO Mosaic Studio",
    app_version: "0.1.0",
    source: {
      filename: sourceFilename || selectedFile?.name || null,
      image_data: selectedImageData,
    },
    inventory: {
      filename: inventoryFilename,
      csv_text: inventoryCsvText,
    },
    lenticular_frames: lenticularFrames,
    settings: currentSettings(),
    latest_result: latestResult
      ? {
          ...latestResult,
          saved_with_settings: currentSettings(),
          output_links_are_local_cache: true,
        }
      : null,
  };
}

function downloadProject(project) {
  const sourceName = project.source.filename || "mosaic";
  const baseName = sourceName.replace(/\.[^.]+$/, "").replaceAll(/[^A-Za-z0-9_-]+/g, "_");
  const blob = new Blob([JSON.stringify(project, null, 2)], {
    type: "application/json",
  });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `${baseName || "mosaic"}.mosaic.json`;
  document.body.append(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
  setStatus("Project saved.");
}

function applyProject(project) {
  if (project.schema !== "lego-mosaic-project" || ![1, 2].includes(project.schema_version)) {
    throw new Error("This is not a supported Mosaic Studio project file.");
  }

  const settings = project.settings || {};
  document.querySelector("#target-width").value = settings.target_width ?? 48;
  document.querySelector("#max-colors").value = settings.max_colors ?? 12;
  document.querySelector("#chunk-size").value = settings.chunk_size ?? 16;
  document.querySelector("#stud-px").value = settings.stud_px ?? 20;
  document.querySelector("#crop-to-16").checked = settings.crop_to_16 ?? true;
  document.querySelector("#crop-focus-x").value = settings.crop_focus_x ?? 0.5;
  document.querySelector("#crop-focus-y").value = settings.crop_focus_y ?? 0.5;
  document.querySelector("#crop-zoom").value = settings.crop_zoom ?? 1;
  document.querySelector("#edge-enhance").checked = settings.edge_enhance ?? true;
  document.querySelector("#detail-enhance").checked = settings.detail_enhance ?? true;
  projectModeSelect.value = settings.project_mode || "flat";
  lenticularFramesInput.value = settings.lenticular_frames ?? 2;
  lenticularStripWidthInput.value = settings.lenticular_strip_width ?? 1;
  lenticularDirectionSelect.value = settings.lenticular_direction || "vertical";
  lenticularEffectiveAngleInput.value = settings.lenticular_effective_viewing_angle ?? 45;
  lenticularLeftFrameSelect.value = settings.lenticular_left_frame ?? 1;
  lenticularRightFrameSelect.value = settings.lenticular_right_frame ?? 2;
  lenticularOddColumnsFrameSelect.value = settings.lenticular_odd_columns_frame ?? 1;
  updateProjectMode();
  unitTypeSelect.value = settings.unit_type || "cheese_slope_1x1";
  colorDistanceModelSelect.value = settings.color_distance_model || "lab";
  includeTransparentInput.checked = settings.include_transparent ?? false;
  includeSpecialInput.checked = settings.include_special ?? false;

  selectedFile = null;
  selectedImageData = project.source?.image_data || project.lenticular_frames?.[1]?.imageData || null;
  sourceFilename = project.source?.filename || project.lenticular_frames?.[1]?.filename || null;
  sourceImageSize = null;
  if (selectedImageData) {
    sourcePreview.onload = () => {
      sourceImageSize = {
        width: sourcePreview.naturalWidth,
        height: sourcePreview.naturalHeight,
      };
      updateSourceSizeSummary();
    };
    sourcePreview.src = selectedImageData;
    sourcePreview.style.display = "block";
  } else {
    sourcePreview.style.display = "none";
    updateSourceSizeSummary();
  }

  inventoryCsvText = project.inventory?.csv_text || null;
  inventoryFilename = project.inventory?.filename || null;
  inventoryStatus.textContent = inventoryFilename
    ? `Loaded ${inventoryFilename}`
    : "No inventory loaded.";

  loadColors(settings.selected_colors || null).catch((error) =>
    setStatus(`Could not load colors: ${error.message}`, true),
  );

  lenticularFrames = project.lenticular_frames || {
    2: { filename: null, imageData: null },
  };
  if (!lenticularFrames[2]) {
    lenticularFrames[2] = { filename: null, imageData: null };
  }
  setLenticularFramePreview(2, lenticularFrames[2]?.imageData || null);

  latestResult = project.latest_result || null;
  if (latestResult) {
    renderResults(latestResult);
  }
  setStatus("Project loaded. Generate again to refresh output files.");
}

function currentSettings(options = {}) {
  const studPx = numberValue("#stud-px");
  return {
    target_width: numberValue("#target-width"),
    max_colors: numberValue("#max-colors"),
    chunk_size: numberValue("#chunk-size"),
    stud_px: options.preview ? Math.min(studPx, 8) : studPx,
    crop_to_16: document.querySelector("#crop-to-16").checked,
    crop_focus_x: rangeValue("#crop-focus-x"),
    crop_focus_y: rangeValue("#crop-focus-y"),
    crop_zoom: rangeValue("#crop-zoom"),
    edge_enhance: document.querySelector("#edge-enhance").checked,
    detail_enhance: document.querySelector("#detail-enhance").checked,
    unit_type: unitTypeSelect.value,
    color_distance_model: colorDistanceModelSelect.value,
    include_transparent: includeTransparentInput.checked,
    include_special: includeSpecialInput.checked,
    inventory_csv: inventoryCsvText,
    project_mode: projectModeSelect.value,
    lenticular_frames: numberValue("#lenticular-frames"),
    lenticular_strip_width: numberValue("#lenticular-strip-width"),
    lenticular_direction: lenticularDirectionSelect.value,
    lenticular_effective_viewing_angle: rangeValue("#lenticular-effective-angle"),
    lenticular_left_frame: numberValue("#lenticular-left-frame"),
    lenticular_right_frame: numberValue("#lenticular-right-frame"),
    lenticular_odd_columns_frame: numberValue("#lenticular-odd-columns-frame"),
    selected_colors: selectedColors(),
  };
}

function updateProjectMode() {
  lenticularPanel.classList.toggle("hidden", projectModeSelect.value !== "lenticular");
  primaryImageLabel.textContent =
    projectModeSelect.value === "lenticular"
      ? "Drop or choose Frame 1 image"
      : "Drop or choose an image";
  if (
    projectModeSelect.value === "lenticular" &&
    unitTypeSelect.value !== "cheese_slope_1x1" &&
    [...unitTypeSelect.options].some((option) => option.value === "cheese_slope_1x1")
  ) {
    unitTypeSelect.value = "cheese_slope_1x1";
    loadColors(selectedColors()).catch((error) =>
      setStatus(`Could not load colors: ${error.message}`, true),
    );
  }
  updateLenticularFramePreviews();
}

function updateSourceSizeSummary() {
  if (!sourceImageSize) {
    sourceSizeSummary.textContent = "Choose an image to preview expected mosaic dimensions.";
    sourceSizeSummary.classList.remove("source-size-warning");
    return;
  }

  const targetWidth = numberValue("#target-width");
  const chunkSize = numberValue("#chunk-size");
  const cropToChunks = document.querySelector("#crop-to-16").checked;
  const rawHeight = Math.max(
    1,
    Math.round(targetWidth * (sourceImageSize.height / sourceImageSize.width)),
  );
  const croppedHeight =
    cropToChunks && chunkSize > 0
      ? Math.max(chunkSize, Math.floor(rawHeight / chunkSize) * chunkSize)
      : rawHeight;
  const finalHeight = Math.min(rawHeight, croppedHeight);
  const pieces = targetWidth * finalHeight;
  const parts = [
    `Source ${sourceImageSize.width} x ${sourceImageSize.height}px.`,
    `At ${targetWidth} studs wide, expected output is ${targetWidth} x ${finalHeight} studs ` +
      `(${pieces.toLocaleString()} pieces).`,
  ];

  if (cropToChunks && finalHeight !== rawHeight) {
    parts.push(`Height crops from ${rawHeight} to ${finalHeight} studs to fit ${chunkSize}-stud chunks.`);
    sourceSizeSummary.classList.add("source-size-warning");
  } else {
    sourceSizeSummary.classList.remove("source-size-warning");
  }

  sourceSizeSummary.textContent = parts.join(" ");
}

async function loadLenticularFrame(frameNumber, input, preview) {
  const file = input.files[0];
  if (!file) {
    lenticularFrames[frameNumber] = { filename: null, imageData: null };
    setLenticularFramePreview(frameNumber, null);
    return;
  }

  try {
    const imageData = await fileToDataUrl(file);
    lenticularFrames[frameNumber] = { filename: file.name, imageData };
    setLenticularFramePreview(frameNumber, imageData);
  } catch (error) {
    preview.style.display = "none";
    setStatus(`Could not load frame ${frameNumber}: ${error.message}`, true);
  }
}

function setLenticularFramePreview(frameNumber, imageData) {
  const preview = lenticularFrame2Preview;
  if (!imageData) {
    preview.removeAttribute("src");
    preview.style.display = "none";
    return;
  }
  preview.src = imageData;
  preview.style.display = "block";
  updateLenticularFramePreviews();
}

function updateLenticularFramePreviews() {
  const scale = Math.cos((rangeValue("#lenticular-effective-angle") * Math.PI) / 180);
  lenticularFrame2Preview.style.transform = `scaleX(${scale})`;
}

function renderInventory(inventory) {
  inventoryTable.innerHTML = "";
  if (!inventory) {
    inventorySummary.textContent = "Load an inventory CSV and generate to see build readiness.";
    return;
  }

  const summary = inventory.summary;
  inventorySummary.textContent =
    `${summary.total_needed.toLocaleString()} needed, ` +
    `${summary.total_missing.toLocaleString()} missing across ` +
    `${summary.missing_color_count} colors.`;

  for (const need of inventory.needs) {
    const row = document.createElement("tr");
    const missingClass = need.missing > 0 ? "inventory-missing" : "inventory-ok";
    row.innerHTML = `
      <td>
        <span class="part-name">
          <span class="swatch" style="background:#${need.rgb}"></span>
          ${escapeHtml(need.color_name)}
        </span>
      </td>
      <td>${need.needed.toLocaleString()}</td>
      <td>${need.available.toLocaleString()}</td>
      <td class="${missingClass}">${need.missing.toLocaleString()}</td>
    `;
    inventoryTable.append(row);
  }
}

function renderPaletteDiagnostics(diagnostics) {
  paletteDiagnosticsWarnings.innerHTML = "";
  paletteUsedList.innerHTML = "";
  paletteUnusedList.innerHTML = "";
  paletteNotConsideredList.innerHTML = "";

  if (!diagnostics) {
    paletteDiagnosticsSummary.textContent = "Generate a mosaic to inspect palette choices.";
    return;
  }

  paletteDiagnosticsSummary.textContent =
    `${diagnostics.used_count} used from ${diagnostics.working_count} considered ` +
    `(${diagnostics.available_count} available for ${diagnostics.unit_type}).`;

  for (const warning of diagnostics.warnings || []) {
    const item = document.createElement("li");
    item.textContent = warning;
    paletteDiagnosticsWarnings.append(item);
  }

  renderDiagnosticColors(paletteUsedList, diagnostics.used_palette || [], { showCount: true });
  renderDiagnosticColors(paletteUnusedList, diagnostics.considered_not_used || []);
  renderDiagnosticColors(paletteNotConsideredList, diagnostics.available_not_considered || []);
}

function renderDiagnosticColors(container, colors, options = {}) {
  if (colors.length === 0) {
    const empty = document.createElement("span");
    empty.className = "diagnostic-empty";
    empty.textContent = "None";
    container.append(empty);
    return;
  }

  for (const color of colors) {
    const chip = document.createElement("span");
    chip.className = "diagnostic-color-chip";
    const count = options.showCount && color.count ? ` (${color.count.toLocaleString()})` : "";
    chip.innerHTML = `
      <span class="swatch" style="background:#${color.rgb}"></span>
      <span>${escapeHtml(color.lego_name)}${count}</span>
    `;
    container.append(chip);
  }
}

function renderColorQuality(quality) {
  colorQualityRecommendations.innerHTML = "";
  colorQualityWarnings.innerHTML = "";
  colorQualityHeatmaps.innerHTML = "";
  colorQualityList.innerHTML = "";

  if (!quality) {
    colorQualitySummary.textContent = "Generate a mosaic to inspect color quality.";
    updateColorQualityBadge(0);
    return;
  }

  const colors = quality.colors || [];
  const recommendations = quality.recommendations || [];
  updateColorQualityBadge(recommendations.length);
  colorQualitySummary.textContent =
    `${quality.total_cells.toLocaleString()} cells across ${colors.length} used colors. ` +
    `${quality.distance_model === "lab" ? "Perceptual Lab" : "RGB"} distance is active; ` +
    `${recommendations.length} recommendations surfaced.`;

  renderColorQualityRecommendations(recommendations);

  for (const warning of quality.warnings || []) {
    const item = document.createElement("li");
    item.textContent = warning;
    colorQualityWarnings.append(item);
  }

  const heatmaps = [
    ["Error heatmap", quality.error_heatmap, "Higher color-distance cells are darker red."],
    [
      "Source noise heatmap",
      quality.source_noise_heatmap,
      "Higher source variation within a cell is darker red.",
    ],
  ];
  for (const [label, url, description] of heatmaps) {
    if (!url) {
      continue;
    }
    const link = document.createElement("a");
    link.className = "quality-heatmap-card";
    link.href = url;
    link.target = "_blank";
    link.innerHTML = `
      <span>${label}</span>
      <img src="${url}" alt="${label}">
      <small>${description}</small>
    `;
    colorQualityHeatmaps.append(link);
  }

  for (const color of colors) {
    const card = document.createElement("article");
    card.className = "quality-card";
    card.innerHTML = `
      <div class="quality-card-header">
        <span class="swatch" style="background:#${color.rgb}"></span>
        <strong>${escapeHtml(color.lego_name)}</strong>
      </div>
      <dl>
        <div><dt>Use</dt><dd>${color.count.toLocaleString()} cells (${color.percent}%)</dd></div>
        <div><dt>Average source</dt><dd><span class="swatch" style="background:#${color.avg_source_rgb}"></span>#${color.avg_source_rgb}</dd></div>
        <div><dt>Distance</dt><dd>avg ${color.avg_distance}, max ${color.max_distance}</dd></div>
        <div><dt>RGB compare</dt><dd>avg ${color.avg_rgb_distance}; ${color.rgb_disagreement_cells.toLocaleString()} different cells</dd></div>
        <div><dt>Source spread</dt><dd>${color.avg_source_spread}</dd></div>
        <div><dt>Near misses</dt><dd>${color.near_miss_cells.toLocaleString()} cells</dd></div>
        <div><dt>Common runner-up</dt><dd>${escapeHtml(color.most_common_runner_up)}</dd></div>
        <div><dt>RGB runner-up</dt><dd>${escapeHtml(color.most_common_rgb_runner_up)}</dd></div>
      </dl>
    `;
    colorQualityList.append(card);
  }
}

function updateColorQualityBadge(count) {
  colorQualityBadge.textContent = count.toLocaleString();
  colorQualityBadge.classList.toggle("hidden", count === 0);
  colorQualityBadge.classList.toggle("tab-badge-warning", count > 0);
}

function renderColorQualityRecommendations(recommendations) {
  if (recommendations.length === 0) {
    const empty = document.createElement("div");
    empty.className = "recommendation-empty";
    empty.textContent = "No high-priority color quality recommendations.";
    colorQualityRecommendations.append(empty);
    return;
  }

  for (const recommendation of recommendations) {
    const card = document.createElement("article");
    card.className = `recommendation-card recommendation-${recommendation.kind}`;
    card.innerHTML = `
      <div class="recommendation-header">
        <span class="recommendation-kind">${escapeHtml(formatRecommendationKind(recommendation.kind))}</span>
        <span class="part-name">
          <span class="swatch" style="background:#${recommendation.rgb}"></span>
          ${escapeHtml(recommendation.lego_name)}
        </span>
      </div>
      <strong>${escapeHtml(recommendation.title)}</strong>
      <p>${escapeHtml(recommendation.reason)}</p>
      <small>${escapeHtml(recommendation.suggestion)}</small>
    `;
    colorQualityRecommendations.append(card);
  }
}

function formatRecommendationKind(kind) {
  return String(kind).replaceAll("-", " ");
}

function renderLenticularPlan(plan) {
  lenticularTable.innerHTML = "";
  lenticularWarnings.innerHTML = "";
  lenticularPreparedFrames.innerHTML = "";
  lenticularBuildNote.classList.add("hidden");
  lenticularBuildNote.textContent = "";
  if (!plan) {
    lenticularSummary.textContent = "Switch Project mode to Lenticular planning and generate to see a striping estimate.";
    return;
  }

  lenticularSummary.innerHTML = `
    <strong>Lenticular planning notes</strong>
    <ul>
      <li>Upload one image for each frame.</li>
      <li>The app automatically prepares and stitches the images.</li>
      <li>Start with 2 frames and a strip width of 1.</li>
      <li>Use 1x1 cheese slopes for the strongest lenticular effect.</li>
      <li>Verify the left and right viewing previews before generating the build map.</li>
    </ul>
  `;

  plan.estimated_cells_by_frame.forEach((count, index) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>Frame ${index + 1}</td>
      <td>${count.toLocaleString()}</td>
    `;
    lenticularTable.append(row);
  });

  const stitchedPreview = plan.stitched_preview;
  if (stitchedPreview) {
    const preview = stitchedPreview;
    const card = document.createElement("a");
    card.className = "prepared-frame-card stitched-preview-card";
    card.href = preview.url;
    card.target = "_blank";
    card.innerHTML = `
      <span>Stitched preview</span>
      <img src="${preview.url}" alt="Lenticular stitched preview">
      <small>${preview.strip_width}-stud ${preview.direction} strips; odd columns frame ${preview.odd_columns_frame}, even columns frame ${preview.even_columns_frame}</small>
    `;
    lenticularPreparedFrames.append(card);
  }

  if (plan.build_map) {
    const buildMap = plan.build_map;
    const sourceWidth = plan.source_frame_width || buildMap.width;
    const sourceHeight = plan.source_frame_height || buildMap.height;
    const physicalWidth = plan.physical_build_width || buildMap.width;
    const physicalHeight = plan.physical_build_height || buildMap.height;
    lenticularBuildNote.classList.remove("hidden");
    lenticularBuildNote.textContent =
      `The physical build is ${physicalWidth} x ${physicalHeight} studs. ` +
      `${plan.frames} ${sourceWidth} x ${sourceHeight}-stud source view grids are interleaved into this build.`;
    const chunkCount = (buildMap.chunks || []).length;
    const card = document.createElement("a");
    card.className = "prepared-frame-card stitched-preview-card";
    card.href = buildMap.numbered_mosaic;
    card.target = "_blank";
    card.innerHTML = `
      <span>Lenticular build map</span>
      <img src="${buildMap.numbered_mosaic}" alt="Numbered lenticular build map">
      <small>${buildMap.width} x ${buildMap.height} ${buildMap.unit_type}; ${buildMap.total_pieces.toLocaleString()} pieces across ${buildMap.color_count} colors; ${chunkCount} chunk pages</small>
    `;
    lenticularPreparedFrames.append(card);

    const links = [
      ["Clean lenticular mosaic", buildMap.clean_mosaic],
      ["Orientation guide", buildMap.orientation_guide],
      ["Lenticular build sheets PDF", buildMap.build_sheets_pdf],
      ["Lenticular parts CSV", buildMap.parts_csv],
      ["Cell metadata CSV", buildMap.cell_metadata_csv],
      ["Cell color diagnostics CSV", buildMap.cell_color_diagnostics_csv],
      ["Color mapping diagnostics CSV", buildMap.color_mapping_diagnostics_csv],
      ["Error heatmap", buildMap.error_heatmap],
      ["Source noise heatmap", buildMap.source_noise_heatmap],
    ];
    for (const [label, url] of links) {
      const link = document.createElement("a");
      link.href = url;
      link.target = "_blank";
      link.textContent = label;
      lenticularPreparedFrames.append(link);
    }

    if (buildMap.palette_diagnostics) {
      const section = document.createElement("div");
      section.className = "diagnostic-section stitched-preview-card";
      section.innerHTML = `
        <h3>Lenticular Palette</h3>
        <div class="inventory-summary">
          ${buildMap.palette_diagnostics.used_count} used from ${buildMap.palette_diagnostics.working_count} considered
          (${buildMap.palette_diagnostics.available_count} available).
        </div>
        <div class="diagnostic-color-grid"></div>
      `;
      lenticularPreparedFrames.append(section);
      renderDiagnosticColors(
        section.querySelector(".diagnostic-color-grid"),
        buildMap.palette_diagnostics.used_palette || [],
        { showCount: true },
      );
    }
  }

  for (const frame of plan.prepared_frames || []) {
    const card = document.createElement("a");
    card.className = "prepared-frame-card";
    card.href = frame.url;
    card.target = "_blank";
    card.innerHTML = `
      <span>Frame ${frame.frame} pre-distorted view</span>
      <img src="${frame.url}" alt="Pre-distorted lenticular view ${frame.frame}">
      <small>${Math.round(frame.horizontal_scale * 100)}% horizontal scale (${frame.predistortion_percent}% pre-distortion)</small>
    `;
    lenticularPreparedFrames.append(card);
  }

  for (const warning of plan.warnings) {
    const detail = document.createElement("li");
    detail.textContent = warning;
    lenticularWarnings.append(detail);
  }

  const advancedItem = document.createElement("li");
  advancedItem.className = "advanced-details-item";
  advancedItem.innerHTML = `
    <details class="advanced-details">
      <summary>Advanced details</summary>
      <ul>
        <li>${plan.frames} frames, ${plan.strip_width}-stud strips, ${plan.cells_per_cycle} studs per cycle, ${plan.cycles} cycles.</li>
        <li>Effective viewing angle ${plan.effective_viewing_angle}° gives ${Math.round(plan.recommended_horizontal_scale * 100)}% horizontal scale (${plan.recommended_horizontal_predistortion_percent}% pre-distortion).</li>
        <li>Frame ${plan.left_frame} appears from the left viewing angle; frame ${plan.right_frame} appears from the right viewing angle.</li>
        <li>Odd columns use frame ${plan.odd_columns_frame}; even columns use frame ${plan.even_columns_frame}.</li>
      </ul>
    </details>
  `;
  lenticularWarnings.prepend(advancedItem);
}

function selectedColors() {
  return [...document.querySelectorAll("input[name='selected-color']:checked")].map(
    (input) => input.value,
  );
}

function inventoryColorNamesForUnit(unitType) {
  if (!inventoryCsvText) {
    return new Set();
  }

  const lines = inventoryCsvText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length < 2) {
    return new Set();
  }

  const headers = splitCsvLine(lines[0]).map((header) => header.trim());
  const unitIndex = headers.indexOf("unit_type");
  const colorIndex = headers.indexOf("color_name");
  const quantityIndex = headers.indexOf("quantity");
  const colors = new Set();

  if (unitIndex === -1 || colorIndex === -1) {
    return colors;
  }

  for (const line of lines.slice(1)) {
    const values = splitCsvLine(line);
    const quantity = quantityIndex === -1 ? 1 : Number.parseInt(values[quantityIndex] || "0", 10);
    if (values[unitIndex] === unitType && quantity > 0) {
      colors.add(values[colorIndex]);
    }
  }

  return colors;
}

function splitCsvLine(line) {
  const values = [];
  let current = "";
  let inQuotes = false;

  for (let index = 0; index < line.length; index += 1) {
    const char = line[index];
    const next = line[index + 1];
    if (char === '"' && next === '"') {
      current += '"';
      index += 1;
    } else if (char === '"') {
      inQuotes = !inQuotes;
    } else if (char === "," && !inQuotes) {
      values.push(current.trim());
      current = "";
    } else {
      current += char;
    }
  }

  values.push(current.trim());
  return values;
}

function numberValue(selector) {
  return Number.parseInt(document.querySelector(selector).value, 10);
}

function rangeValue(selector) {
  return Number.parseFloat(document.querySelector(selector).value);
}

function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("Could not read image."));
    reader.readAsDataURL(file);
  });
}

function setLoading(isLoading, isPreview = false) {
  generateButton.disabled = isLoading;
  previewButton.disabled = isLoading;
  generateButton.textContent = isLoading && !isPreview ? "Generating..." : "Generate";
  previewButton.textContent = isLoading && isPreview ? "Previewing..." : "Preview";
}

function setStatus(message, isError = false) {
  statusBox.textContent = message;
  statusBox.style.color = isError ? "#a70f1d" : "";
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

loadUnitTypes()
  .then(() => loadColors())
  .catch((error) => {
    setStatus(`Could not load colors: ${error.message}`, true);
  });
