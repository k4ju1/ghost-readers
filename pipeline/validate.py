"""Checks for the detector and for the assumption it rests on.

Three subcommands (run from the repository root):

  python -m pipeline.validate invariance-api
      Uses results/raw_week1/api_aggregate_daily.csv (python fetch_week1.py).
      The model assumes the 2025 relabel moved views between `user` and
      `automated` without changing their sum. If that holds, at the rewrite
      edges the user and automated series jump but user + automated does
      not. Edges: Mar 21 and Aug 29, 2025, and Jun 20 and Sep 8, 2026 (the
      2026 rewrite batch). Writes results/invariance_check_api.csv.

  python -m pipeline.validate invariance-pages
      Same test per city page, from data/parquet/page_day, at Mar 20 -> 21.
      Writes results/invariance_check_pages.csv.

  python -m pipeline.validate injection
      Adds fake bot traffic of known size and shape to real new-label page-days
      and checks how much of it the detector puts into its predicted
      automated share. Shapes:
        flat   spread evenly over 24 hours, 90% desktop (classic crawler)
        burst  all in the wiki's quietest hour, 70% desktop
        mimic  follows the wiki's human daily rhythm, 30% desktop (hardest)
      Writes results/injection_test.csv.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

BOUNDARIES = {"2025-03-21": "start of 2025 rewrite",
              "2025-08-29": "end of 2025 rewrite",
              "2026-06-20": "start of 2026 rewrite (KAPOW?)",
              "2026-09-08": "end of 2026 rewrite"}


def robust_z(x, ref):
    ref = ref.dropna()
    mad = (ref - ref.median()).abs().median() * 1.4826
    return (x - ref.median()) / mad if mad > 0 else np.nan


def invariance_api(args):
    path = os.path.join(args.results, "raw_week1", "api_aggregate_daily.csv")
    if not os.path.exists(path):
        sys.exit(f"{path} not found. Run: python fetch_week1.py")
    df = pd.read_csv(path, dtype={"date": str})
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    wide = df.pivot_table(index=["scope", "date"], columns="agent", values="views").reset_index()
    wide["user_plus_automated"] = wide["user"] + wide["automated"]
    series_list = ["user", "automated", "user_plus_automated"]
    if "spider" in wide:
        wide["all_agents"] = wide["user_plus_automated"] + wide["spider"]
        series_list.append("all_agents")
    rows = []
    for scope, g in wide.groupby("scope"):
        g = g.set_index("date").sort_index()
        dlog = np.log(g[series_list]).diff()
        for b, label in BOUNDARIES.items():
            b = pd.Timestamp(b)
            if b not in dlog.index:
                continue
            ref = dlog.loc[(dlog.index >= b - pd.Timedelta(days=60)) &
                           (dlog.index <= b + pd.Timedelta(days=60)) & (dlog.index != b)]
            before = g.loc[(g.index >= b - pd.Timedelta(days=14)) & (g.index < b)]
            after = g.loc[(g.index >= b) & (g.index < b + pd.Timedelta(days=14))]
            for series in series_list:
                rows.append({
                    "scope": scope, "boundary": b.date(), "what": label, "series": series,
                    "jump_pct_at_boundary": round(100 * (np.exp(dlog.loc[b, series]) - 1), 2),
                    "robust_z_vs_other_days": round(robust_z(dlog.loc[b, series], ref[series]), 2),
                    "mean_14d_before": round(before[series].mean()),
                    "mean_14d_after": round(after[series].mean()),
                    "change_14d_pct": round(100 * (after[series].mean() / before[series].mean() - 1), 2)})
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(args.results, "invariance_check_api.csv"), index=False)
    print(out.to_string(index=False))
    print("If the assumption holds: |robust_z| for user_plus_automated stays small (under ~3)\n"
          "while user and automated jump. Saved results/invariance_check_api.csv")


def invariance_pages(args):
    pdf = pd.read_parquet(os.path.join(args.parquet, "page_day"),
                          columns=["qid", "wiki", "date", "user_views", "auto_views", "total"])
    pdf["date"] = pd.to_datetime(pdf["date"])
    pdf = pdf[pdf["total"] >= args.min_total].sort_values("date")
    b = pd.Timestamp("2025-03-21")
    rows = []
    for series, col in [("user", "user_views"), ("automated", "auto_views"),
                        ("user_plus_automated", "total")]:
        wide = pdf.pivot_table(index=["qid", "wiki"], columns="date", values=col)
        dlog = np.log1p(wide).diff(axis=1)
        if b not in dlog.columns:
            sys.exit("page_day has no Mar 20 -> Mar 21, 2025 pair; parse those two days first.")
        at_b = dlog[b].abs()
        other = dlog.drop(columns=[b]).abs()
        rows.append({"series": series, "pages": int(at_b.notna().sum()),
                     "median_abs_log_change_mar20_to_21": round(at_b.median(), 4),
                     "median_abs_log_change_other_days": round(float(np.nanmedian(other.values)), 4),
                     "ratio": round(at_b.median() / float(np.nanmedian(other.values)), 2)})
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(args.results, "invariance_check_pages.csv"), index=False)
    print(out.to_string(index=False))
    print("If the assumption holds: ratio for user_plus_automated is near 1 while user "
          "and automated are well above 1. Saved results/invariance_check_pages.csv")


def injection(args):
    from pyspark.ml import PipelineModel
    from pyspark.sql import functions as F

    from pipeline.build_features import add_shape_features
    from pipeline.spark_utils import get_spark

    spark = get_spark("injection_test")
    model = PipelineModel.load(os.path.join(args.models, "detector_gbt"))
    pdf = (spark.read.parquet(os.path.join(args.parquet, "page_day"))
           .where((F.col("regime") == "new") & (F.col("total") >= args.min_total)))
    dates = sorted(r["date"] for r in pdf.select("date").distinct().collect())
    pdf = pdf.where(F.col("date").isin(dates[-args.days:])).cache()
    print(f"injecting into {pdf.count():,} new-label page-days ({dates[-args.days]}..{dates[-1]})")

    def pred(df):
        out = model.transform(df.withColumn("w", F.lit(1.0)))
        return out.withColumn("p", F.least(F.greatest("pred_raw", F.lit(0.0)), F.lit(1.0)))

    base = pred(pdf).select("qid", "wiki", "date", F.col("p").alias("p0"))
    shapes = {
        "flat": ("transform(h_total, x -> 1D / 24)", 0.9),
        "burst": ("transform(sequence(0, 23), i -> if(i = array_position(wiki_profile, "
                  "array_min(wiki_profile)) - 1, 1D, 0D))", 0.7),
        "mimic": ("wiki_profile", 0.3),
    }
    rows = []
    for shape, (profile_sql, desktop) in shapes.items():
        for r in args.rates:
            k = r / (1 - r)  # bot views = k * total, so bots are r of the new total
            df = (pdf.withColumn("_b", F.col("total") * k)
                  .withColumn("_prof", F.expr(profile_sql))
                  .withColumn("_psum", F.expr("aggregate(_prof, 0D, (a, x) -> a + x)"))
                  .withColumn("h_total", F.expr(
                      "zip_with(h_total, _prof, (a, p) -> cast(a + round(_b * p / _psum) as bigint))"))
                  .withColumn("desktop_total", F.col("desktop_total") + F.col("_b") * desktop)
                  .withColumn("auto_new", F.col("auto_views") + F.col("_b"))
                  .withColumn("total", F.col("total") + F.col("_b"))
                  .withColumn("true_share", F.col("auto_new") / F.col("total")))
            df = add_shape_features(df)
            res = (pred(df).join(base, ["qid", "wiki", "date"])
                   .agg((F.sum((F.col("p") - F.col("p0")) * F.col("total")) / F.sum("_b")).alias("recovered"),
                        (F.sum((F.col("true_share") - F.col("share_auto")) * F.col("total")) /
                         F.sum("total")).alias("true_delta_share"),
                        (F.sum((F.col("p") - F.col("p0")) * F.col("total")) /
                         F.sum("total")).alias("pred_delta_share"))
                   .first())
            rows.append({"shape": shape, "injected_share": r,
                         "true_delta_share": round(res["true_delta_share"], 4),
                         "pred_delta_share": round(res["pred_delta_share"], 4),
                         "share_of_injected_views_detected": round(res["recovered"], 4)})
            print(rows[-1])
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(args.results, "injection_test.csv"), index=False)
    print(out.to_string(index=False))
    print(f"Saved {os.path.join(args.results, 'injection_test.csv')}")
    spark.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("check", choices=["invariance-api", "invariance-pages", "injection"])
    ap.add_argument("--parquet", default="data/parquet")
    ap.add_argument("--results", default="results")
    ap.add_argument("--models", default="models")
    ap.add_argument("--min-total", type=int, default=20)
    ap.add_argument("--days", type=int, default=2, help="injection: last N new-label days")
    ap.add_argument("--rates", type=float, nargs="+", default=[0.05, 0.1, 0.2, 0.4])
    args = ap.parse_args(argv)
    os.makedirs(args.results, exist_ok=True)
    {"invariance-api": invariance_api, "invariance-pages": invariance_pages,
     "injection": injection}[args.check](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
