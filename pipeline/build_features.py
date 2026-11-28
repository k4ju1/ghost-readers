"""Turn parsed dump lines into one row per page and day, with model features.

Input : data/parquet/pageviews   (from parse_dumps.py)
Output: data/parquet/page_day    one row per (qid, wiki, date)

The key design choice (README, "The model"):
Wikimedia's relabeling moves views between the `user` and `automated` files.
It should not change how many views a page got in total. So every feature is
computed from TOTAL traffic = user + automated, which means the features
mean the same thing before and after the relabel. Only the target,
share_auto = automated / total, depends on which filter wrote the labels.
pipeline/validate.py tests that assumption (invariance check).

Columns written:
  ids and counts : qid, type, wiki, date, regime, user_views, auto_views,
                   total, share_auto (target), snapshot dates
  hourly vectors : h_total (24 hourly counts of user+automated)
  context        : wiki_profile (average hourly shape of the wiki that day),
                   nbr_median_total (median daily total of the same page
                   over the 3 days before and after), qid_other_spike_median
                   (median spike ratio of the same place in other languages),
                   wiki_sync (share of the wiki's pages that peak in the same hour)
  features       : see FEATURES below (computed by add_shape_features)

Usage (from the repository root):
  python -m pipeline.build_features
"""
import argparse
import os
import sys

from pyspark.sql import Window
from pyspark.sql import functions as F

from pipeline.common import (NEW_LABEL_FIRST_DAY, NEW_LABEL_LAST_DAY,
                             OLD_LABEL_LAST_DAY)
from pipeline.spark_utils import get_spark

# Features used by the detector. All come from total = user + automated.
FEATURES = [
    "log_total",        # size of the page that day
    "hour_entropy",     # 1 = views spread evenly over 24 hours, 0 = all in one hour
    "max_hour_share",   # share of the day's views in the busiest hour
    "active_hours",     # hours with at least one view
    "roughness",        # mean hour-to-hour jump / mean hourly views (burstiness)
    "profile_corr",     # correlation with the wiki's average daily rhythm that day
    "desktop_share",    # share of views from desktop
    "app_share",        # share of views from the mobile app
    "spike_ratio",      # today's total / median of the 3 days before and after
    "cross_lang_ratio", # spike_ratio / same place's spike ratio in other languages
    "wiki_sync",        # share of the wiki's pages whose busiest hour is the same
    "dow",              # day of week, 1 = Sunday
]

ELEMENTWISE_SUM = ("aggregate(collect_list({c}), array_repeat(0L, 24), "
                   "(acc, x) -> zip_with(acc, x, (a, b) -> a + b))")


def regime_col(date_col="date"):
    d = F.col(date_col)
    return (F.when(d <= F.lit(OLD_LABEL_LAST_DAY.isoformat()).cast("date"), "old")
            .when(d.between(F.lit(NEW_LABEL_FIRST_DAY.isoformat()).cast("date"),
                            F.lit(NEW_LABEL_LAST_DAY.isoformat()).cast("date")), "new")
            .otherwise("other"))


def add_shape_features(df):
    """Features from h_total and context columns. Reused by the injection test."""
    t = "greatest(total, 1)"
    return (df
            .withColumn("log_total", F.log1p("total"))
            .withColumn("hour_entropy", F.expr(
                f"aggregate(h_total, 0D, (acc, x) -> acc + if(x > 0, -(x / {t}) * ln(x / {t}), 0D)) / ln(24)"))
            .withColumn("max_hour_share", F.expr(f"array_max(h_total) / {t}"))
            .withColumn("active_hours", F.expr("size(filter(h_total, x -> x > 0))"))
            .withColumn("roughness", F.expr(
                "aggregate(zip_with(slice(h_total, 2, 23), slice(h_total, 1, 23), (a, b) -> abs(a - b)), 0D, "
                f"(acc, x) -> acc + x) / 23 / greatest({t} / 24, 1e-9)"))
            .withColumn("profile_corr", F.expr("""
                aggregate(zip_with(h_total, wiki_profile, (a, b) -> named_struct('a', cast(a as double), 'b', b)),
                  named_struct('n', 0D, 'sa', 0D, 'sb', 0D, 'saa', 0D, 'sbb', 0D, 'sab', 0D),
                  (s, x) -> named_struct('n', s.n + 1, 'sa', s.sa + x.a, 'sb', s.sb + x.b,
                                         'saa', s.saa + x.a * x.a, 'sbb', s.sbb + x.b * x.b,
                                         'sab', s.sab + x.a * x.b),
                  s -> (s.n * s.sab - s.sa * s.sb) /
                       greatest(sqrt(greatest(s.n * s.saa - s.sa * s.sa, 0D)) *
                                sqrt(greatest(s.n * s.sbb - s.sb * s.sb, 0D)), 1e-9))"""))
            .withColumn("desktop_share", F.col("desktop_total") / F.greatest("total", F.lit(1)))
            .withColumn("app_share", F.col("app_total") / F.greatest("total", F.lit(1)))
            .withColumn("spike_ratio", F.when(F.col("nbr_median_total") > 0,
                                              F.col("total") / F.col("nbr_median_total"))
                        .otherwise(F.lit(1.0)))
            .withColumn("cross_lang_ratio", F.when(F.col("qid_other_spike_median") > 0,
                                                   F.col("spike_ratio") / F.col("qid_other_spike_median"))
                        .otherwise(F.lit(1.0)))
            .withColumn("dow", F.dayofweek("date").cast("double")))


def median_of_others(values_col, self_filter):
    """SQL: lower median of an array after removing the row's own entry."""
    arr = f"array_sort(transform(filter({values_col}, x -> {self_filter}), x -> x.v))"
    return F.expr(f"if(size({arr}) = 0, null, element_at({arr}, cast((size({arr}) + 1) / 2 as int)))")


def build(lines):
    # 1. One row per page, day, agent and access: add up lines (redirects, '-' titles).
    pa = (lines.groupBy("qid", "type", "wiki", "date", "agent", "access")
          .agg(F.sum("total").alias("views"),
               F.expr(ELEMENTWISE_SUM.format(c="hourly")).alias("h"),
               F.max("snapshot_last_modified").alias("snapshot_last_modified")))

    # 2. One row per page and day.
    pd_ = (pa.groupBy("qid", "type", "wiki", "date")
           .agg(F.sum(F.when(F.col("agent") == "user", F.col("views")).otherwise(0)).alias("user_views"),
                F.sum(F.when(F.col("agent") == "automated", F.col("views")).otherwise(0)).alias("auto_views"),
                F.sum(F.when(F.col("access") == "desktop", F.col("views")).otherwise(0)).alias("desktop_total"),
                F.sum(F.when(F.col("access") == "mobile-app", F.col("views")).otherwise(0)).alias("app_total"),
                F.expr(ELEMENTWISE_SUM.format(c="h")).alias("h_total"),
                F.max(F.when(F.col("agent") == "user", F.col("snapshot_last_modified"))).alias("snapshot_user"),
                F.max(F.when(F.col("agent") == "automated", F.col("snapshot_last_modified"))).alias("snapshot_automated"))
           .withColumn("total", F.col("user_views") + F.col("auto_views"))
           .withColumn("share_auto", F.col("auto_views") / F.greatest("total", F.lit(1)))
           .withColumn("regime", regime_col()))

    # 3. The wiki's average hourly shape that day (each page counts once).
    prof = (pd_.where(F.col("total") >= 20)
            .withColumn("p", F.expr("transform(h_total, x -> x / total)"))
            .groupBy("wiki", "date")
            .agg(F.expr("aggregate(collect_list(p), array_repeat(0D, 24), "
                        "(acc, x) -> zip_with(acc, x, (a, b) -> a + b))").alias("s"),
                 F.count(F.lit(1)).alias("n"))
            .select("wiki", "date", F.expr("transform(s, x -> x / n)").alias("wiki_profile")))
    pd_ = pd_.join(prof, ["wiki", "date"], "left").withColumn(
        "wiki_profile", F.coalesce("wiki_profile", F.expr("array_repeat(1D / 24, 24)")))

    # 4. Same page, nearby days: median total of the 3 days before and after.
    pd_ = pd_.withColumn("day", F.datediff("date", F.lit("2000-01-01")))
    w_page = Window.partitionBy("qid", "wiki").orderBy("day").rangeBetween(-3, 3)
    pd_ = (pd_.withColumn("_nb", F.collect_list(F.struct(F.col("day").alias("d"),
                                                         F.col("total").cast("double").alias("v"))).over(w_page))
           .withColumn("nbr_median_total", median_of_others("_nb", "x.d != day"))
           .drop("_nb"))
    pd_ = pd_.withColumn("_spike", F.when(F.col("nbr_median_total") > 0,
                                          F.col("total") / F.col("nbr_median_total")))

    # 5. Same place in other languages, same day.
    w_qid = Window.partitionBy("qid", "date")
    pd_ = (pd_.withColumn("_ol", F.collect_list(F.struct(F.col("wiki").alias("w"),
                                                         F.col("_spike").alias("v"))).over(w_qid))
           .withColumn("qid_other_spike_median",
                       median_of_others("_ol", "x.w != wiki and x.v is not null"))
           .drop("_ol", "_spike"))

    # 6. How many pages of the wiki peak in the same hour (synchronized crawling).
    pd_ = pd_.withColumn("peak_hour", F.expr("array_position(h_total, array_max(h_total)) - 1"))
    w_wd = Window.partitionBy("wiki", "date")
    w_wdh = Window.partitionBy("wiki", "date", "peak_hour")
    pd_ = pd_.withColumn("wiki_sync", F.count(F.lit(1)).over(w_wdh) / F.count(F.lit(1)).over(w_wd))

    return add_shape_features(pd_)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parquet", default="data/parquet")
    args = ap.parse_args(argv)

    spark = get_spark("build_features")
    lines = spark.read.parquet(os.path.join(args.parquet, "pageviews"))
    out = os.path.join(args.parquet, "page_day")
    build(lines).write.mode("overwrite").parquet(out)

    pdf = spark.read.parquet(out)
    (pdf.groupBy("regime").agg(
        F.count(F.lit(1)).alias("page_days"),
        F.countDistinct("qid", "wiki").alias("pages"),
        F.min("date").alias("first"), F.max("date").alias("last"),
        F.sum("user_views").alias("user_views"), F.sum("auto_views").alias("auto_views"),
        (F.sum("auto_views") / F.sum("total")).alias("auto_share"))
     .orderBy("first").show(truncate=False))
    print(f"saved {out}")
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
