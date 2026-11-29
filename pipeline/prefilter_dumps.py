"""Download dump files and keep only the lines of listed pages (laptop side).

Why this exists: the cloud workspace where Spark runs cannot reach Wikimedia,
and moving 1.2 GB per day across to it is slow (it took most of an evening for
the first 14 days). This script runs on a machine that can download the files.
It reads every line of every file once, counts the lines per format check, and
writes out only the lines that belong to the page list. parse_dumps.py then
runs on the much smaller output and rechecks every kept line:

    python -m pipeline.parse_dumps --raw-dir filtered --suffix .txt.gz ...

Which lines are kept
  - every line of the listed wikis whose title is a listed title (any page_id,
    including "null"), so parse_dumps can rebuild the same title -> page_id map;
  - every line of the listed wikis whose page_id appeared with a listed title
    in the --idmap-date user file (redirect titles, "-" titles);
  - every line of the listed wikis that fails a format check, so parse_dumps
    puts it in quarantine as before.
Every page_id seen with a listed title is kept (pf-v2, Nov 29), so parse_dumps
can choose among them (parser pvc-v4: a title can have several page_ids, and a
few pairings are wrong, e.g. "Ahuachapán" with the page_id of "Mukbang"). pf-v1
kept only the page_id with the most views under the title on that day, so for
files filtered with pf-v1 the redirect lines of a title's other page_ids are
missing; the title's own lines are all there.

What is counted for every line of every file (results/prefilter_report.csv)
  lines, 6-field and 5-field lines, bad field count, unknown access value,
  non-numeric total, page_id "null", title "-", total views of lines that pass
  these checks, kept lines and kept views. The hourly code is only checked for
  kept lines (by parse_dumps). views_ok is the number to compare with the API's
  all-projects total for the day.

Order and resume
  --dates takes comma-separated groups and keeps their order, so the most
  useful days come first if the run is stopped. A range written backwards
  (2025-03-13:2025-01-01) runs backwards. Files already in the report are
  skipped, so running the same command again continues where it stopped.
  Raw files are kept (raw/, recorded in raw/manifest.csv) unless --delete-raw.

Usage (from the repository root, on the machine that downloads):
  python -m pipeline.prefilter_dumps --dates 2025-03-14:2025-03-27,2025-03-28:2025-05-31
  python -m pipeline.prefilter_dumps --bundle      # pack filtered/ for transfer

Only the Python standard library is used.
"""
import argparse
import bz2
import csv
import datetime as dt
import gzip
import os
import sys
import tarfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from pipeline import fetch_dumps
from pipeline.common import ACCESS_VALUES, AGENTS, DUMP_BASE, dump_filename, parse_date

PREFILTER_VERSION = "pf-v2"
REPORT_FIELDS = ["file", "data_date", "agent", "lines", "fields_6", "fields_5",
                 "bad_field_count", "bad_access", "bad_total", "null_page_id",
                 "dash_title_lines", "views_ok", "kept_lines", "kept_views",
                 "seconds", "prefilter_version", "finished_at"]
ACCESS = frozenset(a.encode() for a in ACCESS_VALUES)

_lock = threading.Lock()
_LOG = None


def log(msg):
    line = f"{dt.datetime.now():%H:%M:%S} {msg}"
    print(line, flush=True)
    if _LOG:
        with _lock, open(_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def ordered_dates(text):
    """Comma-separated groups, order kept; 'a:b' with a > b runs backwards."""
    out, seen = [], set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            a, b = (parse_date(x) for x in part.split(":"))
            step = 1 if a <= b else -1
            days = [a + dt.timedelta(days=i * step) for i in range(abs((b - a).days) + 1)]
        else:
            days = [parse_date(part)]
        for d in days:
            if d not in seen:
                seen.add(d)
                out.append(d)
    return out


def load_titles(paths, wikis):
    """Union of the titles in one or more page lists (comma-separated paths)."""
    titles = set()
    for path in paths.split(","):
        if not os.path.exists(path):
            log(f"page list {path} not found; skipped")
            continue
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["wiki"] in wikis:
                    titles.add((r["wiki"].encode(), r["title"].replace(" ", "_").encode("utf-8")))
    return titles


def build_id_map(user_file, titles, wiki_prefixes):
    """Every (listed title, page_id) pair in one user file, with its views."""
    views = {}
    with bz2.open(user_file, "rb") as fin:
        for line in fin:
            if not line.startswith(wiki_prefixes):
                continue
            p = line.rstrip(b"\n").split(b" ")
            if len(p) != 6 or p[2] == b"null" or (p[0], p[1]) not in titles:
                continue
            if not p[2].isdigit() or not p[4].isdigit():
                continue
            k = (p[0], p[1], int(p[2]))
            views[k] = views.get(k, 0) + int(p[4])
    return views


# ---- worker side -------------------------------------------------------------
_TITLES = _IDS = _WIKIS = _PREFIXES = None


def _init(titles, ids, wikis):
    global _TITLES, _IDS, _WIKIS, _PREFIXES
    _TITLES, _IDS, _WIKIS = titles, ids, wikis
    _PREFIXES = tuple(w + b" " for w in wikis)


def filter_file(in_path, out_path):
    t0 = time.time()
    c = dict.fromkeys(["lines", "fields_6", "fields_5", "bad_field_count", "bad_access",
                       "bad_total", "null_page_id", "dash_title_lines", "views_ok",
                       "kept_lines", "kept_views"], 0)
    titles, ids, wikis, prefixes = _TITLES, _IDS, _WIKIS, _PREFIXES
    tmp = out_path + ".part"
    lines = f6 = f5 = badf = bada = badt = nulls = dash = views_ok = kept = kept_views = 0
    with bz2.open(in_path, "rb") as fin, gzip.open(tmp, "wb", compresslevel=6) as fout:
        for line in fin:
            lines += 1
            p = line.rstrip(b"\n").split(b" ")
            n = len(p)
            if n == 6:
                f6 += 1
                pid, acc, tot = p[2], p[3], p[4]
            elif n == 5:
                f5 += 1
                pid, acc, tot = None, p[2], p[3]
            else:
                badf += 1
                if line.startswith(prefixes):
                    fout.write(line)
                    kept += 1
                continue
            if pid == b"null":
                nulls += 1
                pid = None
            if p[1] == b"-":
                dash += 1
            if acc not in ACCESS:
                bada += 1
                ok = False
            elif not tot.isdigit():
                badt += 1
                ok = False
            else:
                ok = True
                views_ok += int(tot)
            w = p[0]
            if w in wikis and (not ok or (w, p[1]) in titles
                               or (pid is not None and (w, pid) in ids)):
                fout.write(line)
                kept += 1
                if ok:
                    kept_views += int(tot)
    os.replace(tmp, out_path)
    c.update(lines=lines, fields_6=f6, fields_5=f5, bad_field_count=badf, bad_access=bada,
             bad_total=badt, null_page_id=nulls, dash_title_lines=dash, views_ok=views_ok,
             kept_lines=kept, kept_views=kept_views, seconds=round(time.time() - t0))
    return c


# ---- main side ---------------------------------------------------------------
def read_report(path):
    if not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["file"]: r for r in csv.DictReader(f)}


def append_csv(path, fields, row):
    with _lock:
        exists = os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            if not exists:
                w.writeheader()
            w.writerow(row)


def ensure_raw(date, agent, raw_dir, latest):
    """Download the file unless a current copy is already in raw/."""
    path = os.path.join(raw_dir, dump_filename(date, agent))
    key = (f"{date:%Y-%m-%d}", agent)
    if key in latest and os.path.exists(path) and os.path.getsize(path) > 0:
        return path, None, False
    res = fetch_dumps.process(date, agent, raw_dir, DUMP_BASE, latest, False)
    if res["status"] == "ERROR":
        raise RuntimeError(res.get("msg", "download error"))
    return path, res.get("row"), "row" in res


def bundle(filtered_dir, out_dir, manifest=None, max_mb=350):
    names = sorted(n for n in os.listdir(filtered_dir) if n.endswith(".txt.gz"))
    extra = [n for n in ("prefilter_report.csv", "id_map_prefilter.csv")
             if os.path.exists(os.path.join(filtered_dir, n))]
    os.makedirs(out_dir, exist_ok=True)
    part, size, members, made = 1, 0, [], []

    def flush():
        nonlocal part, size, members
        if not members:
            return
        path = os.path.join(out_dir, f"filtered_part{part:02d}.tar")
        with tarfile.open(path, "w") as tar:
            for m in members:
                tar.add(os.path.join(filtered_dir, m), arcname=m)
        made.append((path, os.path.getsize(path)))
        part, size, members = part + 1, 0, []

    for n in names:
        s = os.path.getsize(os.path.join(filtered_dir, n))
        if members and size + s > max_mb * 1e6:
            flush()
        members.append(n)
        size += s
    members.extend(extra)
    flush()
    if manifest and os.path.exists(manifest):
        import shutil
        shutil.copy(manifest, os.path.join(out_dir, "manifest.csv"))
    for p, s in made:
        log(f"bundle {p}: {s / 1e6:,.0f} MB")
    return made


def main(argv=None):
    global _LOG
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dates", default=None)
    ap.add_argument("--agents", default=",".join(AGENTS))
    ap.add_argument("--wikis", default="en,pt,es,fr,de")
    ap.add_argument("--pages", default="data/city_pages.csv",
                    help="one or more page lists, comma-separated; their titles are combined")
    ap.add_argument("--raw-dir", default="raw")
    ap.add_argument("--out", default="filtered")
    ap.add_argument("--idmap-date", default="2025-03-14")
    ap.add_argument("--workers", type=int, default=0,
                    help="filter processes (default: CPU count - 2, at most 8)")
    ap.add_argument("--download-workers", type=int, default=2)
    ap.add_argument("--delete-raw", action="store_true",
                    help="delete raw files downloaded in this run after they are filtered")
    ap.add_argument("--bundle", action="store_true", help="pack filtered/ into tar files in _transfer/")
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    _LOG = os.path.join("logs", "prefilter.log")
    if args.bundle and not args.dates:
        bundle(args.out, "_transfer", os.path.join(args.raw_dir, "manifest.csv"))
        return 0
    if not args.dates:
        sys.exit("give --dates or --bundle")

    wikis = frozenset(f"{w}.wikipedia".encode() for w in args.wikis.split(","))
    prefixes = tuple(w + b" " for w in wikis)
    titles = load_titles(args.pages, {w.decode() for w in wikis})
    log(f"{len(titles):,} listed titles in {len(wikis)} wikis ({args.pages})")

    manifest_path = os.path.join(args.raw_dir, "manifest.csv")
    os.makedirs(args.raw_dir, exist_ok=True)
    latest = fetch_dumps.latest_entries(fetch_dumps.read_manifest(manifest_path))

    # 1. title -> page_id from one user file
    idmap_csv = os.path.join(args.out, "id_map_prefilter.csv")
    idmap_date = parse_date(args.idmap_date)
    path, row, new = ensure_raw(idmap_date, "user", args.raw_dir, latest)
    if new:
        append_csv(manifest_path, fetch_dumps.MANIFEST_FIELDS, row)
        latest[(row["data_date"], row["agent"])] = row
    t0 = time.time()
    id_map = build_id_map(path, titles, prefixes)
    with open(idmap_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["wiki", "title", "page_id", "views"])
        for (wk, t, pid), v in sorted(id_map.items()):
            w.writerow([wk.decode(), t.decode("utf-8", "replace"), pid, v])
    ids = frozenset((wk, str(pid).encode()) for (wk, _, pid) in id_map)
    n_titles = len({(wk, t) for (wk, t, _) in id_map})
    log(f"page_ids from {os.path.basename(path)}: {n_titles:,} of {len(titles):,} titles found, "
        f"{len(ids):,} page_ids ({time.time() - t0:,.0f} s); saved {idmap_csv}")

    # 2. download (threads) -> filter (processes); results written as they finish
    report_path = os.path.join(args.out, "prefilter_report.csv")
    done = read_report(report_path)
    jobs = [(d, a) for d in ordered_dates(args.dates) for a in args.agents.split(",")
            if dump_filename(d, a) not in done]
    workers = args.workers or max(1, min(8, (os.cpu_count() or 2) - 2))
    log(f"{len(jobs)} files to do ({len(done)} already in {report_path}); "
        f"{args.download_workers} downloads and {workers} filter processes at a time")
    state = {"done": 0, "failed": 0, "t0": time.time()}
    total = len(jobs)

    fl_pool = ProcessPoolExecutor(workers, initializer=_init, initargs=(titles, ids, wikis))
    dl_pool = ThreadPoolExecutor(max(1, args.download_workers))
    sem = threading.Semaphore(workers * 2)  # do not run far ahead of the filters

    def filtered(fut, d, a, raw_path, downloaded_now):
        name = dump_filename(d, a)
        try:
            c = fut.result()
        except Exception as e:  # noqa: BLE001
            state["failed"] += 1
            log(f"FAILED filter {name}: {e}")
            sem.release()
            return
        c.update(file=name, data_date=f"{d:%Y-%m-%d}", agent=a,
                 prefilter_version=PREFILTER_VERSION,
                 finished_at=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        append_csv(report_path, REPORT_FIELDS, c)
        if args.delete_raw and downloaded_now:
            os.remove(raw_path)
        state["done"] += 1
        el = time.time() - state["t0"]
        eta = el / state["done"] * (total - state["done"] - state["failed"])
        log(f"[{state['done']}/{total}] {name}: {c['lines']:,} lines, kept {c['kept_lines']:,} "
            f"({c['seconds']} s); about {eta / 3600:.1f} h left")
        sem.release()

    def fetch_then_filter(d, a):
        sem.acquire()
        name = dump_filename(d, a)
        try:
            raw_path, row, new_file = ensure_raw(d, a, args.raw_dir, latest)
        except Exception as e:  # noqa: BLE001
            state["failed"] += 1
            log(f"FAILED download {name}: {e}")
            sem.release()
            return
        if new_file:
            append_csv(manifest_path, fetch_dumps.MANIFEST_FIELDS, row)
        out_path = os.path.join(args.out, name.replace(".bz2", ".txt.gz"))
        fut = fl_pool.submit(filter_file, raw_path, out_path)
        fut.add_done_callback(lambda f: filtered(f, d, a, raw_path, new_file))

    futs = [dl_pool.submit(fetch_then_filter, d, a) for d, a in jobs]
    for f in futs:
        f.result()
    dl_pool.shutdown(wait=True)
    fl_pool.shutdown(wait=True)
    log(f"finished: {state['done']} filtered, {state['failed']} failed "
        f"in {(time.time() - state['t0']) / 3600:.1f} h")
    if state["failed"]:
        log("Run the same command again to retry the failed files.")
        return 1
    bundle(args.out, "_transfer", manifest_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
