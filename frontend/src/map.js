import { API_BASE, LOCATION_PRESETS, formatUtcClock } from "./utils.js";
import { createTimelineController } from "./timeline.js";
import { createInspector } from "./inspector.js";
import { LayerManager } from "./layers.js";

let map;
let layerManager;
let frames = [];
let timeline;
let inspector;
let initialFitDone = false;
let currentFrameIndex = 0;

const BASEMAPS = {
  dark: {
    url: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    attr: '&copy; <a href="https://carto.com/">CARTO</a> &copy; OSM',
  },
  light: {
    url: "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    attr: '&copy; <a href="https://openstreetmap.org">OpenStreetMap</a>',
  },
};

let baseLayer = null;

function initMap() {
  map = L.map("map", {
    center: [30.0, 70.0],
    zoom: 5,
    zoomControl: false,
    attributionControl: false,
  });

  L.control.zoom({ position: "bottomleft" }).addTo(map);
  L.control.attribution({ position: "bottomleft", prefix: false }).addTo(map);
  setBasemap("dark");

  layerManager = new LayerManager(map);
  layerManager.onLegendChange = updateLegendUi;

  inspector = createInspector(map);
  timeline = createTimelineController({
    onFrameChange: (idx) => showFrame(idx),
    onPlayStateChange: () => {},
  });

  bindUiControls();
  updateUtcClock();
  setInterval(updateUtcClock, 30000);
  loadLayer("msg");
}

function setBasemap(key) {
  if (baseLayer) map.removeLayer(baseLayer);
  baseLayer = L.tileLayer(BASEMAPS[key].url, {
    attribution: BASEMAPS[key].attr,
    maxZoom: 18,
  }).addTo(map);
}

function updateLegendUi(meta) {
  document.getElementById("legend-gradient").style.background = meta.gradient;
  const labels = document.querySelector(".legend-labels");
  if (labels) {
    const steps = 5;
    labels.innerHTML = "";
    for (let i = 0; i <= steps; i++) {
      const val = meta.vmax - ((meta.vmax - meta.vmin) * i) / steps;
      const span = document.createElement("span");
      span.textContent = Number.isInteger(val) ? val : val.toFixed(0);
      labels.appendChild(span);
    }
  }
  inspector.setLegendMeta(meta);
}

function bindUiControls() {
  document.getElementById("btn-sidebar").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  document.getElementById("opacity-slider").addEventListener("input", (e) => {
    const val = e.target.value / 100;
    document.getElementById("opacity-value").textContent = `${e.target.value}%`;
    layerManager.setOpacity(val);
  });

  document.getElementById("basemap-select").addEventListener("change", (e) => {
    setBasemap(e.target.value);
  });

  document.getElementById("search-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const q = document.getElementById("search-input").value.trim();
    if (q) await geocodeSearch(q);
  });

  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = LOCATION_PRESETS[parseInt(btn.dataset.preset, 10)];
      map.flyTo([p.lat, p.lon], p.zoom, { duration: 1.2 });
    });
  });

  document.querySelectorAll('input[name="layer"]').forEach((radio) => {
    radio.addEventListener("change", async (e) => {
      if (!e.target.checked) return;
      timeline.stop();
      await loadLayer(e.target.value);
    });
  });

  document.querySelectorAll('input[name="wrf-var"]').forEach((radio) => {
    radio.addEventListener("change", async (e) => {
      if (!e.target.checked) return;
      await layerManager.switchVariable(e.target.value);
      await showFrame(currentFrameIndex);
    });
  });
}

function updateLayerUi() {
  const isModel = layerManager.isModelLayer();
  document.getElementById("wrf-variables").classList.toggle("hidden", !isModel);

  document.querySelectorAll(".layer-item").forEach((el) => {
    const input = el.querySelector('input[name="layer"]');
    el.classList.toggle("active", input?.checked);
  });

  const meta = document.getElementById("meta-card");
  if (layerManager.activeLayer === "msg") {
    meta.innerHTML = `
      <div class="meta-row"><span>Source</span><strong>MSG-4 SEVIRI</strong></div>
      <div class="meta-row"><span>Channel</span><strong>IR 10.8 µm</strong></div>
      <div class="meta-row"><span>Cadence</span><strong>~15 min</strong></div>
      <div class="meta-row"><span>Type</span><strong>Satellite obs</strong></div>`;
  } else if (layerManager.activeLayer === "wrf_d01") {
    meta.innerHTML = `
      <div class="meta-row"><span>Model</span><strong>WRF d01</strong></div>
      <div class="meta-row"><span>Domain</span><strong>Regional (~9 km)</strong></div>
      <div class="meta-row"><span>Cadence</span><strong>1 hour</strong></div>
      <div class="meta-row"><span>Frames</span><strong>${layerManager.frames.length}</strong></div>`;
  } else {
    meta.innerHTML = `
      <div class="meta-row"><span>Model</span><strong>WRF d02</strong></div>
      <div class="meta-row"><span>Domain</span><strong>Nested (~1–3 km)</strong></div>
      <div class="meta-row"><span>Cadence</span><strong>15 min</strong></div>
      <div class="meta-row"><span>Frames</span><strong>${layerManager.frames.length}</strong></div>`;
  }

  document.querySelector(".topbar-sub").textContent =
    layerManager.activeLayer === "msg"
      ? "MSG-4 SEVIRI · IR Cloud-Top Temperature"
      : layerManager.activeLayer === "wrf_d01"
        ? "WRF d01 · Regional Model Forecast"
        : "WRF d02 · High-Resolution Forecast";
}

async function loadLayer(layerId) {
  showLoading(true);
  initialFitDone = false;
  try {
    frames = await layerManager.switchLayer(layerId);
    timeline.setFrames(frames);
    updateLayerUi();
    if (frames.length === 0) {
      document.getElementById("timestamp-label").textContent = "No frames for this layer";
      return;
    }
    currentFrameIndex = 0;
    await showFrame(0);
  } catch (err) {
    console.error(err);
    document.getElementById("timestamp-label").textContent = "Failed to load layer";
  } finally {
    showLoading(false);
  }
}

async function showFrame(index) {
  if (index < 0 || index >= frames.length) return;
  currentFrameIndex = index;
  showLoading(true);

  try {
    const opacity = document.getElementById("opacity-slider").value / 100;
    const result = await layerManager.showFrame(index, opacity);
    if (!result) return;

    if (!initialFitDone) {
      map.fitBounds(result.leafletBounds, { padding: [40, 40] });
      initialFitDone = true;
    }

    inspector.setBounds(result.bounds);
    await inspector.loadImage(result.imageUrl);
  } catch (err) {
    console.error("Frame load error:", err);
  } finally {
    showLoading(false);
  }
}

function updateUtcClock() {
  document.getElementById("utc-clock").textContent = `UTC ${formatUtcClock()}`;
}

async function geocodeSearch(query) {
  const status = document.getElementById("search-status");
  status.textContent = "Searching…";
  try {
    const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(query)}&format=json&limit=1&countrycodes=pk,in,af,ir`;
    const resp = await fetch(url, { headers: { Accept: "application/json" } });
    const results = await resp.json();
    if (!results.length) {
      status.textContent = "No results";
      return;
    }
    const { lat, lon, display_name } = results[0];
    map.flyTo([+lat, +lon], 8, { duration: 1.2 });
    status.textContent = display_name.split(",").slice(0, 2).join(",");
  } catch {
    status.textContent = "Search failed";
  }
}

function showLoading(visible) {
  document.getElementById("loading").classList.toggle("hidden", !visible);
}

document.addEventListener("DOMContentLoaded", initMap);
