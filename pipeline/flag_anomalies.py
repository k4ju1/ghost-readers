"""Flag page-days that look like bots that BOTH filters missed.

The detector learns from Wikimedia's new labels, so it cannot find bots the new
filter also misses. This rule, which does not use Wikimedia's labels, lists
candidates for the manual check (README, "How we check it", step 5).

A page-day is a candidate when all three hold:

  user_views >= 1000            big enough to matter
  spike_ratio >= 5              5x the page's usual daily total
  cross_lang_ratio >= 5         the same place did not spike in other languages

and at least one of two signals fires:

  hourly:  profile_corr < 0     the hourly curve runs against the wiki's rhythm
  device:  desktop share is under half, or over twice, the page's median
           desktop share over all days in the data

The device signal was added on Nov 28, 2026 after the manual check
(results/manual_check.csv): real news spikes (Townsville floods, Feb 2, 2025;
Myanmar earthquake, Mar 28, 2025) kept the page's usual desktop share, while
the suspect spikes fell to 1-10% desktop (mobile web) or, for one German page,
rose to 99%. The hourly signal alone missed the largest suspect spikes. Because
the device signal was chosen by looking at these cases, its reach is a count of
candidates, not a validated bot estimate.

Flags are candidates, not verdicts: a real event can also spike in one language,
and a mobile-only referral source can also lower the desktop share.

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
    ap.add_argument("--desktop-factor", type=float, default=2.0,
                    help="device signal fires when desktop share moves by this factor "
                         "from the page's median (default 2)")
    args = ap.parse_args(argv)

    cols = ["qid", "wiki", "date", "regime", "user_views", "auto_views", "total",
            "desktop_total", "spike_ratio", "cross_lang_ratio", "profile_corr"]
    pdf = pd.read_parquet(os.path.join(args.parquet, "page_day"), columns=cols)
    pdf["desktop_share"] = pdf["desktop_total"] / pdf["total"].clip(lower=1)
    pdf["desktop_median"] = pdf.groupby(["qid", "wiki"])["desktop_share"].transform("median")
    pdf["desktop_ratio"] = pdf["desktop_share"] / pdf["desktop_median"].clip(lower=0.01)

    base = ((pdf["user_views"] >= args.min_user) & (pdf["spike_ratio"] >= args.min_spike)
            & (pdf["cross_lang_ratio"] >= args.min_cross_lang))
    pdf["sig_hourly"] = pdf["profile_corr"] < 0
    f = args.desktop_factor
    pdf["sig_device"] = (pdf["desktop_ratio"] < 1 / f) | (pdf["desktop_ratio"] > f)
    rule = base & (pdf["sig_hourly"] | pdf["sig_device"])

    pages = pd.read_csv(args.pages)[["qid", "wiki", "title", "population"]]
    flags = pdf[rule].merge(pages, on=["qid", "wiki"], how="left")
    out = (flags[["wiki", "title", "qid", "population", "date", "regime", "user_views", "auto_views",
                  "desktop_share", "desktop_median", "spike_ratio", "cross_lang_ratio",
                  "profile_corr", "sig_hourly", "sig_device"]]
           .sort_values("user_views", ascending=False).round(4))
    os.makedirs(args.results, exist_ok=True)
    path = os.path.join(args.results, "anomaly_flags.csv")
    out.to_csv(path, index=False)

    total_user = max(pdf["user_views"].sum(), 1)
    print(f"{len(out)} page-days on {out.groupby(['wiki', 'qid']).ngroups} pages flagged; "
          f"{flags['user_views'].sum() / total_user:.2%} of all city-page user views; "
          f"by regime: {out['regime'].value_counts().to_dict()}; "
          f"by wiki: {out['wiki'].str[:2].value_counts().to_dict()}")
    for name, m in [("hourly only", out.sig_hourly & ~out.sig_device),
                    ("device only", out.sig_device & ~out.sig_hourly),
                    ("both", out.sig_hourly & out.sig_device)]:
        print(f"  {name}: {int(m.sum())} page-days, {out.loc[m, 'user_views'].sum():,} user views")
    print(out.groupby(["wiki", "title"])["user_views"].agg(["size", "sum"])
          .sort_values("sum", ascending=False).head(10).to_string())
    print(f"saved {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
