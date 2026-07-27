/** Layer manager: MSG satellite + WRF d01/d02 model overlays. */

import { API_BASE, buildLegendGradientFromStops } from "./utils.js";

export class LayerManager {
  constructor(map) {
    this.map = map;
    this.activeLayer = "msg";
    this.wrfVariable = "temp";
    this.frames = [];
    this.overlay = null;
    this.domainOutlineLayer = null;
    this.onLegendChange = null;
  }

  async switchLayer(layerId) {
    this.activeLayer = layerId;
    await this.loadFrames();
    this.updateDomainOutline();
    await this.updateLegend();
    return this.frames;
  }

  async switchVariable(variable) {
    this.wrfVariable = variable;
    await this.updateLegend();
  }

  async loadFrames() {
    let url;
    if (this.activeLayer === "msg") {
      url = `${API_BASE}/layers/msg/timestamps`;
    } else {
      const domain = this.activeLayer === "wrf_d01" ? "d01" : "d02";
      url = `${API_BASE}/layers/wrf/${domain}/timestamps`;
    }
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`Failed to load ${this.activeLayer} timestamps`);
    const data = await resp.json();
    this.frames = data.frames || [];
    return this.frames;
  }

  getImageUrl(frame) {
    if (this.activeLayer === "msg") {
      return `${API_BASE}/layers/msg/frames/${encodeURIComponent(frame.id)}/image`;
    }
    const domain = this.activeLayer === "wrf_d01" ? "d01" : "d02";
    const time = encodeURIComponent(frame.time || frame.id);
    return `${API_BASE}/layers/wrf/${domain}/frames/${time}/image?variable=${this.wrfVariable}`;
  }

  getActiveVariable() {
    if (this.activeLayer === "msg") return "ir";
    return this.wrfVariable;
  }

  isModelLayer() {
    return this.activeLayer.startsWith("wrf_");
  }

  async showFrame(index, opacity = 0.8) {
    if (index < 0 || index >= this.frames.length) return null;
    const frame = this.frames[index];
    const bounds = frame.bounds;
    const leafletBounds = L.latLngBounds(
      [bounds.south, bounds.west],
      [bounds.north, bounds.east],
    );

    const imageUrl = this.getImageUrl(frame);
    if (this.overlay) this.map.removeLayer(this.overlay);

    const className = this.isModelLayer() ? "wrf-layer" : "satellite-layer";
    this.overlay = L.imageOverlay(imageUrl, leafletBounds, {
      opacity,
      interactive: false,
      className,
    }).addTo(this.map);

    this.overlay.on("add", () => {
      const img = this.overlay.getElement();
      if (img) img.classList.add(className);
    });

    return { frame, bounds, imageUrl, leafletBounds };
  }

  setOpacity(value) {
    if (this.overlay) this.overlay.setOpacity(value);
  }

  async updateDomainOutline() {
    if (this.domainOutlineLayer) {
      this.map.removeLayer(this.domainOutlineLayer);
      this.domainOutlineLayer = null;
    }

    if (this.activeLayer === "msg" || this.activeLayer === "wrf_d01") {
      try {
        const resp = await fetch(`${API_BASE}/layers/wrf/d02/domain-outline`);
        const geojson = await resp.json();
        if (geojson.features?.length) {
          this.domainOutlineLayer = L.geoJSON(geojson, {
            style: {
              color: "#60a5fa",
              weight: 1.5,
              dashArray: "6 4",
              fill: false,
              opacity: 0.7,
            },
          }).addTo(this.map);
        }
      } catch {
        /* optional */
      }
    }
  }

  async updateLegend() {
    const variable = this.getActiveVariable();
    const resp = await fetch(`${API_BASE}/layers/legend/${variable}`);
    if (!resp.ok) return;
    const data = await resp.json();
    const gradient = buildLegendGradientFromStops(data.stops, data.vmin, data.vmax);
    if (this.onLegendChange) {
      this.onLegendChange({
        variable,
        gradient,
        vmin: data.vmin,
        vmax: data.vmax,
        stops: data.stops,
      });
    }
  }
}
