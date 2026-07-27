/** Shared constants and helpers for the dashboard UI. */

export const API_BASE = "http://127.0.0.1:8000/api";

/** Matches backend IR_COLORMAP_STOPS (Kelvin -> hex). */
export const IR_STOPS = [
  [200, [0, 0, 0]],
  [210, [139, 0, 0]],
  [220, [255, 0, 0]],
  [230, [255, 140, 0]],
  [240, [255, 255, 0]],
  [250, [0, 255, 0]],
  [260, [0, 191, 255]],
  [270, [0, 0, 255]],
];

export const IR_VMIN = 200;
export const IR_VMAX = 270;

export const LOCATION_PRESETS = [
  { name: "Pakistan (wide)", lat: 30.0, lon: 70.0, zoom: 5 },
  { name: "Islamabad", lat: 33.68, lon: 73.05, zoom: 7 },
  { name: "Lahore", lat: 31.55, lon: 74.35, zoom: 7 },
  { name: "Karachi", lat: 24.86, lon: 67.01, zoom: 7 },
  { name: "Northern Areas", lat: 35.5, lon: 74.5, zoom: 7 },
  { name: "Quetta", lat: 30.18, lon: 67.0, zoom: 7 },
];

/** Parse MSG or WRF timestamp strings -> Date (UTC). */
export function parseAnyFrameDate(frameId) {
  const msg = frameId.match(/(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})/);
  if (msg) {
    const [, y, mo, d, h, mi] = msg;
    return new Date(Date.UTC(+y, +mo - 1, +d, +h, +mi, 0));
  }
  const wrf = frameId.match(/(\d{4})-(\d{2})-(\d{2})_(\d{2}):(\d{2}):(\d{2})/);
  if (wrf) {
    return new Date(Date.UTC(+wrf[1], +wrf[2] - 1, +wrf[3], +wrf[4], +wrf[5], +wrf[6]));
  }
  return null;
}

/** @deprecated use parseAnyFrameDate */
export function parseFrameDate(frameId) {
  return parseAnyFrameDate(frameId);
}

export function formatFrameTime(frameId) {
  const dt = parseAnyFrameDate(frameId);
  if (!dt) return frameId;

  const utc = dt.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
    hour12: false,
  });

  const pkt = dt.toLocaleString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Asia/Karachi",
    hour12: false,
  });

  return `${utc} UTC · ${pkt} PKT`;
}

export function formatUtcClock() {
  return new Date().toLocaleString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
    hour12: false,
  });
}

export function kelvinToCelsius(k) {
  return k - 273.15;
}

export function rgbToKelvin(r, g, b, a = 255) {
  if (a < 32) return null;

  let bestK = null;
  let bestDist = Infinity;

  for (let i = 0; i < IR_STOPS.length - 1; i++) {
    const [k0, c0] = IR_STOPS[i];
    const [k1, c1] = IR_STOPS[i + 1];
    const steps = 20;
    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      const rr = Math.round(c0[0] + (c1[0] - c0[0]) * t);
      const gg = Math.round(c0[1] + (c1[1] - c0[1]) * t);
      const bb = Math.round(c0[2] + (c1[2] - c0[2]) * t);
      const dist = (r - rr) ** 2 + (g - gg) ** 2 + (b - bb) ** 2;
      if (dist < bestDist) {
        bestDist = dist;
        bestK = k0 + (k1 - k0) * t;
      }
    }
  }

  if (bestDist > 9000) return null;
  return Math.round(bestK);
}

export function cloudCategory(kelvin) {
  if (kelvin == null) return "No data";
  if (kelvin >= 260) return "Clear / warm surface";
  if (kelvin >= 250) return "Low cloud";
  if (kelvin >= 240) return "Medium cloud";
  if (kelvin >= 230) return "Cumulus / moderate tops";
  if (kelvin >= 220) return "Deep convection";
  return "Very cold cloud top";
}

export function buildLegendGradient() {
  return buildLegendGradientFromStops(
    IR_STOPS.map(([k, rgb]) => [k, `#${rgb.map((c) => c.toString(16).padStart(2, "0")).join("")}`]),
    IR_VMIN,
    IR_VMAX,
  );
}

function hexToRgb(hex) {
  const h = hex.replace("#", "");
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}

export function buildLegendGradientFromStops(stops, vmin, vmax) {
  const parts = stops.map(([val, color]) => {
    const pct = ((val - vmin) / (vmax - vmin)) * 100;
    const rgb = typeof color === "string" ? hexToRgb(color) : color;
    return `rgb(${rgb.join(",")}) ${pct}%`;
  });
  return `linear-gradient(to top, ${parts.join(", ")})`;
}

export function rgbToValue(r, g, b, a, stops, vmin, vmax) {
  if (a < 32) return null;

  const parsed = stops.map(([val, color]) => {
    const rgb = typeof color === "string" ? hexToRgb(color) : color;
    return [val, rgb];
  });

  let best = null;
  let bestDist = Infinity;

  for (let i = 0; i < parsed.length - 1; i++) {
    const [v0, c0] = parsed[i];
    const [v1, c1] = parsed[i + 1];
    for (let s = 0; s <= 20; s++) {
      const t = s / 20;
      const rr = Math.round(c0[0] + (c1[0] - c0[0]) * t);
      const gg = Math.round(c0[1] + (c1[1] - c0[1]) * t);
      const bb = Math.round(c0[2] + (c1[2] - c0[2]) * t);
      const dist = (r - rr) ** 2 + (g - gg) ** 2 + (b - bb) ** 2;
      if (dist < bestDist) {
        bestDist = dist;
        best = v0 + (v1 - v0) * t;
      }
    }
  }

  if (bestDist > 9000) return null;
  return best;
}

export function formatInspectorValue(value, variable) {
  if (value == null) return { primary: "—", category: "No data" };
  switch (variable) {
    case "ir":
      return {
        primary: `${Math.round(value)} K · ${Math.round(kelvinToCelsius(value))} °C`,
        category: cloudCategory(Math.round(value)),
      };
    case "temp":
      return { primary: `${value.toFixed(1)} °C`, category: value >= 30 ? "Hot" : value >= 20 ? "Warm" : "Cool" };
    case "precip":
      return { primary: `${value.toFixed(1)} mm`, category: value >= 10 ? "Heavy rain" : value >= 2 ? "Moderate rain" : value > 0 ? "Light rain" : "Dry" };
    case "wind":
      return { primary: `${value.toFixed(1)} m/s`, category: value >= 15 ? "Strong wind" : value >= 8 ? "Moderate wind" : "Light wind" };
    default:
      return { primary: `${value.toFixed(1)}`, category: "" };
  }
}
