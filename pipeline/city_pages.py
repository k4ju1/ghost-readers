"""Build the list of city, landmark, neighborhood and transit pages from Wikidata.

Output: data/city_pages.csv with one row per (wiki, title):
  qid, type, label_en, wiki, title, country_qid, lat, lon, population, sitelinks

Types (change with --types), matching the proposal's "cities, neighborhoods,
landmarks, transit":
  city          instance of (a subclass of) city, Q515, population >= --min-pop
  landmark      instance of tourist attraction, museum, monument, park, castle,
                palace, cathedral, tower, skyscraper, bridge, square, stadium,
                zoo, amusement park, mosque, temple or archaeological site,
                with >= --min-sitelinks language versions (default 20; keeps
                well-known places, drops the long tail)
  neighborhood  instance of neighbourhood, quarter, suburb, borough, municipal
                arrondissement, London borough or borough of New York City,
                with >= --min-sitelinks-small language versions (default 10)
  transit       instance of metro station, railway station, airport or
                international airport, with >= --min-sitelinks versions
The first version (Nov 28) used only Q570116 for landmarks, which gave 34 pages.
A place that matches two types keeps the first one listed in --types.

Country names (English) are fetched afterwards from the Wikidata API into
data/country_labels.csv.

One SPARQL query per (type, wiki) keeps each query small enough for the
public Wikidata Query Service (60 s limit). Titles come back with spaces;
we store them with underscores, the way the pageview dumps write them.

The pageview dumps are joined on page_id, not title (titles change and
many dump rows have '-' as title). parse_dumps.py looks up each title's
page_id in the dump itself, so this list only needs titles.

Usage (from the repository root):
  python -m pipeline.city_pages                       # default wikis and types
  python -m pipeline.city_pages --wikis en,pt --types city --min-pop 500000
  python -m pipeline.city_pages --dry-run             # print the queries only

Only the Python standard library is used. Run on Kevin's laptop on Nov 28,
2026 (cities and the first landmark query); check the row counts it prints.
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from pipeline.common import USER_AGENT, WDQS_URL

DEFAULT_WIKIS = "en,pt,es,fr,de,it,ja,zh,ru"

CLASS_PATTERNS = {
    "city": "?item wdt:P31/wdt:P279* wd:Q515 ; wdt:P1082 ?population . "
            "FILTER(?population >= {min_pop})",
    # Split into four queries: all 19 classes at once took about 55 s for
    # en.wikipedia on Nov 28, close to the endpoint's 60 s limit.
    "landmark": [f"VALUES ?cls {{ {group} }} ?item wdt:P31 ?cls ; wikibase:sitelinks ?sitelinks . "
                 "FILTER(?sitelinks >= {min_sitelinks})"
                 for group in ("wd:Q570116 wd:Q33506 wd:Q207694 wd:Q4989906 wd:Q839954",
                               "wd:Q22698 wd:Q174782 wd:Q43501 wd:Q194195",
                               "wd:Q23413 wd:Q16560 wd:Q2977 wd:Q32815 wd:Q44539",
                               "wd:Q12518 wd:Q1440300 wd:Q11303 wd:Q12280 wd:Q483110")],
    "neighborhood": "VALUES ?cls { wd:Q123705 wd:Q2983893 wd:Q188509 wd:Q5195043 "
                    "wd:Q702842 wd:Q211690 wd:Q408804 } "
                    "?item wdt:P31 ?cls ; wikibase:sitelinks ?sitelinks . "
                    "FILTER(?sitelinks >= {min_sitelinks_small})",
    # Stations and airports with >= 10 language versions gave 10,304 en pages
    # (mostly railway stations) in about 55 s, so transit uses the landmark
    # threshold and three smaller queries.
    "transit": [f"VALUES ?cls {{ {group} }} ?item wdt:P31 ?cls ; wikibase:sitelinks ?sitelinks . "
                "FILTER(?sitelinks >= {min_sitelinks})"
                for group in ("wd:Q928830", "wd:Q55488", "wd:Q1248784 wd:Q644371")],
}
WIKIDATA_API = "https://www.wikidata.org/w/api.php"

# One row per item: cities often have many population, coordinate or country
# statements, and without GROUP BY the rows multiply until the public
# endpoint times out mid-response (seen for es.wikipedia on Nov 28, 2026).
QUERY = """
SELECT ?item ?title (MAX(?population) AS ?pop) (SAMPLE(?coord) AS ?c)
       (SAMPLE(?country) AS ?cty) (MAX(?sitelinks) AS ?sl) WHERE {{
  {pattern}
  ?article schema:about ?item ;
           schema:isPartOf <https://{wiki}.wikipedia.org/> ;
           schema:name ?title .
  OPTIONAL {{ ?item wdt:P17 ?country . }}
  OPTIONAL {{ ?item wdt:P625 ?coord . }}
  OPTIONAL {{ ?item wdt:P1082 ?population . }}
  OPTIONAL {{ ?item wikibase:sitelinks ?sitelinks . }}
}}
GROUP BY ?item ?title
"""

FIELDS = ["qid", "type", "label_en", "wiki", "title", "country_qid",
          "lat", "lon", "population", "sitelinks"]


def build_queries(kind, wiki, min_pop, min_sitelinks, min_sitelinks_small=10):
    """One or more SPARQL queries for a (type, wiki)."""
    pats = CLASS_PATTERNS[kind]
    pats = pats if isinstance(pats, list) else [pats]
    out = []
    for pat in pats:
        pattern = (pat.replace("{ wd:", "{{ wd:").replace(" } ", " }} ")
                   .format(min_pop=min_pop, min_sitelinks=min_sitelinks,
                           min_sitelinks_small=min_sitelinks_small))
        out.append(QUERY.format(pattern=pattern, wiki=wiki))
    return out


def run_query(query, retries=4):
    url = WDQS_URL + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            wait = 20 * attempt
            print(f"  query failed ({str(e)[:120]}); retry {attempt}/{retries} in {wait} s", flush=True)
            time.sleep(wait)
    raise RuntimeError("Wikidata query kept failing; try a smaller --wikis or higher --min-pop")


def _val(binding, key):
    return binding.get(key, {}).get("value", "")


def rows_from_sparql_json(data, kind, wiki):
    """Turn a SPARQL JSON response into output rows (one per item)."""
    rows = {}
    for b in data["results"]["bindings"]:
        qid = _val(b, "item").rsplit("/", 1)[-1]
        title = _val(b, "title").replace(" ", "_")
        if not qid or not title:
            continue
        lat = lon = ""
        coord = _val(b, "c")  # "Point(lon lat)"
        if coord.startswith("Point("):
            lon, lat = coord[6:-1].split(" ")[:2]
        pop = _val(b, "pop")
        prev = rows.get(qid)
        # Items with several population or coordinate statements come back
        # several times; keep the largest population.
        if prev and prev["population"] and pop and float(prev["population"]) >= float(pop):
            continue
        rows[qid] = {"qid": qid, "type": kind, "label_en": "",
                     "wiki": f"{wiki}.wikipedia", "title": title,
                     "country_qid": _val(b, "cty").rsplit("/", 1)[-1],
                     "lat": lat, "lon": lon, "population": pop,
                     "sitelinks": _val(b, "sl")}
    return list(rows.values())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wikis", default=DEFAULT_WIKIS)
    ap.add_argument("--types", default="city,landmark,neighborhood,transit")
    ap.add_argument("--min-pop", type=int, default=100_000)
    ap.add_argument("--min-sitelinks", type=int, default=20, help="landmarks")
    ap.add_argument("--min-sitelinks-small", type=int, default=10, help="neighborhoods, transit")
    ap.add_argument("--out", default="data/city_pages.csv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    out_rows, failed = [], []
    for kind in args.types.split(","):
        for wiki in args.wikis.split(","):
            qs = build_queries(kind, wiki, args.min_pop, args.min_sitelinks, args.min_sitelinks_small)
            if args.dry_run:
                for q in qs:
                    print(f"# {kind} / {wiki}{q}")
                continue
            print(f"{kind:12s} {wiki}.wikipedia ...", end=" ", flush=True)
            rows = {}
            for i, q in enumerate(qs, 1):
                try:
                    for r in rows_from_sparql_json(run_query(q), kind, wiki):
                        rows.setdefault(r["qid"], r)
                except RuntimeError as e:
                    print(f"part {i}/{len(qs)} SKIPPED ({e})", end=" ")
                    failed.append(f"{kind}/{wiki}" + (f" part {i}" if len(qs) > 1 else ""))
                time.sleep(1)
            rows = list(rows.values())
            print(f"{len(rows):,} pages")
            out_rows.extend(rows)
            save(out_rows, args.out)  # keep what we have if a later query fails
            time.sleep(2)  # be polite to the public endpoint
    if args.dry_run:
        return 0
    n = save(out_rows, args.out)
    print(f"saved {n:,} pages to {args.out}")
    try:
        labels_path = os.path.join(os.path.dirname(args.out) or ".", "country_labels.csv")
        k = save_country_labels(sorted({r["country_qid"] for r in out_rows if r["country_qid"]}),
                                labels_path)
        print(f"saved {k} country names to {labels_path}")
    except Exception as e:  # noqa: BLE001
        print(f"country names not fetched ({str(e)[:120]}); the page list is complete")
    if failed:
        print("FAILED (rerun later with only these): " + ", ".join(failed))
        return 2
    return 0


def save_country_labels(qids, path):
    """English labels for country items, 50 per Wikidata API request."""
    rows = []
    for i in range(0, len(qids), 50):
        q = urllib.parse.urlencode({"action": "wbgetentities", "format": "json",
                                    "props": "labels", "languages": "en",
                                    "ids": "|".join(qids[i:i + 50])})
        req = urllib.request.Request(WIKIDATA_API + "?" + q, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            ents = json.load(r)["entities"]
        rows += [(k, v.get("labels", {}).get("en", {}).get("value", "")) for k, v in ents.items()]
        time.sleep(1)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["country_qid", "country"])
        w.writerows(sorted(rows))
    return len(rows)


def save(out_rows, path):
    """Write unique (wiki, title) rows; a place that is both a city and a
    landmark keeps the first type listed."""
    seen, unique = set(), []
    for r in out_rows:
        key = (r["wiki"], r["title"])
        if key not in seen:
            seen.add(key)
            unique.append(r)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(unique)
    return len(unique)


if __name__ == "__main__":
    sys.exit(main())
