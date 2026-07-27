"""Bulk download WRF d01, d02, and hourly MSG for the target date range.
Safe to re-run — already-downloaded files are skipped automatically."""

import logging
from app.data_sources.downloader import (
    download_wrf_d01,
    download_wrf_d02,
    download_msg_for_date,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DATES = ["2026-07-19", "2026-07-20"]
HOURLY_SLOTS = [f"{h:02d}-00" for h in range(24)]

failures = []

for date in DATES:
    print(f"\n=== {date}: WRF d01 ===")
    try:
        download_wrf_d01(date)
    except Exception as exc:
        logger.error("d01 failed for %s: %s", date, exc)
        failures.append(("wrf_d01", date, str(exc)))

    print(f"\n=== {date}: WRF d02 ===")
    try:
        download_wrf_d02(date)
    except Exception as exc:
        logger.error("d02 failed for %s: %s", date, exc)
        failures.append(("wrf_d02", date, str(exc)))

    print(f"\n=== {date}: MSG hourly ===")
    for slot in HOURLY_SLOTS:
        try:
            download_msg_for_date(date, time_slots=[slot])
        except Exception as exc:
            logger.error("MSG failed for %s %s: %s", date, slot, exc)
            failures.append(("msg", f"{date} {slot}", str(exc)))

print("\n\n=== SUMMARY ===")
if failures:
    print(f"{len(failures)} failures — rerun this script to retry them (already-downloaded files are skipped):")
    for kind, when, err in failures:
        print(f"  {kind} {when}: {err}")
else:
    print("All downloads completed with no failures.")