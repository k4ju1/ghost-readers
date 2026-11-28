"""Flag page-days that look like bots that BOTH filters missed.

The detector learns from Wikimedia's new labels, so it cannot find bots the new
filter also misses. This simple rule, which does not use Wikimedia's labels,
lists candidates for the manual check (README, "How we check it", step 5):

  user_views >= 1000            big enough to matter
  spike_ratio >= 5              5x the page's usual daily total
  cross_lang_ratio >= 5         the same place did not spike in other languages
  profile_corr < 0              the hourly curve runs against the wiki's rhythm

Flags are candidates, not verdicts: a real event (news, a holiday) can also
spike in one language. Check each one by hand before calling it a bot.

Input : data/parquet/page_day (build_features.py), data/city_pages.csv
Output: results/anomaly_flags.csv

Usage (from the repository root):  python -m pipeline.flag_anomalies
"""
import argparse
import os
import sys

import pandas as pd


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parquet", default="data/parquet")
    ap.add_argument("--pages", default="data/city_pages.csv")
    ap.add_argument("--results", default="results")
    ap.add_argument("--min-user", type=int, default=1000)
    ap.add_argument("--min-spike", type=float, default=5.0)
    ap.add_argument("--min-cross-lang", type=float, default=5.0)
    args = ap.parse_args(argv)

    cols = ["qid", "wiki", "date", "regime", "user_views", "auto_views", "total",
            "desktop_total", "spike_ratio", "cross_lang_ratio", "profile_corr"]
    pdf = pd.read_parquet(os.path.join(args.parquet, "page_day"), columns=cols)
    pdf["desktop_share"] = pdf["desktop_total"] / pdf["total"].clip(lower=1)
    rule = ((pdf["user_views"] >= args.min_user) & (pdf["spike_ratio"] >= args.min_spike)
            & (pdf["cross_lang_ratio"] >= args.min_cross_lang) & (pdf["profile_corr"] < 0))
    pages = pd.read_csv(args.pages)[["qid", "wiki", "title", "population"]]
    flags = pdf[rule].merge(pages, on=["qid", "wiki"], how="left")
    out = (flags[["wiki", "title", "qid", "population", "date", "regime", "user_views", "auto_views",
                  "desktop_share", "spike_ratio", "cross_lang_ratio", "profile_corr"]]
           .sort_values("user_views", ascending=False).round(4))
    os.makedirs(args.results, exist_ok=True)
    path = os.path.join(args.results, "anomaly_flags.csv")
    out.to_csv(path, index=False)
    share = flags["user_views"].sum() / max(pdf["user_views"].sum(), 1)
    print(f"{len(out)} page-days on {out.groupby(['wiki', 'qid']).ngroups} pages flagged; "
          f"{share:.2%} of all city-page user views; by regime: {out['regime'].value_counts().to_dict()}")
    print(out.groupby(["wiki", "title"])["user_views"].agg(["size", "sum"])
          .sort_values("sum", ascending=False).head(10).to_string())
    print(f"saved {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
