"""Generate all colorized frame PNGs from local MSG files."""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.processing.frame_pipeline import generate_all_frames

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

if __name__ == "__main__":
    from app.data_sources.msg_reader import list_msg_files

    results = generate_all_frames()
    msg_count = len(list_msg_files())
    print(f"\nGenerated {len(results)} frames from {msg_count} MSG files")
    if len(results) != msg_count:
        print("WARNING: frame count does not match MSG file count — check logs above for failures")
    for r in results:
        print(f"  {r['id']} -> {r['png']}")
