"""Resample MSG satellite data onto the WRF domain grid using pyresample."""

from __future__ import annotations

import numpy as np
from pyresample import geometry, kd_tree


def resample_msg_to_wrf_grid(
    msg_data: np.ndarray,
    msg_lons: np.ndarray,
    msg_lats: np.ndarray,
    wrf_lats: np.ndarray,
    wrf_lons: np.ndarray,
    radius_of_influence: float = 50000,
) -> np.ndarray:
    """
    Nearest-neighbour resample MSG IR data onto the WRF lat/lon grid.
    All inputs are 2D arrays of the same shape within each source.
    Returns a 2D array matching wrf_lats shape.
    """
    msg_def = geometry.SwathDefinition(lons=msg_lons, lats=msg_lats)
    wrf_def = geometry.SwathDefinition(lons=wrf_lons, lats=wrf_lats)

    result = kd_tree.resample_nearest(
        msg_def,
        msg_data,
        wrf_def,
        radius_of_influence=radius_of_influence,
        fill_value=np.nan,
    )
    return result


def get_msg_lonlat_from_area(area) -> tuple[np.ndarray, np.ndarray]:
    """Get 2D lon/lat arrays from a satpy Area object."""
    lons, lats = area.get_lonlats()
    return lons, lats
