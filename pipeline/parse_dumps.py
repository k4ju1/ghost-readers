"""Parse daily pageview dumps with Spark and keep only the city pages.

Input : raw/pageviews-YYYYMMDD-{user,automated}.bz2 (from fetch_dumps.py)
        data/city_pages.csv                       (from city_pages.py)
        raw/manifest.csv                          (optional; adds snapshot dates)
Output: data/parquet/pageviews/agent=.../date=.../   one row per dump line kept
        data/parquet/quarantine/                   lines that failed the checks
        results/format_report.csv                  one row per input file

Line format (validated against the API on 2025-05-25, 10 of 10 pages equal):
    wiki title page_id access daily_total hourly
Some lines have no page_id (5 fields). Hourly counts are letters A-X for
hours 0-23 followed by the count, e.g. "A3C1X12".

Format checks, done on every line before anything is kept:
  field_count   not 5 or 6 fields (e.g. a title with a space)
  unknown_access access not desktop / mobile-web / mobile-app
  bad_total     daily_total is not a whole number
  bad_hourly    hourly field does not match ([A-X][0-9]+)+
  bad_page_id   page_id present but not a number
Lines that fail go to quarantine, never silently dropped, and the report
counts them per file. A jump in any column means the format changed.
We also flag (but keep) lines whose hourly counts do not add up to daily_total.

Joining to city pages: titles change (redirects, moves) and many dump lines
have '-' as title, so we look up each listed title's page_id once (from the
--idmap-dates files) and then keep every line with that page_id. Lines with no
page_id are matched on title.

Usage (from the repository root):
  python -m pipeline.parse_dumps --dates 2025-03-14:2025-03-27
  python -m pipeline.parse_dumps --dates 2025-03-14:2025-03-27 --skip-report
"""
import argparse
import os
import sys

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


def parse_lines(df):
    """Raw text lines (+ file column) -> typed columns and a 'reason' column."""
    access_list = ", ".join(f"'{a}'" for a in ACCESS_VALUES)
    f = F.split("value", " ")
    n = F.size(f)
    df = (df
          .withColumn("n_fields", n)
          .withColumn("wiki", f.getItem(0))
          .withColumn("title", f.getItem(1))
          .withColumn("page_id_raw", F.when(n == 6, f.getItem(2)))
          .withColumn("access", F.when(n == 6, f.getItem(3)).when(n == 5, f.getItem(2)))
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


def add_file_info(df):
    name = F.regexp_extract("file", r"pageviews-(\d{8})-(\w+)\.bz2$", 0)
    return (df
            .withColumn("date", F.to_date(F.regexp_extract("file", r"pageviews-(\d{8})-", 1), "yyyyMMdd"))
            .withColumn("agent", F.regexp_extract("file", r"pageviews-\d{8}-(\w+)\.bz2$", 1))
            .withColumn("file", name))


def read_files(spark, paths):
    df = spark.read.text(paths).withColumn("file", F.input_file_name())
    return add_file_info(df)


def load_pages(spark, path):
    pages = spark.read.option("header", True).csv(path)
    return (pages
            .select("qid", "type", "wiki", F.regexp_replace("title", " ", "_").alias("title"))
            .dropDuplicates(["wiki", "title"]))


def build_id_map(spark, idmap_paths, pages):
    """(wiki, page_id) -> qid, type, using the titles in the page list."""
    lines = parse_lines(read_files(spark, idmap_paths)).where(
        F.col("reason").isNull() & F.col("page_id").isNotNull())
    return (lines.join(F.broadcast(pages), ["wiki", "title"])
            .select("wiki", "page_id", "qid", "type")
            .dropDuplicates(["wiki", "page_id"]))


def format_report(parsed):
    r = F.col("reason")
    return (parsed.groupBy("file", "date", "agent").agg(
        F.count(F.lit(1)).alias("lines"),
        F.sum((F.col("n_fields") == 6).cast("int")).alias("fields_6"),
        F.sum((F.col("n_fields") == 5).cast("int")).alias("fields_5"),
        F.sum((r == "field_count").cast("int")).alias("bad_field_count"),
        F.sum((r == "unknown_access").cast("int")).alias("bad_access"),
        F.sum((r == "bad_total").cast("int")).alias("bad_total"),
        F.sum((r == "bad_hourly").cast("int")).alias("bad_hourly"),
        F.sum((r == "bad_page_id").cast("int")).alias("bad_page_id"),
        F.sum((F.col("title") == "-").cast("int")).alias("dash_title_lines"),
        F.sum(F.when(r.isNull(), F.col("total"))).alias("views_ok"),
        F.concat_ws("|", F.array_sort(F.collect_set("access"))).alias("access_values_seen"),
    ).orderBy("date", "agent"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dates", required=True)
    ap.add_argument("--agents", default=",".join(AGENTS))
    ap.add_argument("--raw-dir", default="raw")
    ap.add_argument("--pages", default="data/city_pages.csv")
    ap.add_argument("--out", default="data/parquet")
    ap.add_argument("--reports", default="results")
    ap.add_argument("--idmap-dates", default=None,
                    help="dates used to look up page_ids (default: first date)")
    ap.add_argument("--skip-report", action="store_true",
                    help="skip the format report (saves one pass over the files)")
    args = ap.parse_args(argv)

    dates = parse_dates_arg(args.dates)
    agents = args.agents.split(",")
    paths, missing = [], []
    for d in dates:
        for a in agents:
            p = os.path.join(args.raw_dir, dump_filename(d, a))
            (paths if os.path.exists(p) else missing).append(p)
    if missing:
        print(f"WARNING: {len(missing)} files missing, e.g. {missing[0]}")
    if not paths:
        sys.exit("No dump files found. Run pipeline.fetch_dumps first.")

    spark = get_spark("parse_dumps")
    pages = load_pages(spark, args.pages)
    idmap_dates = parse_dates_arg(args.idmap_dates) if args.idmap_dates else [dates[0]]
    idmap_paths = [p for p in paths
                   if any(dump_filename(d, "user") in p for d in idmap_dates)] or paths[:1]
    id_map = build_id_map(spark, idmap_paths, pages).cache()
    n_ids = id_map.count()
    print(f"{pages.count():,} listed pages -> {n_ids:,} page_ids found in "
          f"{len(idmap_paths)} file(s)")

    parsed = parse_lines(read_files(spark, paths))
    good = parsed.where(F.col("reason").isNull())

    by_id = good.where(F.col("page_id").isNotNull()).join(
        F.broadcast(id_map), ["wiki", "page_id"])
    by_title = good.where(F.col("page_id").isNull()).join(
        F.broadcast(pages), ["wiki", "title"])
    kept = by_id.unionByName(by_title)

    kept = (kept
            .withColumn("hourly", F.expr(HOURLY_ARRAY_SQL))
            .withColumn("hourly_sum_mismatch",
                        F.aggregate("hourly", F.lit(0).cast("long"),
                                    lambda acc, x: acc + x) != F.col("total"))
            .withColumn("parser_version", F.lit(PARSER_VERSION)))

    manifest_path = os.path.join(args.raw_dir, "manifest.csv")
    if os.path.exists(manifest_path):
        man = (spark.read.option("header", True).csv(manifest_path)
               .where(F.col("status").isin("new", "CHANGED"))
               .select(F.to_date("data_date").alias("date"), "agent",
                       F.col("last_modified").alias("snapshot_last_modified"),
                       F.col("downloaded_at").alias("snapshot_downloaded_at"))
               .dropDuplicates(["date", "agent"]))  # keep one row per file
        kept = kept.join(F.broadcast(man), ["date", "agent"], "left")
    else:
        print("WARNING: no raw/manifest.csv; snapshot dates will be empty")
        kept = (kept.withColumn("snapshot_last_modified", F.lit(None).cast("string"))
                .withColumn("snapshot_downloaded_at", F.lit(None).cast("string")))

    out_cols = ["qid", "type", "wiki", "page_id", "title", "access", "total",
                "hourly", "hourly_sum_mismatch", "snapshot_last_modified",
                "snapshot_downloaded_at", "parser_version", "file", "agent", "date"]
    (kept.select(*out_cols)
     .repartition("agent", "date")
     .write.mode("overwrite").partitionBy("agent", "date")
     .parquet(os.path.join(args.out, "pageviews")))

    (parsed.where(F.col("reason").isNotNull())
     .select("file", "date", "agent", "reason", F.substring("value", 1, 300).alias("line"))
     .write.mode("overwrite").parquet(os.path.join(args.out, "quarantine")))

    os.makedirs(args.reports, exist_ok=True)
    if not args.skip_report:
        rep = format_report(parsed).toPandas()
        rep_path = os.path.join(args.reports, "format_report.csv")
        rep.to_csv(rep_path, index=False)
        print(rep.to_string(index=False))
        print(f"saved {rep_path}")

    kept_back = spark.read.parquet(os.path.join(args.out, "pageviews"))
    summary = kept_back.groupBy("agent").agg(
        F.count(F.lit(1)).alias("lines"), F.sum("total").alias("views"),
        F.countDistinct("qid", "wiki").alias("pages"),
        F.sum(F.col("hourly_sum_mismatch").cast("int")).alias("hourly_mismatch"))
    summary.show()
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
