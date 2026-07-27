"""End-to-end frame generation: MSG IR -> regrid -> colorize -> PNG."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np

from app.config import FRAMES_DIR, MSG_DIR, WRF_D01_DIR
from app.data_sources.msg_reader import (
    get_msg_geographic_bounds,
    list_msg_files,
    load_ir_channel,
)
from app.data_sources.wrf_reader import extract_bounds, get_wrf_grid, list_wrf_files, open_wrf
from app.processing.colormap import save_colorized_png
from app.processing.regrid import get_msg_lonlat_from_area, resample_msg_to_wrf_grid

logger = logging.getLogger(__name__)


def _find_wrf_reference() -> Path | None:
    """Pick a WRF d01 file to use as the reference grid."""
    files = list_wrf_files("d01")
    return files[0] if files else None


def generate_frame(msg_path: Path, wrf_ref: Path | None = None) -> dict:
    """
    Generate a colorized PNG for one MSG timestamp aligned to WRF grid.
    Returns metadata dict with bounds and output path.
    """
    wrf_ref = wrf_ref or _find_wrf_reference()
    if wrf_ref is None:
        raise FileNotFoundError("No WRF reference file available for regridding")

    bt, area = load_ir_channel(msg_path)
    msg_lons, msg_lats = get_msg_lonlat_from_area(area)
    wrf_lats, wrf_lons = get_wrf_grid(wrf_ref)

    regridded = resample_msg_to_wrf_grid(bt, msg_lons, msg_lats, wrf_lats, wrf_lons)

    ds = open_wrf(wrf_ref)
    bounds = extract_bounds(ds)
    ds.close()

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    frame_id = msg_path.stem
    png_path = FRAMES_DIR / f"{frame_id}.png"
    meta_path = FRAMES_DIR / f"{frame_id}.json"

    save_colorized_png(regridded, str(png_path))

    meta = {
        "id": frame_id,
        "source_file": msg_path.name,
        "wrf_reference": wrf_ref.name,
        "bounds": bounds,
        "png": png_path.name,
    }
    meta_path.write_text(json.dumps(meta, indent=2))
    logger.info("Generated frame: %s", png_path)
    return meta


def generate_all_frames() -> list[dict]:
    """Generate PNGs for all local MSG files."""
    msg_files = list_msg_files()
    logger.info("Found %d MSG file(s) to process", len(msg_files))

    results = []
    failures = []
    for msg_file in msg_files:
        try:
            meta = generate_frame(msg_file)
            results.append(meta)
        except Exception as exc:
            logger.error("Failed to generate frame for %s: %s", msg_file.name, exc)
            failures.append((msg_file.name, str(exc)))

    logger.info(
        "Frame generation complete: %d succeeded, %d failed (of %d MSG files)",
        len(results), len(failures), len(msg_files),
    )
    if failures:
        for name, err in failures:
            logger.error("  FAILED %s: %s", name, err)

    return results


def list_available_frames() -> list[dict]:
    """Scan frames directory for generated frame metadata."""
    if not FRAMES_DIR.exists():
        return []
    frames = []
    for meta_file in sorted(FRAMES_DIR.glob("*.json")):
        frames.append(json.loads(meta_file.read_text()))
    return frames


def get_frame_bounds(frame_id: str) -> dict | None:
    """Load bounds metadata for a specific frame."""
    meta_path = FRAMES_DIR / f"{frame_id}.json"
    if not meta_path.exists():
        return None
    return json.loads(meta_path.read_text())
