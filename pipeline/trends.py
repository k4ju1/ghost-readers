"""City attention over time, before and after removing ghost views.

The proposal says bots make "city rankings and trends" wrong. This script
compares, day by day and week by week, what a study would see in the reported
data with what it would see after the detector's correction.

  reported human views   = user views as published (old filter up to Mar 20, 2025)
  corrected human views  = old-label days: user views - ghost views (net)
                           new-label days: user views (already the new filter)
  reported automated share  = automated / (user + automated)
  predicted automated share = the detector's estimate of the new filter's share

If the correction works, the reported automated share jumps at Mar 21, 2025
(the relabel) and the predicted share does not.

Input : data/parquet/predictions (train_detector.py)
Output: results/trend_daily.csv       per day and wiki (and "all")
        results/trend_weekly_rank.csv per ISO week and wiki: how much the
                                      ranking of pages changes after correction
        results/fig_trend_boundary.png

Usage (from the repository root):  python -m pipeline.trends
"""
import argparse
import os
import sys

import pandas as pd

BOUNDARY = pd.Timestamp("2025-03-21")


def daily(pred):
    g = pred.groupby(["date", "wiki"], as_index=False).agg(
        user=("user_views", "sum"), auto=("auto_views", "sum"), total=("total", "sum"),
        pred_auto=("pred_auto_views", "sum"), ghost_net=("ghost_views_net", "sum"),
        pages=("qid", "nunique"))
    a = g.groupby("date", as_index=False)[["user", "auto", "total", "pred_auto", "ghost_net", "pages"]].sum()
    a["wiki"] = "all"
    g = pd.concat([g, a], ignore_index=True)
    old = g["date"] < BOUNDARY
    g["reported_human"] = g["user"]
    g["corrected_human"] = g["user"] - g["ghost_net"].where(old, 0)
    g["reported_auto_share"] = g["auto"] / g["total"]
    g["predicted_auto_share"] = g["pred_auto"] / g["total"]
    return g.sort_values(["wiki", "date"])


def weekly_rank(pred):
    p = pred.copy()
    old = p["date"] < BOUNDARY
    p["corrected"] = p["user_views"] - p["ghost_views_net"].where(old, 0)
    iso = p["date"].dt.isocalendar()
    p["week"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    w = p.groupby(["week", "wiki", "qid"], as_index=False).agg(
        reported=("user_views", "sum"), corrected=("corrected", "sum"),
        days=("date", "nunique"), first_day=("date", "min"))
    rows = []
    for (wk, wiki), g in w.groupby(["week", "wiki"]):
        g = g[g["reported"] > 0]
        if len(g) < 20:
            continue
        r1 = g["reported"].rank(ascending=False, method="first")
        r2 = g["corrected"].rank(ascending=False, method="first")
        move = (r1 - r2).abs()
        top = 100
        rows.append({"week": wk, "wiki": wiki, "first_day": g["first_day"].min().date(),
                     "regime": "old" if g["first_day"].min() < BOUNDARY else "new",
                     "pages": len(g), "spearman": round(r1.corr(r2, method="spearman"), 4),
                     "pages_that_moved": int((move > 0).sum()),
                     "largest_move": int(move.max()),
                     f"top{top}_changed": int(top - len(set(g.loc[r1 <= top, "qid"])
                                                      & set(g.loc[r2 <= top, "qid"]))),
                     "ghost_share": round((g["reported"] - g["corrected"]).sum() / g["reported"].sum(), 4)})
    return pd.DataFrame(rows)


def plot(d, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    wikis = [w for w in ["all", "en.wikipedia", "pt.wikipedia", "es.wikipedia",
                         "fr.wikipedia", "de.wikipedia"] if w in set(d["wiki"])]
    fig, axes = plt.subplots(len(wikis), 1, figsize=(9, 2.1 * len(wikis)), sharex=True)
    axes = axes if len(wikis) > 1 else [axes]
    for ax, w in zip(axes, wikis):
        g = d[d["wiki"] == w]
        ax.plot(g["date"], 100 * g["reported_auto_share"], color="#9a9a9a", lw=1.4,
                label="automated share as published")
        ax.plot(g["date"], 100 * g["predicted_auto_share"], color="#2a6fbb", lw=1.6,
                label="detector: share under the new filter")
        ax.axvline(BOUNDARY, color="#c0392b", lw=1, ls="--")
        ax.set_ylabel("%")
        ax.set_title(w if w != "all" else "all five Wikipedias", loc="left", fontsize=10)
        ax.grid(alpha=0.3)
    axes[0].legend(loc="upper left", fontsize=8, frameon=False)
    axes[-1].set_xlabel("date (red line: new bot filter from Mar 21, 2025)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parquet", default="data/parquet")
    ap.add_argument("--results", default="results")
    args = ap.parse_args(argv)

    cols = ["qid", "wiki", "date", "user_views", "auto_views", "total",
            "pred_auto_views", "ghost_views_net"]
    pred = pd.read_parquet(os.path.join(args.parquet, "predictions"), columns=cols)
    pred["date"] = pd.to_datetime(pred["date"])
    pred["ghost_views_net"] = pred["ghost_views_net"].fillna(0)

    d = daily(pred)
    w = weekly_rank(pred)
    os.makedirs(args.results, exist_ok=True)
    d.round({c: 5 for c in d.columns if d[c].dtype.kind == "f"}).to_csv(
        os.path.join(args.results, "trend_daily.csv"), index=False)
    w.to_csv(os.path.join(args.results, "trend_weekly_rank.csv"), index=False)
    plot(d, os.path.join(args.results, "fig_trend_boundary.png"))

    a = d[d["wiki"] == "all"].set_index("date")
    last_old, first_new = a.loc[a.index < BOUNDARY].iloc[-1], a.loc[a.index >= BOUNDARY].iloc[0]
    print("all five wikis, Mar 20 -> Mar 21, 2025:")
    print(f"  automated share as published: {last_old.reported_auto_share:.3f} -> {first_new.reported_auto_share:.3f}")
    print(f"  detector's new-filter share:  {last_old.predicted_auto_share:.3f} -> {first_new.predicted_auto_share:.3f}")
    print(w.groupby(["wiki", "regime"])[["spearman", "largest_move", "top100_changed"]].mean().round(3).to_string())
    print(f"saved trend_daily.csv, trend_weekly_rank.csv, fig_trend_boundary.png in {args.results}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
