"""Ghost share by city size, language and page type (proposal, "Expected results").

Reads the per-page output of train_detector.py and the page list, and writes
the share of reported human views that the detector calls ghost views, for
each group. Shares are ratios of summed views (sum of ghost views / sum of
reported human views), so big pages weigh more. The 95% interval comes from
resampling pages within the group (1,000 bootstrap draws).

Input : results/ghost_by_page.csv, data/city_pages.csv, data/country_labels.csv (optional)
Output: results/ghost_by_size.csv      size class x wiki (cities only)
        results/ghost_by_type.csv      page type x wiki
        results/ghost_by_country.csv   countries with at least 20 page entries

Usage (from the repository root):  python -m pipeline.breakdown
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

SIZE_BINS = [0, 250_000, 500_000, 1_000_000, 5_000_000, np.inf]
SIZE_LABELS = ["100k-250k", "250k-500k", "500k-1M", "1M-5M", "5M+"]


def share_with_ci(g, col="ghost_views_net", draws=1000, seed=0):
    human = g["reported_human"].to_numpy(float)
    ghost = g[col].to_numpy(float)
    share = ghost.sum() / max(human.sum(), 1)
    rng = np.random.default_rng(seed)
    n = len(g)
    if n < 2:
        return share, np.nan, np.nan
    idx = rng.integers(0, n, size=(draws, n))
    boot = ghost[idx].sum(1) / np.maximum(human[idx].sum(1), 1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return share, lo, hi


def summarize(df, keys):
    rows = []
    for k, g in df.groupby(keys, observed=True):
        s, lo, hi = share_with_ci(g)
        k = k if isinstance(k, tuple) else (k,)
        rows.append(dict(zip(keys, k), pages=len(g), reported_human=int(g.reported_human.sum()),
                         ghost_views_net=round(g.ghost_views_net.sum()),
                         ghost_share_net=round(s, 4), ci95_low=round(lo, 4), ci95_high=round(hi, 4)))
    cols = list(keys) + ["pages", "reported_human", "ghost_views_net", "ghost_share_net",
                         "ci95_low", "ci95_high"]
    return pd.DataFrame(rows, columns=cols)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", default="results")
    ap.add_argument("--pages", default="data/city_pages.csv")
    args = ap.parse_args(argv)

    gp = pd.read_csv(os.path.join(args.results, "ghost_by_page.csv"))
    pages = (pd.read_csv(args.pages)[["qid", "wiki", "type", "population", "country_qid"]]
             .drop_duplicates(["qid", "wiki"]))
    df = gp.drop(columns=["type"], errors="ignore").merge(pages, on=["qid", "wiki"], how="left")
    df = df[df["reported_human"] > 0]
    df["lang"] = df["wiki"].str.split(".").str[0]
    df["size"] = pd.cut(df["population"], SIZE_BINS, labels=SIZE_LABELS, right=False)

    cities = df[df["type"] == "city"]
    by_size = pd.concat([summarize(cities, ["size"]).assign(lang="all"),
                         summarize(cities, ["lang", "size"])], ignore_index=True)
    by_type = pd.concat([summarize(df, ["type"]).assign(lang="all"),
                         summarize(df, ["lang", "type"])], ignore_index=True)
    big = df.groupby("country_qid").filter(lambda g: len(g) >= 20)
    by_country = summarize(big, ["country_qid"]).sort_values("ghost_share_net", ascending=False)
    labels = os.path.join(os.path.dirname(args.pages), "country_labels.csv")
    if os.path.exists(labels):  # English names from Wikidata (wbgetentities), Nov 28
        by_country = by_country.merge(pd.read_csv(labels), on="country_qid", how="left")

    for name, t in [("ghost_by_size.csv", by_size), ("ghost_by_type.csv", by_type),
                    ("ghost_by_country.csv", by_country)]:
        path = os.path.join(args.results, name)
        t.to_csv(path, index=False)
        print(f"saved {path}")
    print(by_size[by_size.lang == "all"].to_string(index=False))
    print(by_type[by_type.lang == "all"].to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
