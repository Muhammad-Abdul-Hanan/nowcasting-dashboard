"""API routes for multi-layer data: MSG satellite + WRF d01/d02."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from app.config import FRAMES_DIR
from app.data_sources.wrf_extractor import (
    WRF_VARIABLES,
    domain_outline_geojson,
    extract_field,
    find_wrf_file,
    list_wrf_timestamps,
)
from app.processing.frame_pipeline import list_available_frames
from app.processing.wrf_colormap import VARIABLE_SCALES, field_to_png_bytes

router = APIRouter(prefix="/api/layers", tags=["layers"])

WRF_CACHE_DIR = FRAMES_DIR / "wrf"


def _domain_from_layer(layer_id: str) -> str:
    if layer_id == "wrf_d01":
        return "d01"
    if layer_id == "wrf_d02":
        return "d02"
    raise HTTPException(status_code=404, detail=f"Unknown layer: {layer_id}")


@router.get("/catalog")
def get_layer_catalog():
    """List all available map layers and their variables."""
    msg_frames = list_available_frames()
    d01 = list_wrf_timestamps("d01")
    d02 = list_wrf_timestamps("d02")

    wrf_vars = [
        {"id": k, "label": v["label"], "unit": v["unit"]}
        for k, v in WRF_VARIABLES.items()
        if k != "reflectivity"  # not in current WRF output
    ]

    return {
        "layers": [
            {
                "id": "msg",
                "name": "MSG IR Cloud Top",
                "group": "satellite",
                "cadence": "15 min",
                "variables": [{"id": "ir", "label": "IR Brightness Temp (K)"}],
                "frame_count": len(msg_frames),
            },
            {
                "id": "wrf_d01",
                "name": "WRF Domain 01 (Regional)",
                "group": "model",
                "cadence": "1 hour",
                "variables": wrf_vars,
                "frame_count": len(d01),
            },
            {
                "id": "wrf_d02",
                "name": "WRF Domain 02 (High-Res)",
                "group": "model",
                "cadence": "15 min",
                "variables": wrf_vars,
                "frame_count": len(d02),
            },
        ]
    }


@router.get("/msg/timestamps")
def get_msg_timestamps():
    frames = list_available_frames()
    return {
        "layer": "msg",
        "count": len(frames),
        "frames": [
            {"id": f["id"], "time": f["id"], "bounds": f["bounds"]}
            for f in frames
        ],
    }


@router.get("/wrf/{domain}/timestamps")
def get_wrf_timestamps(domain: str):
    if domain not in ("d01", "d02"):
        raise HTTPException(status_code=404, detail="Domain must be d01 or d02")
    frames = list_wrf_timestamps(domain)
    return {
        "layer": f"wrf_{domain}",
        "domain": domain,
        "count": len(frames),
        "frames": frames,
    }


@router.get("/msg/frames/{frame_id}/image")
def get_msg_image(frame_id: str):
    png_path = FRAMES_DIR / f"{frame_id}.png"
    if not png_path.exists():
        raise HTTPException(status_code=404, detail=f"MSG frame not found: {frame_id}")
    from fastapi.responses import FileResponse
    return FileResponse(png_path, media_type="image/png")


@router.get("/wrf/{domain}/frames/{time}/image")
def get_wrf_image(
    domain: str,
    time: str,
    variable: str = Query("temp", pattern="^(precip|temp|wind|reflectivity)$"),
):
    if domain not in ("d01", "d02"):
        raise HTTPException(status_code=404, detail="Domain must be d01 or d02")

    wrf_path = find_wrf_file(domain, time)
    if wrf_path is None:
        raise HTTPException(status_code=404, detail=f"No WRF file for time: {time}")

    cache_key = f"{domain}_{variable}_{wrf_path.stem}.png"
    cache_path = WRF_CACHE_DIR / domain / variable / cache_key
    if cache_path.exists():
        from fastapi.responses import FileResponse
        return FileResponse(cache_path, media_type="image/png")

    try:
        data, _ = extract_field(wrf_path, variable)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    png_bytes = field_to_png_bytes(data, variable)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_bytes(png_bytes)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/wrf/{domain}/frames/{time}/bounds")
def get_wrf_bounds(domain: str, time: str):
    wrf_path = find_wrf_file(domain, time)
    if wrf_path is None:
        raise HTTPException(status_code=404, detail=f"No WRF file for time: {time}")
    from app.data_sources.wrf_reader import extract_bounds, open_wrf
    ds = open_wrf(wrf_path)
    bounds = extract_bounds(ds)
    ds.close()
    return bounds


@router.get("/wrf/{domain}/domain-outline")
def get_domain_outline(domain: str):
    if domain not in ("d01", "d02"):
        raise HTTPException(status_code=404, detail="Domain must be d01 or d02")
    return domain_outline_geojson(domain)


@router.get("/legend/{variable}")
def get_variable_legend(variable: str):
    """Return legend color stops as JSON for frontend gradient rendering."""
    if variable == "ir":
        from app.config import IR_COLORMAP_STOPS
        return {"variable": "ir", "stops": IR_COLORMAP_STOPS, "vmin": 200, "vmax": 270}
    if variable not in VARIABLE_SCALES:
        raise HTTPException(status_code=404, detail=f"Unknown variable: {variable}")
    scale = VARIABLE_SCALES[variable]
    return {
        "variable": variable,
        "stops": scale["stops"],
        "vmin": scale["vmin"],
        "vmax": scale["vmax"],
    }
