Pakistan Weather Nowcasting Dashboard

Interactive map visualization of MSG infrared satellite data over Pakistan, styled like Windy.com's IR view. WRF NetCDF files provide the geographic reference grid. Built for an internship data-visualization assignment — model training is explicitly out of scope for this deliverable.

What's real vs placeholder
Component	Status
WRF d01/d02 NetCDF reading	Real — reads local wrfout_* files
MSG .nat satellite files	Real — downloaded from institutional server
IR colormap overlay	Real — brightness temperature -> RGB
Map UI (Leaflet)	Real — OSM basemap + image overlay
Prerequisites
Python 3.11+ (tested on 3.13)
A modern browser
git
Setup
powershell
cd "e:\Internhip Data\Assignment 5\nowcasting-dashboard"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
cd backend
pip install -r requirements.txt
Download the data (not included in this repo — see below)

Raw WRF and MSG files are large binary data (hundreds of MB to GB) and are not committed to this repository. You need to download them yourself before the dashboard has anything to show.

Files are fetched from the institutional server at http://203.135.4.150:3666/:

WRF d01 (parent domain, hourly) and d02 (child domain, 15-min) both live in the same /WRF/ folder on the server, distinguished by filename (wrfout_d01_... vs wrfout_d02_...).
MSG .nat files live under /HRIT_Native/<year>/<date>/<HH-MM>/msg15.nat. The server names every file identically (msg15.nat) — the downloader reconstructs a proper timestamped filename from the folder path so the satpy reader can parse it correctly. Do not rename these files manually.

Run the bulk downloader:

powershell
cd backend
$env:PYTHONPATH = "."
python scripts/download.py

This is safe to re-run — already-downloaded files are skipped automatically, and any files that fail to download are retried on the next run without re-fetching what already succeeded.

To download a different or narrower date range, edit DATES and HOURLY_SLOTS at the top of scripts/download.py.

Operating the dashboard — step by step

Once data is downloaded, this is the full sequence to go from raw files to a running dashboard in your browser.

1. Verify WRF reads correctly (optional sanity check)

powershell
cd backend
python -m app.data_sources.wrf_reader

Should print variable names and Pakistan-region lat/lon bounds.

2. Generate colorized frames from MSG data

powershell
python scripts/generate_frames.py

Reads every .nat file in data/msg/, crops it to the Pakistan region, extracts the IR channel, applies the infrared colormap, and writes a PNG plus geographic bounds into data/frames/. Re-run this any time you add new MSG files — it skips frames that already exist.

3. Start the backend API

powershell
cd backend
$env:PYTHONPATH = "."
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

Leave this running in its own terminal. Check it's working by visiting:

http://127.0.0.1:8000/api/timestamps — should list every generated frame
http://127.0.0.1:8000/api/legend — should return the colormap scale

4. Start the frontend, in a separate terminal

powershell
cd "e:\Internhip Data\Assignment 5\nowcasting-dashboard\frontend"
python -m http.server 5500

5. Open the dashboard Go to http://127.0.0.1:5500 in your browser. The map should load centered on Pakistan, with a colorized infrared overlay and a timeline slider along the bottom to step through available timestamps. Both the backend (port 8000) and frontend (port 5500) servers must stay running at the same time for this to work.

Project layout
nowcasting-dashboard/
  backend/
    app/
      main.py                FastAPI app, API routes
      config.py               Server URL, local paths, domain bounds
      data_sources/
        downloader.py          Fetches WRF + MSG from the institutional server
        wrf_reader.py           Opens wrfout files, extracts variables
        msg_reader.py            Opens .nat files, crops, extracts IR channel
      processing/
        regrid.py               Reprojects MSG onto the WRF grid
        colormap.py              Brightness-temperature -> RGB
        frame_pipeline.py        Orchestrates one file -> one PNG + bounds
    scripts/
      download.py               Bulk downloader (WRF d01/d02 + hourly MSG)
      generate_frames.py         Runs the frame pipeline over all local MSG files
    requirements.txt
  frontend/
    index.html
    src/
      map.js                    Map init, overlay logic
      timeline.js                 Slider, play/pause
      style.css
  data/                        NOT committed to git — see Download section
    wrf_d01/
    wrf_d02/
    msg/
    frames/                    Generated PNGs — small enough to commit if desired
Known limitations
WRF d01 is hourly, d02 is every 15 minutes — timestamps don't align 1:1 between the two, and MSG downloads currently target the hourly cadence to match d01.
MSG and WRF are regridded with nearest-neighbour; fine detail may differ from native resolution.
GFS and model training are explicitly out of scope for this deliverable per the instructor's clarified requirements.
Frame generation for a full day (24 hourly frames) takes a few minutes on first run; subsequent runs skip already-generated frames.