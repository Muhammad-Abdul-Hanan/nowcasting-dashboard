"""Brightness-temperature to RGB colormap (Windy-style infrared)."""

from __future__ import annotations

import io

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from app.config import IR_COLORMAP_STOPS


def build_ir_colormap() -> mcolors.LinearSegmentedColormap:
    """Build a matplotlib colormap from configured temperature stops."""
    temps = [t for t, _ in IR_COLORMAP_STOPS]
    colors = [c for _, c in IR_COLORMAP_STOPS]
    norm_temps = [(t - min(temps)) / (max(temps) - min(temps)) for t in temps]
    return mcolors.LinearSegmentedColormap.from_list("windy_ir", list(zip(norm_temps, colors)))


_CMAP = build_ir_colormap()
_VMIN = IR_COLORMAP_STOPS[0][0]
_VMAX = IR_COLORMAP_STOPS[-1][0]


def brightness_temp_to_rgb(bt: np.ndarray, vmin: float = _VMIN, vmax: float = _VMAX) -> np.ndarray:
    """
    Convert a 2D brightness-temperature array (Kelvin) to an RGBA image (0-255).
    NaN pixels become fully transparent.
    """
    normalized = np.clip((bt - vmin) / (vmax - vmin), 0, 1)
    rgba = _CMAP(normalized)  # float RGBA 0-1, shape (H,W,4)
    rgb = (rgba[..., :3] * 255).astype(np.uint8)

    alpha = np.where(np.isnan(bt), 0, 200).astype(np.uint8)
    rgba_out = np.dstack([rgb, alpha])
    return rgba_out


def save_colorized_png(bt: np.ndarray, output_path: str, vmin: float = _VMIN, vmax: float = _VMAX) -> None:
    """Save a colorized IR image as PNG with alpha channel."""
    rgba = brightness_temp_to_rgb(bt, vmin, vmax)
    Image.fromarray(rgba, mode="RGBA").save(output_path)


def rgba_to_png_bytes(bt: np.ndarray, vmin: float = _VMIN, vmax: float = _VMAX) -> bytes:
    """Return PNG bytes for a colorized IR frame."""
    rgba = brightness_temp_to_rgb(bt, vmin, vmax)
    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG")
    return buf.getvalue()


def generate_legend_png(width: int = 40, height: int = 300) -> bytes:
    """Generate a vertical colorbar legend PNG for the IR scale."""
    fig, ax = plt.subplots(figsize=(width / 100, height / 100), dpi=100)
    gradient = np.linspace(_VMAX, _VMIN, height).reshape(-1, 1)
    ax.imshow(gradient, aspect="auto", cmap=_CMAP, extent=[0, 1, _VMIN, _VMAX])
    ax.set_ylabel("Brightness Temp (K)", fontsize=8)
    ax.set_xticks([])
    ax.tick_params(labelsize=7)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="PNG", bbox_inches="tight", transparent=True)
    plt.close(fig)
    return buf.getvalue()
