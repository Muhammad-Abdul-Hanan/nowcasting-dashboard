"""HTTP directory listing parser and file downloader for the institutional server."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from urllib.parse import unquote, urljoin

import requests

from app.config import (
    DATA_DIR,
    HRIT_NATIVE_PATH,
    MSG_DIR,
    SERVER_BASE_URL,
    WRF_D01_DIR,
    WRF_SERVER_PATH,
)

logger = logging.getLogger(__name__)

# Matches href="..." entries in Apache-style directory listings
HREF_PATTERN = re.compile(r'href="([^"]+)"', re.IGNORECASE)


def fetch_directory_listing(url: str) -> list[str]:
    """
    Fetch an HTML directory index and return decoded entry names
    (files and subdirectories, excluding parent link).
    """
    logger.info("Listing: %s", url)
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()

    entries: list[str] = []
    for match in HREF_PATTERN.findall(resp.text):
        name = unquote(match.strip())
        if name in ("../", "./", "/"):
            continue
        entries.append(name.rstrip("/"))

    logger.info("Found %d entries at %s", len(entries), url)
    for entry in entries[:30]:
        logger.info("  - %s", entry)
    if len(entries) > 30:
        logger.info("  ... and %d more", len(entries) - 30)

    return entries


def explore_path(relative_path: str, max_depth: int = 4) -> dict[str, list[str]]:
    """
    Recursively explore a server path, logging structure at each level.
    Returns a dict mapping full URL -> entry list.
    """
    results: dict[str, list[str]] = {}

    def _walk(path: str, depth: int) -> None:
        if depth > max_depth:
            return
        url = urljoin(SERVER_BASE_URL, path)
        if not url.endswith("/"):
            url += "/"
        try:
            entries = fetch_directory_listing(url)
        except requests.RequestException as exc:
            logger.error("Failed to list %s: %s", url, exc)
            return
        results[url] = entries
        for entry in entries:
            name = entry.rstrip("/")
            # Only recurse into real subdirectories, not downloadable files
            is_file = (
                name.startswith("wrfout_")
                or name.lower().endswith((".nat", ".nc", ".grib", ".grib2", ".png", ".jpg"))
                or ("." in name and not entry.endswith("/"))
            )
            if not is_file and depth < max_depth:
                sub = path.rstrip("/") + "/" + name
                _walk(sub, depth + 1)

    _walk(relative_path, 0)
    return results


def sanitize_filename(name: str) -> str:
    """Make a server filename safe for the local filesystem (Windows disallows ':')."""
    return unquote(name).replace(":", "-")


def build_msg_filename(date_str: str, time_str: str) -> str:
    """
    Build an EUMETSAT-native-style filename from the server's date/time folder path.

    The institutional server stores every file as bare ``msg15.nat``; satpy's
    ``seviri_l1b_native`` reader only pattern-matches filenames (not contents),
    so we synthesize the real naming convention from folder metadata:

        HRIT_Native/2026/<date>/<HH-MM>/msg15.nat
        -> MSG4-SEVI-MSG15-0100-NA-YYYYMMDDHHMMSS.000000000Z-NA.nat

    Matches satpy's ``file_patterns`` in seviri_l1b_native.yaml.
    """
    yyyy, mm, dd = date_str.split("-")
    hh, minute = time_str.split("-")
    timestamp = f"{yyyy}{mm}{dd}{hh}{minute}00"
    return f"MSG4-SEVI-MSG15-0100-NA-{timestamp}.000000000Z-NA.nat"


def parse_msg_slot_from_legacy_name(name: str) -> tuple[str, str] | None:
    """
    Parse date/time from legacy downloader names, e.g.
    ``2026-07-19_00-00_msg15.nat`` or ``msg15_2026-07-19_0000.nat``.
    Returns (date_str, time_str) or None if not recognizable.
    """
    stem = Path(name).stem

    match = re.match(r"^(\d{4}-\d{2}-\d{2})_(\d{2}-\d{2})_", stem)
    if match:
        return match.group(1), match.group(2)

    match = re.match(r"^msg15_(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})$", stem)
    if match:
        return match.group(1), f"{match.group(2)}-{match.group(3)}"

    return None


def is_satpy_compatible_msg_name(name: str) -> bool:
    """True if filename matches satpy seviri_l1b_native file_patterns."""
    # e.g. MSG4-SEVI-MSG15-0100-NA-20260719000000.000000000Z-NA
    return bool(re.match(
        r"^MSG\d-[A-Z]{4}-MSG\d{2}-\d{4}-NA-\d{14}\.\d+Z",
        Path(name).stem,
    ))


def normalize_msg_filename(path: Path) -> Path:
    """
    Rename a legacy MSG file to satpy-compatible EUMETSAT naming if needed.
    Returns the path satpy should open (unchanged when already valid).
    """
    if is_satpy_compatible_msg_name(path.name):
        return path

    parsed = parse_msg_slot_from_legacy_name(path.name)
    if parsed is None:
        raise ValueError(
            f"Cannot derive EUMETSAT filename for {path.name!r}. "
            "Re-download via download_msg_for_date() or rename manually using "
            "build_msg_filename(date, slot)."
        )

    date_str, time_str = parsed
    target = path.parent / build_msg_filename(date_str, time_str)
    if target.exists() and target.resolve() != path.resolve():
        logger.info("Satpy-ready file already exists, removing legacy name: %s", path.name)
        path.unlink()
        return target

    logger.info("Renaming legacy MSG file: %s -> %s", path.name, target.name)
    path.rename(target)
    return target


def download_file(url: str, dest: Path, skip_existing: bool = True, retries: int = 3) -> Path:
    """Download a single file, creating parent dirs as needed."""
    dest = dest.parent / sanitize_filename(dest.name)
    if skip_existing and dest.exists() and dest.stat().st_size > 0:
        logger.info("Skipping existing: %s", dest.name)
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None

    for attempt in range(1, retries + 1):
        logger.info("Downloading (attempt %d/%d): %s", attempt, retries, dest.name)
        try:
            with requests.get(url, stream=True, timeout=600) as resp:
                resp.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            f.write(chunk)
            logger.info("Saved %s (%.1f MB)", dest.name, dest.stat().st_size / 1e6)
            return dest
        except (requests.RequestException, OSError) as exc:
            last_error = exc
            logger.warning("Download failed for %s: %s", dest.name, exc)
            if dest.exists():
                dest.unlink()

    raise RuntimeError(f"Failed to download {url} after {retries} attempts") from last_error


def download_wrf_d01(
    date_prefix: str = "2026-07-19",
    dest_dir: Path | None = None,
) -> list[Path]:
    """Download WRF d01 files matching a date prefix from the server."""
    dest_dir = dest_dir or WRF_D01_DIR
    url = urljoin(SERVER_BASE_URL, WRF_SERVER_PATH)
    entries = fetch_directory_listing(url)

    targets = [
        e for e in entries
        if e.startswith("wrfout_d01") and date_prefix in e
    ]
    logger.info("WRF d01 targets for %s: %d files", date_prefix, len(targets))

    downloaded: list[Path] = []
    for name in targets:
        file_url = urljoin(url, name)
        dest = dest_dir / unquote(name)
        downloaded.append(download_file(file_url, dest))

    return downloaded


def download_wrf_d02(
    date_prefix: str = "2026-07-19",
    dest_dir: Path | None = None,
) -> list[Path]:
    """Download WRF d02 files matching a date prefix from the server.

    d02 lives in the SAME /WRF/ server folder as d01 -- distinguished only
    by the 'd02' in the filename, not a separate path.
    """
    dest_dir = dest_dir or (DATA_DIR / "wrf_d02")
    url = urljoin(SERVER_BASE_URL, WRF_SERVER_PATH)
    entries = fetch_directory_listing(url)

    targets = [
        e for e in entries
        if e.startswith("wrfout_d02") and date_prefix in e
    ]
    logger.info("WRF d02 targets for %s: %d files", date_prefix, len(targets))

    downloaded: list[Path] = []
    for name in targets:
        file_url = urljoin(url, name)
        dest = dest_dir / unquote(name)
        downloaded.append(download_file(file_url, dest))

    return downloaded


def download_msg_for_date(
    date_str: str,
    dest_dir: Path | None = None,
    time_slots: list[str] | None = None,
) -> list[Path]:
    """
    Walk HRIT_Native/<year>/<date_str>/<time_slot>/msg15.nat for every
    time slot (or a filtered subset via time_slots, e.g. ["00-00", "01-00"]
    for hourly-only instead of every 15 minutes), download each, and save
    it under a synthetic EUMETSAT-style filename so satpy can read it.
    """
    dest_dir = dest_dir or MSG_DIR
    # HRIT_NATIVE_PATH already ends with /2026/ — date folders are direct children
    date_url = urljoin(SERVER_BASE_URL, f"{HRIT_NATIVE_PATH}{date_str}/")

    slot_entries = fetch_directory_listing(date_url)
    if time_slots is not None:
        slot_entries = [s for s in slot_entries if s in time_slots]

    logger.info("MSG time slots for %s: %d", date_str, len(slot_entries))

    downloaded: list[Path] = []
    for slot in slot_entries:
        slot_url = date_url + slot + "/"
        try:
            files = fetch_directory_listing(slot_url)
        except requests.RequestException as exc:
            logger.warning("Could not list %s: %s", slot_url, exc)
            continue

        nat_files = [f for f in files if f.lower().endswith(".nat")]
        if not nat_files:
            logger.warning("No .nat file found in %s", slot_url)
            continue

        # normally exactly one 'msg15.nat' per slot
        for nat_name in nat_files:
            file_url = slot_url + nat_name
            local_name = build_msg_filename(date_str, slot)
            dest = dest_dir / local_name
            downloaded.append(download_file(file_url, dest))

    return downloaded


def ensure_data_dirs() -> None:
    """Create all expected local data directories."""
    for d in (WRF_D01_DIR, MSG_DIR, DATA_DIR / "wrf_d02", DATA_DIR / "frames"):
        d.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    ensure_data_dirs()

    print("\n=== Exploring WRF directory ===")
    explore_path(WRF_SERVER_PATH, max_depth=1)

    print("\n=== Exploring HRIT_Native/2026/2026-07-19/00-00 ===")
    explore_path(f"{HRIT_NATIVE_PATH}/2026/2026-07-19/00-00", max_depth=1)