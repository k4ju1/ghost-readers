"""How the ghost estimate depends on which new-label days the detector learns from.

The share of automated traffic was not stable after the relabel: it rose
through April and May 2025 (the Brazil wave). A detector learns "how often a
page-day like this was automated", so its estimate for the old-label days
depends on the period it was trained on. This script trains the detector on
the first N new-label days for several N, validates each on the 7 days that
follow, and records for each N:

  - validation error on the following week (does the model carry forward?),
  - the natural-experiment check (predicted old-week share vs. actual
    new-week share for the same pages),
  - the ghost share it implies for the old-label days.

Input : data/parquet/page_day
Output: results/training_window_sensitivity.csv, results/sensitivity/wN/*

Usage (from the repository root):
  python -m pipeline.window_sensitivity --windows 7,14,28,0
  (0 = all new-label days except the last 7)
"""
import argparse
import json
import os
import sys

import pandas as pd

from pipeline import train_detector


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parquet", default="data/parquet")
    ap.add_argument("--results", default="results")
    ap.add_argument("--models", default="models")
    ap.add_argument("--windows", default="7,14,28,0")
    ap.add_argument("--valid-days", type=int, default=7)
    args = ap.parse_args(argv)

    rows = []
    for n in [int(x) for x in args.windows.split(",")]:
        tag = f"w{n}" if n else "wall"
        res = os.path.join(args.results, "sensitivity", tag)
        print(f"== training window: {'first ' + str(n) + ' days' if n else 'all but last 7 days'}")
        train_detector.main(["--parquet", args.parquet, "--results", res,
                             "--models", os.path.join(args.models, "sensitivity", tag),
                             "--predictions", os.path.join(args.parquet, "sensitivity", tag),
                             "--valid-days", str(args.valid_days), "--train-days", str(n)])
        m = json.load(open(os.path.join(res, "detector_metrics.json")))
        b, v, vb, o = m["boundary_check"], m["valid_model"], m["valid_baseline_wiki_mean"], m["old_label_days"]
        rows.append({"window": tag, "train_from": m["train_dates"][0], "train_to": m["train_dates"][1],
                     "valid_from": m["valid_dates"][0], "valid_to": m["valid_dates"][1],
                     "valid_wmae": v["wmae_share"], "valid_wmae_baseline": vb["wmae_share"],
                     "valid_auto_views_error_pct": v["auto_views_error_pct"],
                     "boundary_corr_predicted": b["corr_predicted_old_vs_actual_new"],
                     "boundary_corr_old_labels": b["corr_actual_old_vs_actual_new"],
                     "boundary_mae_predicted": b["mae_predicted_old_vs_actual_new"],
                     "boundary_mae_old_labels": b["mae_actual_old_vs_actual_new"],
                     "old_days_ghost_share_net": o["ghost_share_net"],
                     "old_days_ghost_share_clipped": o["ghost_share_of_reported_human"]})
    out = pd.DataFrame(rows)
    path = os.path.join(args.results, "training_window_sensitivity.csv")
    out.to_csv(path, index=False)
    print(out.to_string(index=False))
    print(f"saved {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
