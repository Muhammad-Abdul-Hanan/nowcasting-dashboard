"""Central configuration for paths, server URLs, and domain settings."""

from pathlib import Path

# Project root (nowcasting-dashboard/)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Local data cache
DATA_DIR = PROJECT_ROOT / "data"
WRF_D01_DIR = DATA_DIR / "wrf_d01"
WRF_D02_DIR = DATA_DIR / "wrf_d02"
MSG_DIR = DATA_DIR / "msg"
FRAMES_DIR = DATA_DIR / "frames"

# Institutional data server
SERVER_BASE_URL = "http://203.135.4.150:3666"
WRF_SERVER_PATH = "/WRF/"
HRIT_NATIVE_PATH = "/HRIT_Native/2026/"

# Date range matching available WRF data
WRF_DATE_RANGE = {
    "start": "2026-07-19",
    "end": "2026-07-20",
}

# MSG IR channel name (SEVIRI 10.8 µm window)
MSG_IR_CHANNEL = "IR_108"

# FastAPI server
API_HOST = "127.0.0.1"
API_PORT = 8000
API_BASE_URL = f"http://{API_HOST}:{API_PORT}"

# Windy-style infrared colormap stops (Kelvin -> hex color)
# Cold cloud tops (convection) = red/dark; warm = blue
IR_COLORMAP_STOPS = [
    (200, "#000000"),  # very cold – black
    (210, "#8B0000"),  # dark red
    (220, "#FF0000"),  # red
    (230, "#FF8C00"),  # orange
    (240, "#FFFF00"),  # yellow
    (250, "#00FF00"),  # green
    (260, "#00BFFF"),  # light blue
    (270, "#0000FF"),  # blue – warm / clear
]

# Default map center (Pakistan) – overridden once WRF bounds are read
DEFAULT_MAP_CENTER = (30.0, 70.0)
DEFAULT_MAP_ZOOM = 5
