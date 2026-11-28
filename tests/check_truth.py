"""Compare the detector's ghost estimate on fake data with the known truth.

Usage: python tests/check_truth.py /tmp/gr_fake
Exits with an error if the estimate is far off, so the smoke test fails loudly.
"""
import json
import os
import sys

import pandas as pd

root = sys.argv[1]
truth = pd.read_csv(os.path.join(root, "truth.csv"))
old = truth[truth.regime == "old"]
true_share = old.evasive_views.sum() / (old.evasive_views.sum() + old.human_views.sum())

m = json.load(open(os.path.join(root, "results", "detector_metrics.json")))
est_net = m["old_label_days"]["ghost_share_net"]
est_clip = m["old_label_days"]["ghost_share_of_reported_human"]

pages = pd.read_csv(os.path.join(root, "results", "ghost_by_page.csv"))
true_pages = old.groupby(["qid", "wiki"]).evasive_views.sum().rename("true_ghost").reset_index()
j = pages.merge(true_pages, on=["qid", "wiki"])
corr = j.ghost_views_net.corr(j.true_ghost)

print(f"true ghost share of reported human views : {true_share:.4f}")
print(f"estimated, net                           : {est_net:.4f}")
print(f"estimated, clipped at 0 per page-day     : {est_clip:.4f}")
print(f"page-level correlation (net vs truth)    : {corr:.3f} over {len(j)} pages")

ok = abs(est_net - true_share) / true_share < 0.2 and corr > 0.9
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
