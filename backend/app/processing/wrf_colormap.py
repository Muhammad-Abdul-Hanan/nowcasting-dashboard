"""Colormaps and PNG rendering for WRF model fields."""

from __future__ import annotations

import io

import matplotlib.colors as mcolors
import numpy as np
from PIL import Image

# Precipitation (mm)
PRECIP_STOPS = [
    (0, "#f7fbff"),
    (0.5, "#c6dbef"),
    (2, "#6baed6"),
    (5, "#2171b5"),
    (10, "#08306b"),
    (25, "#00441b"),
    (50, "#005a32"),
]

# 2 m temperature (°C)
TEMP_STOPS = [
    (-10, "#313695"),
    (0, "#4575b4"),
    (10, "#abd9e9"),
    (20, "#fee090"),
    (30, "#f46d43"),
    (40, "#a50026"),
    (45, "#67000d"),
]

# Wind speed (m/s)
WIND_STOPS = [
    (0, "#ffffcc"),
    (3, "#c2e699"),
    (6, "#78c679"),
    (10, "#31a354"),
    (15, "#006837"),
    (20, "#004529"),
    (30, "#003300"),
]

# Reflectivity (dBZ) — for datasets that include it
REFL_STOPS = [
    (0, "#04e9e9"),
    (10, "#019ff4"),
    (20, "#0300f4"),
    (30, "#02fd02"),
    (40, "#e5bc00"),
    (50, "#fd0000"),
    (60, "#d40000"),
]

VARIABLE_SCALES = {
    "precip": {"stops": PRECIP_STOPS, "vmin": 0, "vmax": 50},
    "temp": {"stops": TEMP_STOPS, "vmin": -5, "vmax": 45},
    "wind": {"stops": WIND_STOPS, "vmin": 0, "vmax": 25},
    "reflectivity": {"stops": REFL_STOPS, "vmin": 0, "vmax": 60},
}


def _build_cmap(stops: list[tuple[float, str]]) -> mcolors.LinearSegmentedColormap:
    vals = [s[0] for s in stops]
    vmin, vmax = min(vals), max(vals)
    norm = [(v - vmin) / (vmax - vmin) for v in vals]
    colors = [s[1] for s in stops]
    return mcolors.LinearSegmentedColormap.from_list("wrf", list(zip(norm, colors)))


def field_to_rgba(data: np.ndarray, variable: str) -> np.ndarray:
    """Convert a WRF 2D field to RGBA uint8 array."""
    scale = VARIABLE_SCALES[variable]
    cmap = _build_cmap(scale["stops"])
    vmin, vmax = scale["vmin"], scale["vmax"]

    masked = np.ma.masked_invalid(data)
    norm = np.clip((masked - vmin) / (vmax - vmin), 0, 1)
    rgba = cmap(norm.filled(0))
    rgb = (rgba[..., :3] * 255).astype(np.uint8)

    alpha = np.where(masked.mask, 0, 210).astype(np.uint8)
    return np.dstack([rgb, alpha])


def field_to_png_bytes(data: np.ndarray, variable: str) -> bytes:
    rgba = field_to_rgba(data, variable)
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG")
    return buf.getvalue()


def get_legend_stops(variable: str) -> list[tuple[float, str]]:
    return VARIABLE_SCALES[variable]["stops"]
