#!/usr/bin/env bash
# Run the Spark pipeline on files made by prefilter_dumps.py (runbook B).
#
# Usage, from the repository root:
#   bash pipeline/run_filtered.sh WORK_DIR DATES [PAGES]
#     WORK_DIR  folder with filtered/ (the unpacked _transfer/*.tar) and manifest.csv
#     DATES     e.g. 2025-01-01:2025-05-31
#     PAGES     page list(s), comma-separated (default data/city_pages.csv);
#               several lists are combined, the first one wins for a duplicate title
#
# Parses in 14-day batches (the per-file format counters grow with the number of
# files in one Spark job), then features, detector, checks, flags, breakdown, trends.
# Outputs go to WORK_DIR/data/parquet, WORK_DIR/results and WORK_DIR/models.
set -euo pipefail
WORK="$1"; DATES="$2"; PAGES="${3:-data/city_pages.csv}"
VALID_DAYS="${VALID_DAYS:-7}"
export SPARK_DRIVER_MEMORY="${SPARK_DRIVER_MEMORY:-5g}"
mkdir -p "$WORK/data" "$WORK/results" "$WORK/models" "$WORK/logs"
[ -f "$WORK/data/country_labels.csv" ] || cp data/country_labels.csv "$WORK/data/" 2>/dev/null || true

python - "$PAGES" "$WORK/data/city_pages_all.csv" <<'EOF'
import sys, pandas as pd
paths, out = sys.argv[1].split(","), sys.argv[2]
frames = [pd.read_csv(p) for p in paths]
allp = pd.concat(frames, ignore_index=True).drop_duplicates(["wiki", "title"], keep="first")
allp.to_csv(out, index=False)
print(f"page list: {len(allp):,} (wiki, title) rows from {len(paths)} list(s); by type:",
      allp["type"].value_counts().to_dict())
EOF

# Parse in 14-day batches; the title -> page_id map is built once from 2025-03-14.
python - "$DATES" > "$WORK/logs/batches.txt" <<'EOF'
import sys, datetime as dt
from pipeline.common import parse_dates_arg
days = parse_dates_arg(sys.argv[1])
for i in range(0, len(days), 14):
    print(f"{days[i]:%Y-%m-%d}:{days[min(i + 13, len(days) - 1)]:%Y-%m-%d}")
EOF
first=1
while read -r batch; do
  extra=""
  if [ "$first" = 1 ]; then extra="--rebuild-idmap --idmap-dates 2025-03-14"; first=0; fi
  echo "== parse $batch"
  python -m pipeline.parse_dumps --dates "$batch" --raw-dir "$WORK/filtered" --suffix .txt.gz \
    --manifest "$WORK/manifest.csv" --pages "$WORK/data/city_pages_all.csv" \
    --out "$WORK/data/parquet" --reports "$WORK/results/format_batches/$batch" $extra \
    > "$WORK/logs/parse_${batch//:/_}.log" 2>&1
  tail -2 "$WORK/logs/parse_${batch//:/_}.log"
done < "$WORK/logs/batches.txt"
python - "$WORK/results" <<'EOF'
import glob, os, sys, pandas as pd
res = sys.argv[1]
parts = [pd.read_csv(p) for p in sorted(glob.glob(os.path.join(res, "format_batches", "*", "format_report.csv")))]
if parts:
    pd.concat(parts).drop_duplicates("file", keep="last").sort_values("file").to_csv(
        os.path.join(res, "format_report_kept_lines.csv"), index=False)
    print("format report of kept lines:", sum(len(p) for p in parts), "file rows")
EOF

echo "== features";  python -m pipeline.build_features --parquet "$WORK/data/parquet" > "$WORK/logs/features.log" 2>&1; tail -3 "$WORK/logs/features.log"
echo "== detector";  python -m pipeline.train_detector --parquet "$WORK/data/parquet" --results "$WORK/results" \
                       --models "$WORK/models" --valid-days "$VALID_DAYS" > "$WORK/logs/train.log" 2>&1; grep -E "^validation|ghost" "$WORK/logs/train.log" | head -8
echo "== checks";    python -m pipeline.validate invariance-pages --parquet "$WORK/data/parquet" --results "$WORK/results" > "$WORK/logs/invariance.log" 2>&1; sed -n "1,4p" "$WORK/logs/invariance.log"
python -m pipeline.validate injection --parquet "$WORK/data/parquet" --results "$WORK/results" --models "$WORK/models" > "$WORK/logs/inject.log" 2>&1; grep -A13 "^shape" "$WORK/logs/inject.log" || true
echo "== flags";     python -m pipeline.flag_anomalies --parquet "$WORK/data/parquet" --pages "$WORK/data/city_pages_all.csv" --results "$WORK/results" | sed -n "1,5p"
echo "== breakdown"; python -m pipeline.breakdown --results "$WORK/results" --pages "$WORK/data/city_pages_all.csv" | tail -12
echo "== trends";    python -m pipeline.trends --parquet "$WORK/data/parquet" --results "$WORK/results" | tail -14
