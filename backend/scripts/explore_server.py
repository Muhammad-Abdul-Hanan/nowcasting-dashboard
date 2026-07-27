"""Quick server exploration – list WRF and HRIT_Native structure without deep recursion."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import HRIT_NATIVE_PATH, SERVER_BASE_URL, WRF_SERVER_PATH
from app.data_sources.downloader import fetch_directory_listing

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def main():
    print("=== WRF / (top level, first 20 + Jul 19-20 matches) ===")
    wrf_entries = fetch_directory_listing(SERVER_BASE_URL + WRF_SERVER_PATH)
    jul_entries = [e for e in wrf_entries if "2026-07-19" in e or "2026-07-20" in e]
    print(f"Total WRF files: {len(wrf_entries)}")
    print(f"July 19-20 files: {len(jul_entries)}")
    for e in jul_entries[:20]:
        print(f"  {e}")

    print("\n=== HRIT_Native/2026/ ===")
    hrit_2026 = fetch_directory_listing(SERVER_BASE_URL + HRIT_NATIVE_PATH)

    for sub in hrit_2026[:12]:
        sub_url = SERVER_BASE_URL + HRIT_NATIVE_PATH + sub + "/"
        print(f"\n--- {HRIT_NATIVE_PATH}{sub}/ ---")
        try:
            sub_entries = fetch_directory_listing(sub_url)
            nat_files = [e for e in sub_entries if e.lower().endswith(".nat")]
            dirs = [e for e in sub_entries if not e.lower().endswith(".nat")]
            print(f"  subdirs: {dirs[:10]}")
            print(f"  .nat files: {len(nat_files)} (showing first 5)")
            for nf in nat_files[:5]:
                print(f"    {nf}")
        except Exception as exc:
            print(f"  Error: {exc}")


if __name__ == "__main__":
    main()
