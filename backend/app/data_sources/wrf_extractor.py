"""Extract 2D fields from WRF NetCDF output for map rendering."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import xarray as xr

from app.data_sources.wrf_reader import extract_bounds, extract_timestamp, list_wrf_files, open_wrf

WRF_VARIABLES = {
    "precip": {
        "label": "Accumulated Precipitation (mm)",
        "unit": "mm",
        "fields": ["RAINNC", "RAINC"],
    },
    "temp": {
        "label": "2 m Temperature (°C)",
        "unit": "°C",
        "fields": ["T2"],
    },
    "wind": {
        "label": "10 m Wind Speed (m/s)",
        "unit": "m/s",
        "fields": ["U10", "V10"],
    },
    "reflectivity": {
        "label": "Radar Reflectivity (dBZ)",
        "unit": "dBZ",
        "fields": ["REFC", "REFD_MAX"],
    },
}


def parse_time_string(time_str: str) -> datetime | None:
    """Parse API time string or wrfout timestamp to UTC datetime."""
    for fmt in (
        "%Y-%m-%d_%H:%M:%S",
        "%Y-%m-%d_%H-%M-%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            return datetime.strptime(time_str, fmt)
        except ValueError:
            continue
    return None


def file_to_datetime(path: Path) -> datetime | None:
    return parse_time_string(extract_timestamp(path))


def list_wrf_timestamps(domain: str) -> list[dict]:
    """List available WRF frames for a domain with bounds metadata."""
    files = list_wrf_files(domain)
    results = []
    for f in files:
        ts = extract_timestamp(f)
        ds = open_wrf(f)
        bounds = extract_bounds(ds)
        ds.close()
        results.append({
            "id": ts,
            "time": ts,
            "file": f.name,
            "domain": domain,
            "bounds": bounds,
        })
    return results


def find_wrf_file(domain: str, time_str: str) -> Path | None:
    """Find wrfout file matching a timestamp string."""
    target = parse_time_string(time_str)
    if target is None:
        # Try direct stem match
        for f in list_wrf_files(domain):
            if time_str in f.name or extract_timestamp(f) == time_str:
                return f
        return None

    best: Path | None = None
    best_delta = None
    for f in list_wrf_files(domain):
        fdt = file_to_datetime(f)
        if fdt is None:
            continue
        delta = abs((fdt - target).total_seconds())
        if best_delta is None or delta < best_delta:
            best_delta = delta
            best = f
    if best_delta is not None and best_delta <= 450:  # 7.5 min tolerance
        return best
    return best


def extract_field(path: Path, variable: str) -> tuple[np.ndarray, dict[str, float]]:
    """
    Extract a renderable 2D field and geographic bounds from a wrfout file.
    Returns (data_2d, bounds).
    """
    if variable not in WRF_VARIABLES:
        raise ValueError(f"Unknown variable: {variable}")

    ds = open_wrf(path)
    bounds = extract_bounds(ds)

    if variable == "precip":
        data = np.zeros(ds.dims.get("south_north", ds["T2"].shape[-2]), dtype=np.float32)
        for fname in WRF_VARIABLES["precip"]["fields"]:
            if fname in ds:
                data = data + ds[fname].isel(Time=0).values.astype(np.float32)
    elif variable == "temp":
        if "T2" not in ds:
            ds.close()
            raise KeyError("T2 not in WRF file")
        data = ds["T2"].isel(Time=0).values.astype(np.float32) - 273.15
    elif variable == "wind":
        if "U10" not in ds or "V10" not in ds:
            ds.close()
            raise KeyError("U10/V10 not in WRF file")
        u = ds["U10"].isel(Time=0).values.astype(np.float32)
        v = ds["V10"].isel(Time=0).values.astype(np.float32)
        data = np.sqrt(u ** 2 + v ** 2)
    elif variable == "reflectivity":
        for fname in WRF_VARIABLES["reflectivity"]["fields"]:
            if fname in ds:
                data = ds[fname].isel(Time=0).values.astype(np.float32)
                break
        else:
            ds.close()
            raise KeyError("No reflectivity variable in WRF file")

    ds.close()

    # PNG origin is top-left; WRF south_north index 0 is south — flip for map alignment
    data = np.flipud(data)
    return data, bounds


def domain_outline_geojson(domain: str = "d02") -> dict:
    """Return GeoJSON polygon tracing the outer edge of a WRF domain grid."""
    files = list_wrf_files(domain)
    if not files:
        return {"type": "FeatureCollection", "features": []}

    ds = open_wrf(files[0])
    lat = ds["XLAT"].isel(Time=0).values
    lon = ds["XLONG"].isel(Time=0).values
    ds.close()

    ny, nx = lat.shape
    coords = []
    for j in range(nx):
        coords.append([float(lon[0, j]), float(lat[0, j])])
    for i in range(1, ny):
        coords.append([float(lon[i, nx - 1]), float(lat[i, nx - 1])])
    for j in range(nx - 2, -1, -1):
        coords.append([float(lon[ny - 1, j]), float(lat[ny - 1, j])])
    for i in range(ny - 2, 0, -1):
        coords.append([float(lon[i, 0]), float(lat[i, 0])])
    coords.append(coords[0])

    return {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"domain": domain},
            "geometry": {"type": "Polygon", "coordinates": [coords]},
        }],
    }
