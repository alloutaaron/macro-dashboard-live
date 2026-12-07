#!/usr/bin/env python3
"""Copy the latest master Excel file from GitHub into a folder on this Mac.

    ./run.sh sync_excel.py

Run every hour by launchd (launchd/com.aaron.macro-data.sync.plist) while the
Mac is awake. Downloads only when GitHub has a newer copy. Read-only: nothing
here ever sends anything back, so edits to the local copy stay local.
"""
import json, ssl, sys, urllib.request, datetime as dt
from pathlib import Path
import certifi

REPO = "alloutaaron/macro-dashboard-live"
ASSET = "macro-data.xlsx"
DEST = Path.home() / "Documents" / "Claude - Co Work" / "Macro Data"
CTX = ssl.create_default_context(cafile=certifi.where())


def get(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"User-Agent": "macro-data-sync",
                                               "Accept": accept})
    return urllib.request.urlopen(req, timeout=120, context=CTX).read()


def main():
    rel = json.loads(get(f"https://api.github.com/repos/{REPO}/releases/tags/data"))
    asset = next((a for a in rel.get("assets", []) if a["name"] == ASSET), None)
    if asset is None:
        print("no master on GitHub yet"); return
    DEST.mkdir(parents=True, exist_ok=True)
    stamp = DEST / ".synced"
    if stamp.exists() and stamp.read_text().strip() == asset["updated_at"] \
            and (DEST / ASSET).exists():
        print(f"up to date ({asset['updated_at']})"); return
    body = get(asset["browser_download_url"], accept="application/octet-stream")
    if body[:2] != b"PK":            # an .xlsx is a zip; anything else is an error page
        sys.exit("download was not an Excel file; local copy left as it was")
    tmp = DEST / (ASSET + ".part")
    tmp.write_bytes(body)
    tmp.replace(DEST / ASSET)        # atomic: a half-written file never appears
    stamp.write_text(asset["updated_at"])
    print(f"{dt.datetime.now():%Y-%m-%d %H:%M} copied {len(body)/1e6:.1f} MB "
          f"(GitHub copy of {asset['updated_at']})")


if __name__ == "__main__":
    main()
