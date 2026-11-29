"""Repair data parsed with parser v1/v2: drop lines that came in through a wrong page_id.

Parser v1/v2 mapped every page_id a listed title appeared with. A few titles
appear with another article's page_id (e.g. "Ahuachapán" lines carrying the
page_id of "Mukbang"), which pulled that article's views into the city page.
Parser v3 keeps, for each listed title, only the page_id under which the title
itself got the most views. This script applies the same rule to Parquet that
was already written, so the dumps do not need to be parsed again:

  1. From the kept lines whose title equals the listed title, sum views per
     (wiki, qid, page_id) and keep the top page_id per (wiki, qid).
  2. Keep lines with that page_id, or with no page_id (matched on title).
  3. Rewrite data/parquet/pageviews and data/parquet/id_map; print what was dropped.

Usage (from the repository root):
  python -m pipeline.fix_id_map [--parquet data/parquet] [--pages data/city_pages.csv]
Then rerun build_features, train_detector, validate and flag_anomalies.
"""
import argparse
import os
import shutil
import sys

from pyspark.sql import Window
from pyspark.sql import functions as F

from pipeline.spark_utils import get_spark


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parquet", default="data/parquet")
    ap.add_argument("--pages", default="data/city_pages.csv")
    args = ap.parse_args(argv)

    spark = get_spark("fix_id_map")
    pv_path = os.path.join(args.parquet, "pageviews")
    lines = spark.read.parquet(pv_path)
    pages = (spark.read.option("header", True).csv(args.pages)
             .select("qid", "wiki", F.regexp_replace("title", " ", "_").alias("listed"))
             .dropDuplicates(["wiki", "qid"]))
    own = (lines.join(F.broadcast(pages), ["wiki", "qid"])
           .where((F.col("title") == F.col("listed")) & F.col("page_id").isNotNull())
           .groupBy("wiki", "qid", "page_id").agg(F.sum("total").alias("views")))
    w = Window.partitionBy("wiki", "qid").orderBy(F.desc("views"), "page_id")
    best = (own.withColumn("rk", F.row_number().over(w)).where("rk = 1")
            .select("wiki", "qid", "page_id", F.lit(True).alias("_keep")))
    j = lines.join(F.broadcast(best), ["wiki", "qid", "page_id"], "left")
    keep = F.col("_keep").isNotNull() | F.col("page_id").isNull()

    dropped = (j.where(~keep).groupBy("wiki", "qid")
               .agg(F.sum("total").alias("views_dropped"),
                    F.concat_ws(", ", F.slice(F.collect_set("title"), 1, 3)).alias("titles"))
               .orderBy(F.desc("views_dropped")))
    dropped.show(15, truncate=60)
    tot = j.agg(F.sum(F.when(keep, F.col("total"))).alias("kept"),
                F.sum(F.when(~keep, F.col("total"))).alias("dropped")).first()
    print(f"views kept {tot['kept']:,}, dropped {tot['dropped'] or 0:,}")

    # Write both outputs to new paths first; replace the old ones only at the end,
    # because every DataFrame above still reads the old files lazily.
    tmp = pv_path + "_fixed"
    (j.where(keep).drop("_keep").withColumn("parser_version", F.lit("pvc-v2+fix_id_map"))
     .repartition("agent", "date").write.mode("overwrite").partitionBy("agent", "date").parquet(tmp))
    idm = os.path.join(args.parquet, "id_map")
    types = (spark.read.option("header", True).csv(args.pages)
             .select("qid", "wiki", "type").dropDuplicates(["wiki", "qid"]))
    (best.drop("_keep").join(types, ["wiki", "qid"], "left")
     .write.mode("overwrite").parquet(idm + "_fixed"))
    for old_path, new_path in [(pv_path, tmp), (idm, idm + "_fixed")]:
        shutil.rmtree(old_path, ignore_errors=True)
        os.rename(new_path, old_path)
    print(f"rewrote {pv_path} and {idm}")
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
