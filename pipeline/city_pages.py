"""Build the list of city and landmark pages from Wikidata.

Output: data/city_pages.csv with one row per (wiki, title):
  qid, type, label_en, wiki, title, country_qid, lat, lon, population, sitelinks

Types (change with --types):
  city      instance of (a subclass of) city, Q515, population >= --min-pop
  landmark  instance of tourist attraction, Q570116, with >= --min-sitelinks
            language versions (keeps well-known places, drops the long tail)
  neighborhood  instance of neighborhood, Q123705, >= --min-sitelinks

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

Only the Python standard library is used. Not yet run against the live
service (our build machine could not reach it): check the row counts it
prints, and spot-check a few rows, the first time you run it.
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
    "landmark": "?item wdt:P31 wd:Q570116 ; wikibase:sitelinks ?sitelinks . "
                "FILTER(?sitelinks >= {min_sitelinks})",
    "neighborhood": "?item wdt:P31 wd:Q123705 ; wikibase:sitelinks ?sitelinks . "
                    "FILTER(?sitelinks >= {min_sitelinks})",
}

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


def build_query(kind, wiki, min_pop, min_sitelinks):
    pattern = CLASS_PATTERNS[kind].format(min_pop=min_pop, min_sitelinks=min_sitelinks)
    return QUERY.format(pattern=pattern, wiki=wiki)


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
    ap.add_argument("--types", default="city,landmark")
    ap.add_argument("--min-pop", type=int, default=100_000)
    ap.add_argument("--min-sitelinks", type=int, default=20)
    ap.add_argument("--out", default="data/city_pages.csv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    out_rows, failed = [], []
    for kind in args.types.split(","):
        for wiki in args.wikis.split(","):
            q = build_query(kind, wiki, args.min_pop, args.min_sitelinks)
            if args.dry_run:
                print(f"# {kind} / {wiki}{q}")
                continue
            print(f"{kind:12s} {wiki}.wikipedia ...", end=" ", flush=True)
            try:
                rows = rows_from_sparql_json(run_query(q), kind, wiki)
            except RuntimeError as e:
                print(f"SKIPPED ({e})")
                failed.append(f"{kind}/{wiki}")
                continue
            print(f"{len(rows):,} pages")
            out_rows.extend(rows)
            save(out_rows, args.out)  # keep what we have if a later query fails
            time.sleep(2)  # be polite to the public endpoint
    if args.dry_run:
        return 0
    n = save(out_rows, args.out)
    print(f"saved {n:,} pages to {args.out}")
    if failed:
        print("FAILED (rerun later with only these): " + ", ".join(failed))
        return 2
    return 0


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
