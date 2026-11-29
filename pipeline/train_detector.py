"""Train the bot detector on new-label days and apply it to old-label days.

Input : data/parquet/page_day (from build_features.py)
Output: models/detector_gbt/                  the fitted Spark ML pipeline
        results/detector_metrics.json         validation scores, baseline, totals
        results/feature_importance.csv
        results/ghost_by_page.csv             per page: reported human views, ghost views
        results/ghost_by_wiki.csv
        results/ranking_change.csv            city ranks before/after removing ghosts
        results/boundary_consistency.csv      old-week prediction vs new-week actual
        data/parquet/predictions              per page-day predictions (old + new days)

What the model learns: on days labeled by Wikimedia's NEW filter, the share
of a page's traffic that is automated, from features of the page's TOTAL
traffic (user + automated). Total traffic does not depend on which filter
wrote the labels, so the same features can be computed on OLD-label days.
There the model predicts the share the new filter would have called
automated. The gap between that and the old automated share is the
"ghost" traffic: views the old filter counted as human.

  ghost_views = max(predicted_share * total - old_automated_views, 0)

The max(.., 0) per page-day makes noise add up as a small upward bias, so
ghost_views_net (no clipping) is reported next to it; for totals over many
pages, prefer the net figure.

This is a lower bound on bots: it only counts what the 2025 filter catches.

Model: Spark MLlib gradient-boosted trees (GBTRegressor), target share_auto,
rows weighted by sqrt(total) so big pages count more without drowning out
small ones. Baseline: each wiki's average new-label share.
Validation: the last --valid-days new-label days are held out (time split).

Usage (from the repository root):
  python -m pipeline.train_detector
  python -m pipeline.train_detector --valid-days 3 --min-total 50
"""
import argparse
import json
import os
import sys

import pandas as pd
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, VectorAssembler
from pyspark.ml.regression import GBTRegressor
from pyspark.sql import Window
from pyspark.sql import functions as F

from pipeline.build_features import FEATURES
from pipeline.spark_utils import get_spark


def make_pipeline(max_depth=5, max_iter=80, seed=42):
    indexer = StringIndexer(inputCol="wiki", outputCol="wiki_idx", handleInvalid="keep")
    assembler = VectorAssembler(inputCols=FEATURES + ["wiki_idx"], outputCol="features",
                                handleInvalid="keep")
    gbt = GBTRegressor(featuresCol="features", labelCol="share_auto", weightCol="w",
                       predictionCol="pred_raw", maxDepth=max_depth, maxIter=max_iter,
                       stepSize=0.1, subsamplingRate=0.8, maxBins=64, seed=seed)
    return Pipeline(stages=[indexer, assembler, gbt])


def predict(model, df):
    out = model.transform(df)
    return out.withColumn("pred_share", F.least(F.greatest("pred_raw", F.lit(0.0)), F.lit(1.0)))


def scores(df, pred_col):
    """Weighted error of the share and error of the summed automated views."""
    r = df.agg(
        (F.sum(F.abs(F.col(pred_col) - F.col("share_auto")) * F.col("total")) / F.sum("total")).alias("wmae_share"),
        (F.sum((F.col(pred_col) - F.col("share_auto")) * F.col("total")) / F.sum("total")).alias("bias_share"),
        F.sum(F.col(pred_col) * F.col("total")).alias("pred_auto_views"),
        F.sum("auto_views").alias("auto_views"),
        F.count(F.lit(1)).alias("page_days")).first().asDict()
    r["auto_views_error_pct"] = (100 * (r["pred_auto_views"] - r["auto_views"]) / r["auto_views"]
                                 if r["auto_views"] else None)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}


def wiki_baseline(train):
    return train.groupBy("wiki").agg(
        (F.sum("auto_views") / F.sum("total")).alias("baseline_share"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parquet", default="data/parquet")
    ap.add_argument("--results", default="results")
    ap.add_argument("--models", default="models")
    ap.add_argument("--valid-days", type=int, default=2)
    ap.add_argument("--train-days", type=int, default=0,
                    help="train on the first N new-label days only and validate on the "
                         "--valid-days that follow them (0: train on all but the last "
                         "--valid-days). The bot load changes over time, so the days just "
                         "after the relabel are the closest counterfactual for the old days.")
    ap.add_argument("--predictions", default=None,
                    help="where to write the scored page-days (default: <parquet>/predictions)")
    ap.add_argument("--min-total", type=int, default=20,
                    help="page-days with fewer views are not used for training or scoring")
    ap.add_argument("--max-depth", type=int, default=5)
    ap.add_argument("--max-iter", type=int, default=80)
    ap.add_argument("--boundary-days", type=int, default=7)
    args = ap.parse_args(argv)

    spark = get_spark("train_detector")
    pdf = (spark.read.parquet(os.path.join(args.parquet, "page_day"))
           .withColumn("w", F.sqrt(F.greatest("total", F.lit(1)).cast("double"))))
    new = pdf.where((F.col("regime") == "new") & (F.col("total") >= args.min_total)).cache()
    old = pdf.where(F.col("regime") == "old").cache()
    new_dates = sorted(r["date"] for r in new.select("date").distinct().collect())
    if len(new_dates) < 2:
        sys.exit("Need at least 2 new-label days (Mar 21 - Aug 28, 2025) to train and validate.")
    if args.train_days:
        train_dates = new_dates[:args.train_days]
        valid_dates = new_dates[args.train_days:args.train_days + args.valid_days] or new_dates[-1:]
    else:
        n_valid = min(args.valid_days, len(new_dates) - 1)
        train_dates, valid_dates = new_dates[:-n_valid], new_dates[-n_valid:]
    train = new.where(F.col("date").isin(train_dates))
    valid = new.where(F.col("date").isin(valid_dates))
    print(f"train: {train_dates[0]}..{train_dates[-1]} ({train.count():,} page-days), "
          f"valid: {valid_dates[0]}..{valid_dates[-1]} ({valid.count():,} page-days), "
          f"old-label page-days to score: {old.count():,}")

    # 1. Validation on held-out new-label days.
    model = make_pipeline(args.max_depth, args.max_iter).fit(train)
    v = predict(model, valid).join(wiki_baseline(train), "wiki", "left").fillna({"baseline_share": 0.0})
    metrics = {"train_dates": [str(train_dates[0]), str(train_dates[-1])],
               "valid_dates": [str(valid_dates[0]), str(valid_dates[-1])],
               "final_model_trained_on": ([str(train_dates[0]), str(train_dates[-1])] if args.train_days
                                          else [str(new_dates[0]), str(new_dates[-1])]),
               "features": FEATURES,
               "valid_model": scores(v, "pred_share"),
               "valid_baseline_wiki_mean": scores(v, "baseline_share")}
    print("validation, model   :", metrics["valid_model"])
    print("validation, baseline:", metrics["valid_baseline_wiki_mean"])

    # 2. Refit (on the training window, or on all new-label days) and score.
    final = (model if args.train_days else make_pipeline(args.max_depth, args.max_iter).fit(new))
    final.write().overwrite().save(os.path.join(args.models, "detector_gbt"))
    gbt = final.stages[-1]
    imp = pd.DataFrame({"feature": FEATURES + ["wiki_idx"],
                        "importance": gbt.featureImportances.toArray()}).sort_values(
        "importance", ascending=False)

    scored = predict(final, pdf).withColumn(
        "pred_auto_views", F.col("pred_share") * F.col("total")).withColumn(
        "ghost_views", F.when(F.col("regime") == "old",
                              F.greatest(F.col("pred_auto_views") - F.col("auto_views"), F.lit(0.0)))).withColumn(
        "ghost_views_net", F.when(F.col("regime") == "old", F.col("pred_auto_views") - F.col("auto_views")))
    keep = ["qid", "type", "wiki", "date", "regime", "user_views", "auto_views", "total",
            "share_auto", "pred_share", "pred_auto_views", "ghost_views",
            "ghost_views_net", "snapshot_user", "snapshot_automated"]
    pred_path = args.predictions or os.path.join(args.parquet, "predictions")
    scored.select(*keep).write.mode("overwrite").parquet(pred_path)
    sc = spark.read.parquet(pred_path)
    old_sc = sc.where(F.col("regime") == "old")

    by_page = (old_sc.groupBy("qid", "type", "wiki")
               .agg(F.sum("user_views").alias("reported_human"),
                    F.sum("auto_views").alias("old_automated"),
                    F.sum("ghost_views").alias("ghost_views"),
                    F.sum("ghost_views_net").alias("ghost_views_net"),
                    F.count(F.lit(1)).alias("days"))
               .withColumn("ghost_share_of_human", F.col("ghost_views") / F.greatest("reported_human", F.lit(1)))
               .withColumn("corrected_human", F.col("reported_human") - F.col("ghost_views")))
    w_rank = Window.partitionBy("wiki", "type")
    by_page = (by_page
               .withColumn("rank_reported", F.rank().over(w_rank.orderBy(F.desc("reported_human"))))
               .withColumn("rank_corrected", F.rank().over(w_rank.orderBy(F.desc("corrected_human"))))
               .withColumn("rank_change", F.col("rank_reported") - F.col("rank_corrected")))
    page_pd = by_page.orderBy(F.desc("ghost_views")).toPandas()

    by_wiki = (old_sc.groupBy("wiki").agg(
        F.sum("user_views").alias("reported_human"), F.sum("ghost_views").alias("ghost_views"),
        F.sum("ghost_views_net").alias("ghost_views_net"), F.countDistinct("qid").alias("pages"))
        .withColumn("ghost_share_of_human", F.col("ghost_views") / F.col("reported_human"))
        .withColumn("ghost_share_net", F.col("ghost_views_net") / F.col("reported_human"))
        .orderBy(F.desc("ghost_share_of_human")).toPandas())

    # Spearman correlation of reported vs corrected ranks within each wiki and type.
    rank_rows = []
    for (wiki, typ), g in page_pd.groupby(["wiki", "type"]):
        if len(g) >= 3:
            rho = g["rank_reported"].corr(g["rank_corrected"], method="spearman")
            rank_rows.append({"wiki": wiki, "type": typ, "pages": len(g),
                              "spearman_reported_vs_corrected": round(rho, 4),
                              "pages_that_moved": int((g["rank_change"] != 0).sum()),
                              "largest_move": int(g["rank_change"].abs().max())})
    rank_pd = pd.DataFrame(rank_rows)

    # 3. Natural-experiment check: predicted share in the last old week vs actual
    #    share in the first new week, same page. If traffic did not change much
    #    from one week to the next, the two should agree.
    first_new = min(new_dates)
    lo = F.date_sub(F.lit(str(first_new)).cast("date"), args.boundary_days)
    hi = F.date_add(F.lit(str(first_new)).cast("date"), args.boundary_days - 1)
    win = sc.where((F.col("date") >= lo) & (F.col("date") <= hi) & (F.col("total") >= args.min_total))
    bnd = (win.groupBy("qid", "wiki").agg(
        (F.sum(F.when(F.col("regime") == "old", F.col("pred_share") * F.col("total"))) /
         F.sum(F.when(F.col("regime") == "old", F.col("total")))).alias("old_week_predicted_share"),
        (F.sum(F.when(F.col("regime") == "old", F.col("auto_views"))) /
         F.sum(F.when(F.col("regime") == "old", F.col("total")))).alias("old_week_actual_share"),
        (F.sum(F.when(F.col("regime") == "new", F.col("auto_views"))) /
         F.sum(F.when(F.col("regime") == "new", F.col("total")))).alias("new_week_actual_share"),
        F.sum("total").alias("total_views"))
        .dropna().toPandas())
    if len(bnd) >= 3:
        metrics["boundary_check"] = {
            "pages": len(bnd),
            "corr_predicted_old_vs_actual_new": round(bnd["old_week_predicted_share"].corr(bnd["new_week_actual_share"]), 4),
            "corr_actual_old_vs_actual_new": round(bnd["old_week_actual_share"].corr(bnd["new_week_actual_share"]), 4),
            "mae_predicted_old_vs_actual_new": round((bnd["old_week_predicted_share"] - bnd["new_week_actual_share"]).abs().mean(), 4),
            "mae_actual_old_vs_actual_new": round((bnd["old_week_actual_share"] - bnd["new_week_actual_share"]).abs().mean(), 4),
        }

    tot = old_sc.agg(F.sum("user_views").alias("h"), F.sum("ghost_views").alias("g"),
                     F.sum("ghost_views_net").alias("gn")).first()
    h = max(tot["h"] or 1, 1)
    metrics["old_label_days"] = {
        "reported_human_views": int(tot["h"] or 0),
        "ghost_views": round(float(tot["g"] or 0), 1),
        "ghost_share_of_reported_human": round(float(tot["g"] or 0) / h, 4),
        # Without the max(.., 0) per page-day: noise cancels instead of piling up.
        "ghost_views_net": round(float(tot["gn"] or 0), 1),
        "ghost_share_net": round(float(tot["gn"] or 0) / h, 4)}
    metrics["top_features"] = imp.head(5).round(4).to_dict("records")

    os.makedirs(args.results, exist_ok=True)
    with open(os.path.join(args.results, "detector_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2, default=str)
    imp.round(4).to_csv(os.path.join(args.results, "feature_importance.csv"), index=False)
    page_pd.round(4).to_csv(os.path.join(args.results, "ghost_by_page.csv"), index=False)
    by_wiki.round(4).to_csv(os.path.join(args.results, "ghost_by_wiki.csv"), index=False)
    rank_pd.to_csv(os.path.join(args.results, "ranking_change.csv"), index=False)
    bnd.round(4).to_csv(os.path.join(args.results, "boundary_consistency.csv"), index=False)
    print(json.dumps({k: metrics[k] for k in ("old_label_days", "boundary_check") if k in metrics}, indent=2))
    print(by_wiki.round(4).to_string(index=False))
    print(f"saved results to {args.results}/ and model to {args.models}/detector_gbt")
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
