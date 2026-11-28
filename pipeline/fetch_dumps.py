"""Download daily pageview dumps and keep a manifest of every file version.

Why a manifest: Wikimedia rewrites published dump files in batches (README,
finding 2). A number is only reproducible if we know WHICH version of a file
it came from. Every download is recorded in raw/manifest.csv with the
server's Last-Modified date, size and SHA-256.

Running it again doubles as a change detector:
  * same Last-Modified as in the manifest -> "unchanged", nothing downloaded
  * different Last-Modified               -> "CHANGED": the old file is kept,
    renamed to ...__lmYYYYMMDDTHHMMSS.bz2, and the new version is downloaded
    under the normal name

Usage (from the repository root):
  python -m pipeline.fetch_dumps --dates 2025-03-14:2025-03-27
  python -m pipeline.fetch_dumps --dates 2025-03-14:2025-03-27 --check-only
  python -m pipeline.fetch_dumps --dates 2025-03-21 --agents user

--check-only only asks the server for headers (seconds, no download) and
exits with code 3 if any file changed since it was downloaded. Run it before
every analysis session.

Only the Python standard library is used.
"""
import argparse
import csv
import datetime as dt
import email.utils
import hashlib
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from pipeline.common import (AGENTS, DUMP_BASE, USER_AGENT, dump_filename,
                             dump_url, parse_dates_arg)

MANIFEST_FIELDS = ["data_date", "agent", "file", "url", "last_modified",
                   "bytes", "sha256", "downloaded_at", "status"]


def http(url, method="GET"):
    req = urllib.request.Request(url, method=method,
                                 headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=120)


def head(url):
    with http(url, "HEAD") as r:
        return r.headers.get("Last-Modified", ""), int(r.headers.get("Content-Length", 0))


def lm_tag(last_modified):
    """'Mon, 29 Sep 2025 23:57:46 GMT' -> '20250929T235746'."""
    try:
        return email.utils.parsedate_to_datetime(last_modified).strftime("%Y%m%dT%H%M%S")
    except (TypeError, ValueError):
        return "unknown"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, path, retries=3):
    tmp = path + ".part"
    for attempt in range(1, retries + 1):
        try:
            with http(url) as r, open(tmp, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            os.replace(tmp, path)
            return
        except Exception as e:  # noqa: BLE001
            print(f"  retry {attempt}/{retries} {url}: {e}", flush=True)
            time.sleep(5 * attempt)
    raise RuntimeError(f"download failed: {url}")


def read_manifest(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def latest_entries(rows):
    """(data_date, agent) -> most recent manifest row for the current file."""
    latest = {}
    for r in rows:
        if r["status"] in ("new", "CHANGED"):
            latest[(r["data_date"], r["agent"])] = r
    return latest


def process(date, agent, raw_dir, base, latest, check_only):
    url = dump_url(date, agent, base)
    name = dump_filename(date, agent)
    path = os.path.join(raw_dir, name)
    key = (f"{date:%Y-%m-%d}", agent)
    try:
        lm, size = head(url)
    except Exception as e:  # noqa: BLE001
        return {"key": key, "status": "ERROR", "msg": str(e)}

    prev = latest.get(key)
    have_file = os.path.exists(path) and os.path.getsize(path) > 0
    if prev and prev["last_modified"] == lm and have_file:
        return {"key": key, "status": "unchanged", "lm": lm}
    status = "CHANGED" if prev and prev["last_modified"] != lm else "new"
    if check_only:
        if not prev:
            status = "not_downloaded"
        elif prev["last_modified"] == lm:
            status = "file_missing"  # same version on the server, local copy gone
        return {"key": key, "status": status, "lm": lm,
                "prev_lm": prev["last_modified"] if prev else ""}

    if status == "CHANGED" and have_file:
        # Keep the old snapshot instead of overwriting it.
        keep = path.replace(".bz2", f"__lm{lm_tag(prev['last_modified'])}.bz2")
        os.replace(path, keep)
        print(f"  {name}: changed on the server; old copy kept as {os.path.basename(keep)}")
    print(f"  downloading {name} ({size / 1e6:,.0f} MB)", flush=True)
    t0 = time.time()
    download(url, path)
    row = {"data_date": key[0], "agent": agent, "file": name, "url": url,
           "last_modified": lm, "bytes": os.path.getsize(path),
           "sha256": sha256(path),
           "downloaded_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "status": status}
    print(f"  done {name} in {time.time() - t0:,.0f} s", flush=True)
    return {"key": key, "status": status, "lm": lm, "row": row,
            "prev_lm": prev["last_modified"] if prev else ""}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dates", required=True,
                    help="e.g. 2025-03-14:2025-03-27 or 2025-03-14,2025-05-25")
    ap.add_argument("--agents", default=",".join(AGENTS))
    ap.add_argument("--raw-dir", default="raw")
    ap.add_argument("--base-url", default=DUMP_BASE, help=argparse.SUPPRESS)
    ap.add_argument("--workers", type=int, default=2,
                    help="parallel downloads; Wikimedia allows about 2-3 per IP")
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args(argv)

    if "YOUR_EMAIL_HERE" in USER_AGENT:
        sys.exit("Edit USER_AGENT in pipeline/common.py first.")
    os.makedirs(args.raw_dir, exist_ok=True)
    manifest_path = os.path.join(args.raw_dir, "manifest.csv")
    rows = read_manifest(manifest_path)
    latest = latest_entries(rows)

    jobs = [(d, a) for d in parse_dates_arg(args.dates)
            for a in args.agents.split(",")]
    print(f"{len(jobs)} files, {'header check only' if args.check_only else 'download'}")
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        results = list(ex.map(lambda j: process(j[0], j[1], args.raw_dir,
                                                args.base_url, latest,
                                                args.check_only), jobs))

    new_rows = [r["row"] for r in results if "row" in r]
    if new_rows:
        exists = os.path.exists(manifest_path)
        with open(manifest_path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
            if not exists:
                w.writeheader()
            w.writerows(new_rows)

    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
        if r["status"] in ("CHANGED", "ERROR"):
            extra = r.get("msg") or f"was {r.get('prev_lm', '?')}, now {r.get('lm')}"
            print(f"  {r['status']}: {r['key'][0]} {r['key'][1]} ({extra})")
    print("summary:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    if counts.get("CHANGED"):
        print("Some files changed on the server since we downloaded them. "
              "Results built from the old copies need their snapshot date noted.")
        return 3
    return 1 if counts.get("ERROR") else 0


if __name__ == "__main__":
    sys.exit(main())
