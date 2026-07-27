"""Download WRF d01 and MSG .nat files for the configured date range."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import HRIT_NATIVE_PATH, WRF_DATE_RANGE
from app.data_sources.downloader import (
    download_wrf_d01,
    ensure_data_dirs,
    explore_path,
    fetch_directory_listing,
    download_file,
)
from urllib.parse import urljoin
from app.config import SERVER_BASE_URL, MSG_DIR

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def find_and_download_msg(dates: list[str] | None = None, time_slots: list[str] | None = None, max_files: int = 6) -> list[Path]:
    """
    Download .nat files from HRIT_Native/2026/{date}/{HH-MM}/ structure.
    """
    dates = dates or ["2026-07-19", "2026-07-20"]
    time_slots = time_slots or ["00-00", "01-00", "02-00", "03-00"]

    downloaded: list[Path] = []
    for date in dates:
        for slot in time_slots:
            if len(downloaded) >= max_files:
                break
            subpath = f"{HRIT_NATIVE_PATH}{date}/{slot}/"
            url = SERVER_BASE_URL + subpath
            try:
                entries = fetch_directory_listing(url)
            except Exception as exc:
                logger.warning("No data at %s: %s", subpath, exc)
                continue

            nat_files = [e for e in entries if e.lower().endswith(".nat")]
            if not nat_files:
                logger.info("No .nat files in %s (entries: %s)", subpath, entries[:5])
                continue

            for filename in nat_files[:1]:  # one file per slot
                file_url = url + filename
                dest = MSG_DIR / filename
                try:
                    downloaded.append(download_file(file_url, dest))
                except Exception as exc:
                    logger.error("Failed to download %s: %s", filename, exc)

        if len(downloaded) >= max_files:
            break

    return downloaded


def main():
    ensure_data_dirs()

    print("=== Downloading WRF d01 for 2026-07-19 ===")
    download_wrf_d01("2026-07-19")

    print("\n=== Downloading WRF d01 for 2026-07-20 ===")
    download_wrf_d01("2026-07-20")

    print("\n=== Exploring and downloading MSG .nat files ===")
    downloaded = find_and_download_msg(max_files=6)
    print(f"\nDownloaded {len(downloaded)} MSG files")


if __name__ == "__main__":
    main()
