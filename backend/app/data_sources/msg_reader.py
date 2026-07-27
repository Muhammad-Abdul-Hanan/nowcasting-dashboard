"""Open MSG SEVIRI native (.nat) files and extract the IR window channel."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from satpy import Scene

from app.config import MSG_DIR, MSG_IR_CHANNEL
from app.data_sources.downloader import normalize_msg_filename

# Pakistan / WRF domain bounds (west, south, east, north) — matches the
# bounds printed by wrf_reader.py. Cropping to this region BEFORE pulling
# .values or resampling is what makes this fast: a full SEVIRI disk scene
# is ~3712x3712 pixels, and running resampling/computation over the whole
# thing (instead of just the Pakistan slice) is what was taking minutes
# and looking like a hang.
PAKISTAN_BBOX = (60.11, 21.84, 79.89, 38.08)


# Full-disk MSG native files from this server are ~271 MB (decimal) / ~259 MiB.
# Use 200 MiB as the floor — catches obvious partials (~105 MB) while accepting
# complete downloads. Borderline partials are caught when satpy fails to read them.
MSG_MIN_VALID_BYTES = 200 * 1024 * 1024


def is_valid_msg_file(path: Path) -> bool:
    """Reject partial/failed downloads that are far smaller than a real .nat file."""
    size = path.stat().st_size
    if size < MSG_MIN_VALID_BYTES:
        import logging
        logging.getLogger(__name__).warning(
            "MSG file too small (%.1f MiB), likely partial download — delete and re-fetch: %s",
            size / (1024 * 1024), path.name,
        )
        return False
    return True


def list_msg_files() -> list[Path]:
    """Return sorted list of local .nat files, normalizing legacy names first."""
    if not MSG_DIR.exists():
        return []

    ready: list[Path] = []
    for path in sorted(MSG_DIR.glob("*.nat")):
        if not is_valid_msg_file(path):
            continue
        try:
            ready.append(normalize_msg_filename(path))
        except ValueError as exc:
            import logging
            logging.getLogger(__name__).warning("Skipping %s: %s", path.name, exc)

    return ready


def load_ir_channel(
    path: str | Path,
    bbox: tuple[float, float, float, float] = PAKISTAN_BBOX,
) -> tuple[np.ndarray, object]:
    """
    Load the IR_108 channel from a SEVIRI native file, cropped to bbox
    (west, south, east, north) before extracting values.

    Returns (brightness_temperature_2d, area_def) where area_def is the
    satpy Area object with geographic projection info for the CROPPED
    region — downstream code (regridding, geographic bounds) should use
    this cropped area, not the full-disk one.
    """
    scene = Scene(filenames=[str(normalize_msg_filename(Path(path)))], reader="seviri_l1b_native")
    scene.load([MSG_IR_CHANNEL], calibration="brightness_temperature")

    try:
        cropped = scene.crop(ll_bbox=bbox)
    except ValueError as exc:
        # crop can fail if bbox doesn't overlap the scene at all (e.g.
        # wrong file, or a segment that doesn't cover Pakistan) — surface
        # this clearly instead of silently falling back to the full disk,
        # which would just reintroduce the slow path.
        raise RuntimeError(
            f"Could not crop {Path(path).name} to bbox {bbox} — "
            f"check the file actually covers this region"
        ) from exc

    data_arr = cropped[MSG_IR_CHANNEL]
    bt = data_arr.values.astype(np.float32)
    area = data_arr.attrs.get("area") or data_arr.area
    return bt, area


def get_msg_geographic_bounds(area) -> dict[str, float]:
    """Extract lat/lon bounds from a satpy Area definition."""
    lons, lats = area.get_lonlats()
    return {
        "south": float(np.nanmin(lats)),
        "north": float(np.nanmax(lats)),
        "west": float(np.nanmin(lons)),
        "east": float(np.nanmax(lons)),
    }


def extract_timestamp_from_nat(path: str | Path) -> str:
    """
    Parse timestamp from MSG native filename.
    Typical pattern: MSG4-SEVI-MSG15-0100-NA-YYYYMMDDHHMMSS...
    or similar SEVIRI naming – fall back to file mtime if unparseable.
    """
    name = Path(path).stem
    # Try to find YYYYMMDDHHMM in the filename
    import re
    match = re.search(r"(\d{12})", name)
    if match:
        ts = match.group(1)
        return f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}_{ts[8:10]}:{ts[10:12]}:00"
    return name


if __name__ == "__main__":
    import sys
    import time

    files = list_msg_files()
    if not files:
        print(f"No .nat files in {MSG_DIR}")
        sys.exit(1)

    start = time.time()
    bt, area = load_ir_channel(files[0])
    elapsed = time.time() - start

    bounds = get_msg_geographic_bounds(area)
    print(f"File: {files[0].name}")
    print(f"Loaded in {elapsed:.1f}s")
    print(f"IR shape: {bt.shape}, range: {np.nanmin(bt):.1f} - {np.nanmax(bt):.1f} K")
    print(f"Bounds: {bounds}")