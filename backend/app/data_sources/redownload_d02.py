import requests, os, re
from urllib.parse import unquote

base_url = "http://203.135.4.150:3666/WRF/"
save_dir = r"e:\Internhip Data\Assignment 5\nowcasting-dashboard\data\wrf_d02\\"
os.makedirs(save_dir, exist_ok=True)

r = requests.get(base_url, timeout=10)
links = re.findall(r'href="([^"]+)"', r.text)

target_dates = ["2026-07-19", "2026-07-20"]
wanted = sorted([
    l for l in links
    if "d02" in l and any(d in l for d in target_dates)
])

print(f"found {len(wanted)} d02 files")
for f in wanted:
    print(f)

for fname in wanted:
    url = base_url + fname
    clean_name = unquote(fname).replace(":", "_")
    local_path = save_dir + clean_name
    if os.path.exists(local_path):
        print("already have", clean_name)
        continue
    print("downloading", clean_name, "...")
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(local_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
    print("done:", clean_name)

print("\n--- final check ---")
for f in sorted(os.listdir(save_dir)):
    print(f)