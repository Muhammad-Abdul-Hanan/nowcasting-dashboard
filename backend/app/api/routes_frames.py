"""API routes for frame listing and image serving."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response

from app.config import FRAMES_DIR
from app.processing.colormap import generate_legend_png
from app.processing.frame_pipeline import list_available_frames

router = APIRouter(prefix="/api", tags=["frames"])


@router.get("/timestamps")
def get_timestamps():
    """List all available frame timestamps with bounds metadata."""
    frames = list_available_frames()
    return {
        "count": len(frames),
        "frames": [
            {
                "id": f["id"],
                "source_file": f.get("source_file"),
                "bounds": f["bounds"],
            }
            for f in frames
        ],
    }


@router.get("/frames/{frame_id}/image")
def get_frame_image(frame_id: str):
    """Return the colorized PNG for a given frame."""
    png_path = FRAMES_DIR / f"{frame_id}.png"
    if not png_path.exists():
        raise HTTPException(status_code=404, detail=f"Frame not found: {frame_id}")
    return FileResponse(png_path, media_type="image/png")


@router.get("/frames/{frame_id}/bounds")
def get_frame_bounds_endpoint(frame_id: str):
    """Return geographic bounds for map overlay placement."""
    meta_path = FRAMES_DIR / f"{frame_id}.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail=f"Frame not found: {frame_id}")
    import json
    meta = json.loads(meta_path.read_text())
    return meta["bounds"]


@router.get("/legend")
def get_legend():
    """Return the IR temperature-color legend as PNG."""
    return Response(content=generate_legend_png(), media_type="image/png")
