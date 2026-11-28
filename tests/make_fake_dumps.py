"""Make fake pageview dumps with KNOWN hidden bots, to test the pipeline offline.

The fake files use the real line format (wiki title page_id access total
hourly) and the real file names, and copy the quirks we have to handle:
'-' titles, redirect titles sharing a page_id, lines with no page_id, broken
lines, and non-city pages that must be filtered out.

Traffic per page and day = humans + "known" bots + "evasive" bots.
  known bots   flat over 24 hours, mostly desktop; every filter catches them
  evasive bots bursts in 2 hours shared by all pages of a wiki that day,
               partly mobile; only the NEW filter catches them
Before Mar 21, 2025 (old filter): automated = known; user = human + evasive.
From Mar 21, 2025 (new filter):  automated = known + evasive; user = human.
So on old days the true "ghost" views are exactly the evasive bot views,
which tests/truth.csv records.

Usage:
  python tests/make_fake_dumps.py --out /tmp/gr_fake --dates 2025-03-14:2025-03-27
"""
import argparse
import bz2
import csv
import datetime as dt
import email.utils
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pipeline.common import dump_filename, label_regime, parse_dates_arg  # noqa: E402

WIKIS = {  # wiki -> (peak hour of human traffic in UTC, title prefix, share of pages with evasive bots)
    "en.wikipedia": (16, "City", 0.25),
    "pt.wikipedia": (22, "Cidade", 0.6),
    "es.wikipedia": (20, "Ciudad", 0.3),
}
WIKI_IDS = {"en.wikipedia": 1, "pt.wikipedia": 2, "es.wikipedia": 3}
HUMAN_ACCESS = {"desktop": 0.35, "mobile-web": 0.6, "mobile-app": 0.05}
KNOWN_ACCESS = {"desktop": 0.95, "mobile-web": 0.05, "mobile-app": 0.0}
EVASIVE_ACCESS = {"desktop": 0.6, "mobile-web": 0.4, "mobile-app": 0.0}


def human_profile(peak):
    w = []
    for h in range(24):
        d = min(abs(h - peak), 24 - abs(h - peak))
        w.append(0.15 + math.exp(-(d * d) / (2 * 4.0 ** 2)))
    s = sum(w)
    return [x / s for x in w]


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 50:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def encode(hourly):
    return "".join(f"{chr(65 + h)}{c}" for h, c in enumerate(hourly) if c > 0)


def sample_hours(rng, total, profile):
    return [poisson(rng, total * p) for p in profile]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--dates", default="2025-03-14:2025-03-27")
    ap.add_argument("--cities", type=int, default=60)
    ap.add_argument("--noise-pages", type=int, default=300)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)

    rng = random.Random(args.seed)
    raw = os.path.join(args.out, "raw")
    os.makedirs(raw, exist_ok=True)
    os.makedirs(os.path.join(args.out, "data"), exist_ok=True)
    dates = parse_dates_arg(args.dates)

    # Pages: each city exists in 1-3 wikis and shares its qid across them.
    pages = []
    for n in range(1, args.cities + 1):
        k = rng.choice([1, 2, 3, 3])
        for wiki in rng.sample(list(WIKIS), k):
            peak, prefix, ev_share = WIKIS[wiki]
            pages.append({
                "qid": f"Q{1000 + n}", "wiki": wiki, "title": f"{prefix}_{n}",
                "page_id": WIKI_IDS[wiki] * 100000 + n,
                "base": math.exp(rng.gauss(6.0, 1.0)),
                "known": rng.uniform(0.02, 0.08),
                "evasive_page": rng.random() < ev_share,
                "no_page_id": wiki == "es.wikipedia" and n % 10 == 0,
                "redirect": n % 7 == 0,
            })
    with open(os.path.join(args.out, "data", "city_pages.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["qid", "type", "label_en", "wiki", "title", "country_qid", "lat", "lon",
                    "population", "sitelinks"])
        for p in pages:
            title = p["title"].replace("_", " ") if p["page_id"] % 2 else p["title"]
            w.writerow([p["qid"], "city", p["title"], p["wiki"], title, "", "", "", "", ""])
        w.writerow(["Q9999", "city", "Not in dumps", "en.wikipedia", "Nowhere_City",
                    "", "", "", "", ""])

    truth = []
    manifest = []
    for d in dates:
        regime = label_regime(d)
        weekend = d.weekday() >= 5
        lines = {"user": [], "automated": []}
        burst_hours = {w: rng.sample(range(24), 2) for w in WIKIS}
        for p in pages:
            peak = WIKIS[p["wiki"]][0]
            human = p["base"] * (0.9 if weekend else 1.0) * rng.uniform(0.85, 1.15)
            known = human * p["known"]
            evasive = 0.0
            if p["evasive_page"] and rng.random() < 0.7:
                evasive = human * rng.uniform(0.1, 0.6)
            ev_profile = [0.0] * 24
            for h in burst_hours[p["wiki"]]:
                ev_profile[h] = 0.5
            comps = {
                "human": (human, human_profile(peak), HUMAN_ACCESS),
                "known": (known, [1 / 24] * 24, KNOWN_ACCESS),
                "evasive": (evasive, ev_profile, EVASIVE_ACCESS),
            }
            sampled = {}
            for name, (vol, prof, acc) in comps.items():
                sampled[name] = {a: sample_hours(rng, vol * share, prof) for a, share in acc.items()}
            if regime == "old":
                groups = {"user": ["human", "evasive"], "automated": ["known"]}
            else:
                groups = {"user": ["human"], "automated": ["known", "evasive"]}
            for agent, names in groups.items():
                for access in HUMAN_ACCESS:
                    hourly = [sum(sampled[nm][access][h] for nm in names) for h in range(24)]
                    total = sum(hourly)
                    if total == 0:
                        continue
                    title = "-" if access == "mobile-app" else p["title"]
                    if p["redirect"] and access == "desktop" and agent == "user":
                        red = [c // 20 for c in hourly]
                        hourly = [a - b for a, b in zip(hourly, red)]
                        if sum(red):
                            lines[agent].append(
                                f"{p['wiki']} {p['title']}_(redirect) {p['page_id']} {access} {sum(red)} {encode(red)}")
                        total = sum(hourly)
                    if p["no_page_id"]:
                        lines[agent].append(f"{p['wiki']} {p['title']} {access} {total} {encode(hourly)}")
                    else:
                        lines[agent].append(f"{p['wiki']} {title} {p['page_id']} {access} {total} {encode(hourly)}")
            truth.append({"date": d.isoformat(), "qid": p["qid"], "wiki": p["wiki"],
                          "regime": regime,
                          **{f"{nm}_views": sum(sum(v) for v in sampled[nm].values()) for nm in sampled}})
        for agent in lines:
            for k in range(args.noise_pages):
                wiki = rng.choice(list(WIKIS))
                hourly = sample_hours(rng, rng.uniform(5, 500), human_profile(WIKIS[wiki][0]))
                if sum(hourly):
                    lines[agent].append(f"{wiki} Other_{k} {900000 + k} desktop {sum(hourly)} {encode(hourly)}")
            lines[agent].append("en.wikipedia Bad Title With Spaces 1 desktop 3 A3")
            lines[agent].append("pt.wikipedia Tablet_Page 99 tablet 2 A2")
            rng.shuffle(lines[agent])
            name = dump_filename(d, agent)
            with bz2.open(os.path.join(raw, name), "wt", encoding="utf-8") as f:
                f.write("\n".join(lines[agent]) + "\n")
            nxt = dt.datetime(d.year, d.month, d.day, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=1)
            lm = (email.utils.format_datetime(nxt, usegmt=True) if regime == "old"
                  else "Sat, 27 Sep 2025 15:00:00 GMT")
            manifest.append({"data_date": d.isoformat(), "agent": agent, "file": name, "url": "fake",
                             "last_modified": lm, "bytes": os.path.getsize(os.path.join(raw, name)),
                             "sha256": "", "downloaded_at": "2026-11-28T00:00:00Z", "status": "new"})

    with open(os.path.join(raw, "manifest.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)
    with open(os.path.join(args.out, "truth.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(truth[0]))
        w.writeheader()
        w.writerows(truth)
    print(f"{len(pages)} city pages, {len(dates)} days -> {args.out}")


if __name__ == "__main__":
    main()
