"""Parse daily pageview dumps with Spark and keep only the city pages.

Input : raw/pageviews-YYYYMMDD-{user,automated}.bz2 (from fetch_dumps.py),
        or the same files already decompressed (.txt; see parse_daywise.sh)
        data/city_pages.csv                       (from city_pages.py)
        raw/manifest.csv                          (optional; adds snapshot dates)
Output: data/parquet/pageviews/agent=.../date=.../   one row per dump line kept
        data/parquet/quarantine/agent=.../date=.../  lines that failed the checks
        data/parquet/id_map/                         listed title -> page_id
        results/format_report.csv                    one row per input file

Line format, as seen in the real file for 2025-05-25 (54,008,184 lines):
    wiki title page_id access daily_total hourly
Every line had 6 fields. 10.4% of lines had the literal string "null" as
page_id; parser v1 quarantined them, which dropped views of real articles.
Parser v2 (this file) treats "null" as a missing page_id and matches those
lines on title. Lines with 5 fields (no page_id at all) are still accepted.
Hourly counts are letters A-X for hours 0-23 followed by the count ("A3C1X12").

Format checks, done on every line before anything is kept:
  field_count    not 5 or 6 fields (e.g. a title with a space)
  unknown_access access not desktop / mobile-web / mobile-app
  bad_total      daily_total is not a whole number
  bad_hourly     hourly field does not match ([A-X][0-9]+)+
  bad_page_id    page_id present, not "null", and not a number
Lines that fail go to quarantine, never silently dropped. The format report
counts every kind of line per file (including null page_ids, '-' titles and
each access value), so a jump in any column means the format changed.
Lines whose hourly counts do not add up to daily_total are flagged, not dropped.

Joining to city pages: titles change (redirects, moves) and many dump lines
have '-' as title, so we look up each listed title's page_id once and then keep
every line with that page_id. Lines without a page_id are matched on title.
The title -> page_id map is saved and reused by later runs (--rebuild-idmap
to redo it), so day-by-day runs all use the same map. If a listed title shows
up with several page_ids, only the one under which the title itself got the
most views is kept (see build_id_map).

One pass: every input file is read exactly once. The format report is
collected during that pass (Spark Observation), and kept and quarantined
lines are written together, then split.

Usage (from the repository root):
  python -m pipeline.parse_dumps --dates 2025-03-14:2025-03-27
  python -m pipeline.parse_dumps --dates 2025-03-21 --raw-dir /tmp/text --suffix .txt
On a machine with few cores, decompress with lbzip2 first: pipeline/parse_daywise.sh.
"""
import argparse
import os
import shutil
import sys

import pandas as pd
from pyspark.sql import Observation, Window
from pyspark.sql import functions as F

from pipeline.common import (ACCESS_VALUES, AGENTS, PARSER_VERSION,
                             dump_filename, parse_dates_arg)
from pipeline.spark_utils import get_spark

HOURLY_RE = r"^([A-X][0-9]+)+$"

# Decode "A3C1X12" into a 24-element array without a Python UDF.
HOURLY_ARRAY_SQL = """
transform(sequence(0, 23), h -> aggregate(
  transform(regexp_extract_all(hourly_raw, '([A-X][0-9]+)', 1),
            p -> named_struct('h', ascii(substr(p, 1, 1)) - 65,
                              'c', cast(substr(p, 2) as int))),
  0, (acc, x) -> acc + if(x.h = h, x.c, 0)))
"""

REPORT_COLS = ["lines", "fields_6", "fields_5", "null_page_id", "dash_title_lines",
               "access_desktop", "access_mobile_web", "access_mobile_app",
               "bad_field_count", "bad_access", "bad_total", "bad_hourly",
               "bad_page_id", "views_ok"]


def parse_lines(df):
    """Raw text lines (+ file, date, agent) -> typed columns and a 'reason' column."""
    access_list = ", ".join(f"'{a}'" for a in ACCESS_VALUES)
    f = F.split("value", " ")
    n = F.size(f)
    third = f.getItem(2)
    df = (df
          .withColumn("n_fields", n)
          .withColumn("wiki", f.getItem(0))
          .withColumn("title", f.getItem(1))
          .withColumn("null_page_id", (n == 6) & (third == "null"))
          .withColumn("page_id_raw", F.when((n == 6) & (third != "null"), third))
          .withColumn("access", F.when(n == 6, f.getItem(3)).when(n == 5, third))
          .withColumn("total_raw", F.when(n == 6, f.getItem(4)).when(n == 5, f.getItem(3)))
          .withColumn("hourly_raw", F.when(n.isin(5, 6), F.element_at(f, -1))))
    df = (df
          .withColumn("page_id", F.col("page_id_raw").cast("long"))
          .withColumn("total", F.col("total_raw").cast("long")))
    reason = (F.when(~F.col("n_fields").isin(5, 6), "field_count")
              .when(F.expr(f"access NOT IN ({access_list})"), "unknown_access")
              .when(F.col("total").isNull() | (F.col("total") < 0), "bad_total")
              .when(~F.col("hourly_raw").rlike(HOURLY_RE), "bad_hourly")
              .when(F.col("page_id_raw").isNotNull() & F.col("page_id").isNull(), "bad_page_id"))
    return df.withColumn("reason", reason)


def read_files(spark, paths):
    """Read dump files; 'file' is the canonical dump name whatever the suffix."""
    df = spark.read.text(paths).withColumn("_path", F.input_file_name())
    date_s = F.regexp_extract("_path", r"pageviews-(\d{8})-", 1)
    agent = F.regexp_extract("_path", r"pageviews-\d{8}-([a-z]+)", 1)
    return (df
            .withColumn("date", F.to_date(date_s, "yyyyMMdd"))
            .withColumn("agent", agent)
            .withColumn("file", F.concat(F.lit("pageviews-"), date_s, F.lit("-"), agent, F.lit(".bz2")))
            .drop("_path"))


def load_pages(spark, path):
    pages = spark.read.option("header", True).csv(path)
    return (pages
            .select("qid", "type", "wiki", F.regexp_replace("title", " ", "_").alias("title"))
            .dropDuplicates(["wiki", "title"]))


def build_id_map(spark, idmap_paths, pages):
    """(wiki, page_id) -> qid, type, using the titles in the page list.

    A listed title can appear with more than one page_id, for three reasons:
    - Bad pairings. On 2025-03-14, lines titled "Ahuachapán" carried the
      page_id of "Mukbang" (40 views) as well as the town's own page_id (33
      views); in the first run this put 36,000-104,000 Mukbang views a day
      (on 8 of 14 days) on a town of 127,000 people. Found by the manual check on Nov 28, 2026.
    - Renamed pages. The list holds today's titles. en "Klagenfurt" was in 2025
      a redirect to "Klagenfurt_am_Wörthersee", so its views sit under that
      page's id, where "Klagenfurt" is only 44% of the views; a second id, the
      redirect page itself, has 2 views.
    - New page ids. es "Ámsterdam" appears under two ids with about 700 and
      1,000 views on three sample days, each id carrying almost only that title.

    Rule (parser v4, Nov 29). share = the title's views under a page_id divided
    by all views under that page_id. A title keeps every page_id where its share
    is at least 50%. It also keeps the page_id under which it has the most views,
    if its share there is at least 1%, or at least 0.1% when no page_id reaches
    50% (renamed pages whose old title gets little traffic, e.g. en
    "Hamm,_Westphalia": 2 of 300 views). If two listed titles claim the same
    page_id, the one with the higher share gets it. v3 kept only the page_id
    with the most views, which picked Mukbang's id when built from one day; the
    bad pairing has a share of about 0.01%.
    """
    lines = parse_lines(read_files(spark, idmap_paths)).where(
        F.col("reason").isNull() & F.col("page_id").isNotNull())
    by_title = lines.groupBy("wiki", "page_id", "title").agg(F.sum("total").alias("v"))
    id_total = by_title.groupBy("wiki", "page_id").agg(F.sum("v").alias("id_total"))
    cand = (by_title.join(F.broadcast(pages), ["wiki", "title"])
            .join(id_total, ["wiki", "page_id"])
            .withColumn("share", F.col("v") / F.col("id_total")))
    wt = Window.partitionBy("wiki", "title")
    wb = wt.orderBy(F.desc("v"), "page_id")
    keep = (cand.withColumn("rk", F.row_number().over(wb))
            .withColumn("has_main", F.max((F.col("share") >= 0.5).cast("int")).over(wt))
            .where((F.col("share") >= 0.5)
                   | ((F.col("rk") == 1) & (F.col("share") >= F.when(F.col("has_main") == 1, 0.01)
                                            .otherwise(0.001)))))
    w2 = Window.partitionBy("wiki", "page_id").orderBy(F.desc("share"), F.desc("v"), "title")
    return (keep.withColumn("rk2", F.row_number().over(w2)).where(F.col("rk2") == 1)
            .select("wiki", "page_id", "qid", "type"))


def report_exprs(files):
    """Per-file counters, computed during the single pass (Spark Observation)."""
    r = F.col("reason")
    acc = F.col("access")
    exprs = []
    for i, name in enumerate(files):
        c = F.col("file") == name
        defs = {
            "lines": F.lit(True),
            "fields_6": F.col("n_fields") == 6,
            "fields_5": F.col("n_fields") == 5,
            "null_page_id": F.col("null_page_id"),
            "dash_title_lines": F.col("title") == "-",
            "access_desktop": acc == "desktop",
            "access_mobile_web": acc == "mobile-web",
            "access_mobile_app": acc == "mobile-app",
            "bad_field_count": r == "field_count",
            "bad_access": r == "unknown_access",
            "bad_total": r == "bad_total",
            "bad_hourly": r == "bad_hourly",
            "bad_page_id": r == "bad_page_id",
        }
        for k, cond in defs.items():
            exprs.append(F.sum(F.when(c & cond, 1).otherwise(0)).alias(f"f{i}__{k}"))
        exprs.append(F.sum(F.when(c & r.isNull(), F.col("total")).otherwise(0)).alias(f"f{i}__views_ok"))
    return exprs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dates", required=True)
    ap.add_argument("--agents", default=",".join(AGENTS))
    ap.add_argument("--raw-dir", default="raw")
    ap.add_argument("--suffix", default=".bz2", help=".bz2 (default) or .txt for decompressed files")
    ap.add_argument("--manifest", default=None, help="default: <raw-dir>/manifest.csv")
    ap.add_argument("--pages", default="data/city_pages.csv")
    ap.add_argument("--out", default="data/parquet")
    ap.add_argument("--reports", default="results")
    ap.add_argument("--idmap-dates", default=None,
                    help="dates whose user files are used to look up page_ids (default: first date)")
    ap.add_argument("--rebuild-idmap", action="store_true")
    args = ap.parse_args(argv)

    dates = parse_dates_arg(args.dates)
    agents = args.agents.split(",")
    paths, missing = [], []
    for d in dates:
        for a in agents:
            p = os.path.join(args.raw_dir, dump_filename(d, a).replace(".bz2", args.suffix))
            (paths if os.path.exists(p) else missing).append(p)
    if missing:
        print(f"WARNING: {len(missing)} files missing, e.g. {missing[0]}")
    if not paths:
        sys.exit("No dump files found. Run pipeline.fetch_dumps first.")
    files = [dump_filename(d, a) for d in dates for a in agents
             if os.path.join(args.raw_dir, dump_filename(d, a).replace(".bz2", args.suffix)) in paths]

    spark = get_spark("parse_dumps")
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")
    pages = load_pages(spark, args.pages)

    # 1. Title -> page_id map: built once, saved, reused by later runs.
    idmap_path = os.path.join(args.out, "id_map")
    if os.path.exists(idmap_path) and not args.rebuild_idmap:
        id_map = spark.read.parquet(idmap_path)
        print(f"using saved page_id map {idmap_path}")
    else:
        idmap_dates = parse_dates_arg(args.idmap_dates) if args.idmap_dates else [dates[0]]
        idmap_paths = [p for p in (os.path.join(args.raw_dir, dump_filename(d, "user")
                                                .replace(".bz2", args.suffix)) for d in idmap_dates)
                       if os.path.exists(p)] or paths[:1]
        build_id_map(spark, idmap_paths, pages).write.mode("overwrite").parquet(idmap_path)
        id_map = spark.read.parquet(idmap_path)
        print(f"{pages.count():,} listed pages -> {id_map.count():,} page_ids found in "
              f"{len(idmap_paths)} file(s)")
    id_map = id_map.select("wiki", "page_id", F.col("qid").alias("qid_id"), F.col("type").alias("type_id"))
    pages_t = pages.select("wiki", "title", F.col("qid").alias("qid_t"), F.col("type").alias("type_t"))

    # 2. One pass over every file: parse, count (observation), match, write.
    obs = Observation("format_report")
    parsed = parse_lines(read_files(spark, paths)).observe(obs, *report_exprs(files))
    j = (parsed
         .join(F.broadcast(id_map), ["wiki", "page_id"], "left")
         .join(F.broadcast(pages_t), ["wiki", "title"], "left"))
    ok = F.col("reason").isNull()
    by_id = ok & F.col("qid_id").isNotNull()
    by_title = ok & F.col("page_id").isNull() & F.col("qid_t").isNotNull()
    out = (j.where(~ok | by_id | by_title)
           .withColumn("kind", F.when(ok, "city").otherwise("quarantine"))
           .withColumn("qid", F.coalesce("qid_id", "qid_t"))
           .withColumn("type", F.coalesce("type_id", "type_t"))
           .withColumn("hourly", F.when(ok, F.expr(HOURLY_ARRAY_SQL)))
           .withColumn("hourly_sum_mismatch",
                       F.when(ok, F.aggregate("hourly", F.lit(0).cast("long"),
                                              lambda acc, x: acc + x) != F.col("total")))
           .withColumn("line", F.when(~ok, F.substring("value", 1, 300)))
           .withColumn("parser_version", F.lit(PARSER_VERSION))
           .select("kind", "qid", "type", "wiki", "page_id", "title", "access", "total",
                   "hourly", "hourly_sum_mismatch", "reason", "line", "parser_version",
                   "file", "agent", "date"))
    tmp = os.path.join(args.out, "_parsed_tmp")
    out.write.mode("overwrite").partitionBy("kind").parquet(tmp)
    metrics = obs.get

    # 3. Split the (small) result into city lines and quarantine; add snapshot dates.
    manifest_path = args.manifest or os.path.join(args.raw_dir, "manifest.csv")
    kept = spark.read.parquet(os.path.join(tmp, "kind=city")) if os.path.exists(
        os.path.join(tmp, "kind=city")) else None
    if kept is not None:
        if os.path.exists(manifest_path):
            man = (spark.read.option("header", True).csv(manifest_path)
                   .where(F.col("status").isin("new", "CHANGED"))
                   .select(F.to_date("data_date").alias("date"), "agent",
                           F.col("last_modified").alias("snapshot_last_modified"),
                           F.col("downloaded_at").alias("snapshot_downloaded_at"))
                   .dropDuplicates(["date", "agent"]))
            kept = kept.join(F.broadcast(man), ["date", "agent"], "left")
        else:
            print(f"WARNING: no {manifest_path}; snapshot dates will be empty")
            kept = (kept.withColumn("snapshot_last_modified", F.lit(None).cast("string"))
                    .withColumn("snapshot_downloaded_at", F.lit(None).cast("string")))
        (kept.drop("reason", "line")
         .repartition("agent", "date")
         .write.mode("overwrite").partitionBy("agent", "date")
         .parquet(os.path.join(args.out, "pageviews")))
    if os.path.exists(os.path.join(tmp, "kind=quarantine")):
        (spark.read.parquet(os.path.join(tmp, "kind=quarantine"))
         .select("file", "reason", "line", "agent", "date")
         .write.mode("overwrite").partitionBy("agent", "date")
         .parquet(os.path.join(args.out, "quarantine")))

    # 4. Format report: one row per file, merged with earlier runs.
    rows = []
    for i, name in enumerate(files):
        row = {"file": name, "date": name[10:14] + "-" + name[14:16] + "-" + name[16:18],
               "agent": name.split("-")[2].split(".")[0], "parser_version": PARSER_VERSION}
        row.update({k: metrics.get(f"f{i}__{k}") for k in REPORT_COLS})
        rows.append(row)
    rep = pd.DataFrame(rows)
    os.makedirs(args.reports, exist_ok=True)
    rep_path = os.path.join(args.reports, "format_report.csv")
    if os.path.exists(rep_path):
        old = pd.read_csv(rep_path)
        old = old[~old["file"].isin(rep["file"])]
        rep = pd.concat([old, rep], ignore_index=True)
    rep = rep.sort_values(["date", "agent"])
    rep.to_csv(rep_path, index=False)
    print(rep.tail(len(rows)).to_string(index=False))
    print(f"saved {rep_path}")

    shutil.rmtree(tmp, ignore_errors=True)
    if kept is not None:
        summary = (spark.read.parquet(os.path.join(args.out, "pageviews"))
                   .where(F.col("date").isin([d.isoformat() for d in dates]))
                   .groupBy("agent").agg(
                       F.count(F.lit(1)).alias("lines"), F.sum("total").alias("views"),
                       F.countDistinct("qid", "wiki").alias("pages"),
                       F.sum(F.col("hourly_sum_mismatch").cast("int")).alias("hourly_mismatch")))
        summary.show()
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
