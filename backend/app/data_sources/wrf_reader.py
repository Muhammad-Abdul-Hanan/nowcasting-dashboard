"""Open WRF NetCDF output files and extract geographic bounds and variables."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import xarray as xr

from app.config import WRF_D01_DIR, WRF_D02_DIR


def list_wrf_files(domain: str = "d01") -> list[Path]:
    """Return sorted list of local wrfout files for the given domain."""
    base = WRF_D01_DIR if domain == "d01" else WRF_D02_DIR
    if not base.exists():
        return []
    return sorted(base.glob("wrfout_*"))


def open_wrf(path: str | Path) -> xr.Dataset:
    """Open a single wrfout NetCDF file."""
    return xr.open_dataset(path, decode_times=False)


def extract_bounds(ds: xr.Dataset) -> dict[str, float]:
    """
    Extract geographic bounds from XLAT/XLONG variables.
    Returns south, north, west, east in degrees.
    """
    lat = ds["XLAT"].isel(Time=0).values
    lon = ds["XLONG"].isel(Time=0).values

    return {
        "south": float(np.min(lat)),
        "north": float(np.max(lat)),
        "west": float(np.min(lon)),
        "east": float(np.max(lon)),
    }


def extract_timestamp(path: str | Path) -> str:
    """Parse timestamp from wrfout filename (supports both : and - time separators)."""
    name = Path(path).name
    parts = name.replace("wrfout_", "").split("_", 1)
    if len(parts) == 2:
        rest = parts[1]  # e.g. 2026-07-19_00-00-00
        if len(rest) > 11 and rest[10] == "_":
            return rest[:11] + rest[11:].replace("-", ":")
        return rest
    return name


def print_dataset_info(path: str | Path) -> None:
    """Diagnostic: print variable names and geographic bounds."""
    ds = open_wrf(path)
    bounds = extract_bounds(ds)
    print(f"File: {path}")
    print(f"Variables ({len(ds.data_vars)}): {list(ds.data_vars)[:20]}...")
    print(f"Dimensions: {dict(ds.dims)}")
    print(f"Bounds: S={bounds['south']:.2f}, N={bounds['north']:.2f}, "
          f"W={bounds['west']:.2f}, E={bounds['east']:.2f}")
    ds.close()


def get_wrf_grid(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """Return 2D lat/lon arrays for the WRF domain at Time=0."""
    ds = open_wrf(path)
    lat = ds["XLAT"].isel(Time=0).values
    lon = ds["XLONG"].isel(Time=0).values
    ds.close()
    return lat, lon


if __name__ == "__main__":
    import sys

    files_d01 = list_wrf_files("d01")
    files_d02 = list_wrf_files("d02")

    if not files_d01 and not files_d02:
        print("No WRF files found. Place wrfout files in:")
        print(f"  {WRF_D01_DIR}")
        print(f"  {WRF_D02_DIR}")
        sys.exit(1)

    for f in (files_d01[:1] or files_d02[:1]):
        print_dataset_info(f)
