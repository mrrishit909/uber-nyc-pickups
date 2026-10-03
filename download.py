"""Step 1: FiveThirtyEight's Uber pickup files for New York City: April to September 2014 and January to June 2015, with the taxi zone lookup.

    ./venv/bin/python download.py   -> data/ (8 files), results/pull.json

github.com/fivethirtyeight/uber-tlc-foil-response, folder uber-trip-data, pinned to commit c875c79 (14 October 2015). FiveThirtyEight obtained the data from the New York City Taxi & Limousine Commission (TLC) with a Freedom of Information Law
request in 2015 and published it with its stories. The repository states no licence; the records are the TLC's public records, so this project cites the source, and publishes only counts, never the pickups themselves. 2014: one row per pickup
(date and time, latitude, longitude, the TLC base code), 4.5 million in six files. 2015: one row per pickup (dispatching base, date and time, affiliated base, taxi zone id), 14.3 million in one zipped file. The zone lookup (zone id to borough and
zone name) uses bare carriage returns as line endings. About 280 MB, so none of it is committed; this script fetches it.
"""
import hashlib
import io
import json
import ssl
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import certifi

HERE = Path(__file__).parent
BASE = "https://raw.githubusercontent.com/fivethirtyeight/uber-tlc-foil-response/c875c79a275179591eef062050faf77db1020563/uber-trip-data/"
FILES = [f"uber-raw-data-{m}14.csv" for m in ("apr", "may", "jun", "jul", "aug", "sep")] + ["uber-raw-data-janjune-15.csv.zip", "taxi-zone-lookup.csv"]
CTX = ssl.create_default_context(cafile=certifi.where())


def main():
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "results").mkdir(exist_ok=True)
    info = {"pulled": date.today().isoformat(), "files": {}}
    for name in FILES:
        blob = urllib.request.urlopen(urllib.request.Request(BASE + name, headers={"User-Agent": "research-portfolio (Rishit Raj Mathur)"}), context=CTX, timeout=600).read()
        (HERE / "data" / name).write_bytes(blob)
        raw = zipfile.ZipFile(io.BytesIO(blob)).read(zipfile.ZipFile(io.BytesIO(blob)).namelist()[0]) if name.endswith(".zip") else blob
        info["files"][name] = {"url": BASE + name, "bytes": len(blob), "rows": len(raw.splitlines()) - 1, "sha256": hashlib.sha256(blob).hexdigest()}
    (HERE / "results" / "pull.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps({k: (v["rows"], v["bytes"]) for k, v in info["files"].items()}, indent=1))


if __name__ == "__main__":
    main()
