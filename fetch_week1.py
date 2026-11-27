"""
Ghost Readers - week-1 audit, reproducible version (stdlib only).
Rebuilds the raw data behind results/ on any machine with normal internet:

  1. dump_file_dates.csv    - Last-Modified and size of every pageview_complete
                              daily file, Jan 2024 - Oct 2026 (directory listings,
                              no large downloads)
  2. api_aggregate_daily.csv - daily views by agent (user/automated/spider) for
                              all-projects, en.wikipedia, pt.wikipedia
  3. api_city_pages_daily.csv - same for the 10 city pages in check_relabel.py

Usage (from the repository root):  python fetch_week1.py
Put your own contact address in USER_AGENT first (Wikimedia asks for one).
"""
import csv, json, os, re, time, urllib.parse, urllib.request

USER_AGENT = "GhostReaders-NYU-BigData-class/0.1 (contact: kl5975@nyu.edu)"
DUMPS = "https://dumps.wikimedia.org/other/pageview_complete"
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews"
START, END = "20240101", "20261031"
PAGES = [("pt.wikipedia", t) for t in ["São_Paulo", "Rio_de_Janeiro", "Brasília", "Salvador_(Bahia)", "Lisboa"]] + \
        [("en.wikipedia", t) for t in ["New_York_City", "Paris", "London", "São_Paulo", "Tokyo"]]
AGENTS = ["user", "automated", "spider"]


def get(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # noqa: BLE001
            print("  retry", i + 1, url, e)
            time.sleep(2)
    return ""


def months():
    y, m = 2024, 1
    while (y, m) <= (2026, 10):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def main():
    if "YOUR_EMAIL_HERE" in USER_AGENT:
        raise SystemExit("Edit USER_AGENT at the top of the script first.")
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "results", "raw_week1")
    os.makedirs(out, exist_ok=True)

    print("[1] dump file dates")
    pat = re.compile(r"pageviews-(\d{8})-(user|automated)\.bz2</a>\s+(\S+ \S+)\s+(\d+)")
    with open(os.path.join(out, "dump_file_dates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["data_date", "agent", "last_modified", "bytes"])
        for y, m in months():
            for row in pat.findall(get(f"{DUMPS}/{y}/{y}-{m:02d}/")):
                w.writerow(row)

    print("[2] aggregate daily")
    with open(os.path.join(out, "api_aggregate_daily.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scope", "agent", "date", "views"])
        for scope in ["all-projects", "en.wikipedia", "pt.wikipedia"]:
            for ag in AGENTS:
                items = json.loads(get(f"{API}/aggregate/{scope}/all-access/{ag}/daily/{START}/{END}") or "{}").get("items", [])
                for it in items:
                    w.writerow([scope, ag, it["timestamp"][:8], it["views"]])

    print("[3] city pages daily")
    with open(os.path.join(out, "api_city_pages_daily.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["project", "title", "agent", "date", "views"])
        for proj, title in PAGES:
            for ag in AGENTS:
                t = urllib.parse.quote(title, safe="")
                items = json.loads(get(f"{API}/per-article/{proj}/all-access/{ag}/{t}/daily/{START}/{END}") or "{}").get("items", [])
                for it in items:
                    w.writerow([proj, title, ag, it["timestamp"][:8], it["views"]])
                time.sleep(0.2)
    print("saved to", out)


if __name__ == "__main__":
    main()
