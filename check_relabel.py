"""
Ghost Readers - week-1 data check
=================================
Question: do the PUBLIC pageview data for May 2025 still carry the OLD
("human") labels, or were they overwritten by Wikimedia's 2025 backfill?

What it does (run on your own computer, normal internet):
  1. HEAD the pageview_complete daily files and print Last-Modified.
     Files for 2025-05 dated ~June 2025  -> original, old labels.
     Files dated Sept 2025 or later       -> regenerated, new labels.
  2. Download ONE daily "user" file (default 2025-05-25, peak of the Brazil
     bot wave), stream-decompress it, keep only the city pages in CITY_PAGES.
  3. Ask the Pageviews API for the same pages / same day (agent=user).
  4. Compare dump vs API. Equal -> both carry the same labels.

Usage (from the repository root):
  python check_relabel.py                 # full run (downloads ~0.5-1 GB)
  python check_relabel.py --headers-only  # step 1 only, takes seconds

Only the Python standard library is used.
"""
import argparse
import bz2
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict

# Wikimedia asks for a descriptive User-Agent with a way to contact you.
# Replace the address with your own before running.
USER_AGENT = "GhostReaders-NYU-BigData-class/0.1 (contact: kl5975@nyu.edu)"

DUMP_BASE = "https://dumps.wikimedia.org/other/pageview_complete"
API_BASE = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"

# (wiki code as in the dump, API project, title) - a small mixed sample.
# Brazilian/Portuguese pages are included on purpose: the May 2025 bot wave
# came mostly from Brazil.
CITY_PAGES = [
    ("pt.wikipedia", "pt.wikipedia", "São_Paulo"),
    ("pt.wikipedia", "pt.wikipedia", "Rio_de_Janeiro"),
    ("pt.wikipedia", "pt.wikipedia", "Brasília"),
    ("pt.wikipedia", "pt.wikipedia", "Salvador_(Bahia)"),
    ("pt.wikipedia", "pt.wikipedia", "Lisboa"),
    ("en.wikipedia", "en.wikipedia", "New_York_City"),
    ("en.wikipedia", "en.wikipedia", "Paris"),
    ("en.wikipedia", "en.wikipedia", "London"),
    ("en.wikipedia", "en.wikipedia", "São_Paulo"),
    ("en.wikipedia", "en.wikipedia", "Tokyo"),
]

HEADER_DATES = ["2024-05-25", "2025-04-12", "2025-05-25", "2025-06-15",
                "2025-08-15", "2025-10-15"]


def http(url, method="GET"):
    req = urllib.request.Request(url, method=method,
                                 headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=60)


def dump_url(date, agent):
    y, m, d = date.split("-")
    return f"{DUMP_BASE}/{y}/{y}-{m}/pageviews-{y}{m}{d}-{agent}.bz2"


def check_headers(out_rows):
    print("\n[1] Last-Modified of daily dump files")
    for date in HEADER_DATES:
        for agent in ("user", "automated"):
            url = dump_url(date, agent)
            try:
                with http(url, "HEAD") as r:
                    lm = r.headers.get("Last-Modified")
                    size = int(r.headers.get("Content-Length", 0)) / 1e6
            except Exception as e:  # noqa: BLE001
                lm, size = f"ERROR {e}", 0
            print(f"  {date} {agent:9s} {size:8.1f} MB  {lm}")
            out_rows.append({"date": date, "agent": agent,
                             "size_mb": round(size, 1), "last_modified": lm})


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        print(f"  already downloaded: {path}")
        return
    tmp = path + ".part"
    with http(url) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length", 0))
        done, t0 = 0, time.time()
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done/1e6:,.0f}/{total/1e6:,.0f} MB "
                      f"({done/max(time.time()-t0,1)/1e6:.1f} MB/s)",
                      end="", flush=True)
    print()
    os.replace(tmp, path)


def parse_line(line):
    """Return (wiki, title, page_id, access, daily_total) or None.

    Rows with a page id have 6 fields, rows without have 5 (known issue
    in the readme), so the numeric fields are read from the right.
    """
    parts = line.rstrip("\n").split(" ")
    if len(parts) == 6:
        wiki, title, page_id, access, total, _hourly = parts
    elif len(parts) == 5:
        wiki, title, access, total, _hourly = parts
        page_id = ""
    else:
        return None
    try:
        return wiki, title, page_id, access, int(total)
    except ValueError:
        return None


def dump_counts(path, wanted):
    counts = defaultdict(int)
    wikis = {w for w, _ in wanted}
    n = 0
    with bz2.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            n += 1
            if n % 5_000_000 == 0:
                print(f"\r  scanned {n:,} rows", end="", flush=True)
            if not line.startswith(tuple(w + " " for w in wikis)):
                continue
            rec = parse_line(line)
            if rec and (rec[0], rec[1]) in wanted:
                counts[(rec[0], rec[1])] += rec[4]
    print(f"\r  scanned {n:,} rows")
    return counts


def api_count(project, title, date):
    day = date.replace("-", "")
    t = urllib.parse.quote(title, safe="")
    url = f"{API_BASE}/{project}/all-access/user/{t}/daily/{day}/{day}"
    try:
        with http(url) as r:
            items = json.load(r).get("items", [])
        return sum(i["views"] for i in items)
    except Exception as e:  # noqa: BLE001
        return f"ERROR {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2025-05-25")
    ap.add_argument("--headers-only", action="store_true")
    args = ap.parse_args()

    if "YOUR_EMAIL_HERE" in USER_AGENT:
        sys.exit("Edit USER_AGENT at the top of the script first.")

    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(here, "raw"), exist_ok=True)
    os.makedirs(os.path.join(here, "results"), exist_ok=True)

    header_rows = []
    check_headers(header_rows)
    with open(os.path.join(here, "results", "dump_last_modified.csv"), "w",
              newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header_rows[0].keys())
        w.writeheader()
        w.writerows(header_rows)
    if args.headers_only:
        return

    print(f"\n[2] Download user dump for {args.date}")
    url = dump_url(args.date, "user")
    path = os.path.join(here, "raw", os.path.basename(url))
    download(url, path)
    wanted = {(w, t) for w, _, t in CITY_PAGES}
    d_counts = dump_counts(path, wanted)

    print(f"\n[3] Pageviews API (agent=user) for {args.date}")
    rows = []
    for wiki, project, title in CITY_PAGES:
        a = api_count(project, title, args.date)
        d = d_counts.get((wiki, title), 0)
        diff = (d - a) if isinstance(a, int) else ""
        rows.append({"wiki": wiki, "title": title, "dump_user": d,
                     "api_user": a, "dump_minus_api": diff})
        print(f"  {wiki:13s} {title:22s} dump={d:>9} api={a!s:>9} diff={diff}")
        time.sleep(0.2)

    out = os.path.join(here, "results", f"dump_vs_api_{args.date}.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    diffs = [r["dump_minus_api"] for r in rows if isinstance(r["dump_minus_api"], int)]
    print("\n[4] Verdict")
    if diffs and all(x == 0 for x in diffs):
        print("  Dump == API: both show the same labels (most likely the new, "
              "backfilled ones). The old 'human' numbers are not in either.")
    elif diffs:
        print("  Dump != API: the two sources disagree. The difference is a "
              "candidate set of relabeled (bot) views - inspect the CSV.")
    print(f"  Saved: {out}")


if __name__ == "__main__":
    main()
