#!/usr/bin/env bash
# Run the whole pipeline on fake dumps with known hidden bots (no internet needed).
# Usage, from the repository root:  bash tests/smoke_test.sh [/tmp/gr_fake]
# Takes about 3 minutes on a laptop. Needs: pip install -r requirements.txt, and Java 11+.
set -euo pipefail
OUT="${1:-/tmp/gr_fake}"
export SPARK_DRIVER_MEMORY="${SPARK_DRIVER_MEMORY:-2g}"
rm -rf "$OUT"

echo "== 1/6 fake dumps"
python tests/make_fake_dumps.py --out "$OUT" --dates 2025-03-14:2025-03-27

echo "== 2/6 parse"
python -m pipeline.parse_dumps --dates 2025-03-14:2025-03-27 --raw-dir "$OUT/raw" \
  --pages "$OUT/data/city_pages.csv" --out "$OUT/data/parquet" --reports "$OUT/data/reports" > "$OUT/parse.log" 2>&1
tail -8 "$OUT/parse.log"

echo "== 3/6 features"
python -m pipeline.build_features --parquet "$OUT/data/parquet" 2>&1 | grep -E "regime|old|new|saved"

echo "== 4/6 detector"
python -m pipeline.train_detector --parquet "$OUT/data/parquet" --results "$OUT/results" \
  --models "$OUT/models" > "$OUT/train.log" 2>&1
grep -E "^validation" "$OUT/train.log"

echo "== 5/6 checks"
python -m pipeline.validate invariance-pages --parquet "$OUT/data/parquet" --results "$OUT/results" | sed -n "1,4p"
python -m pipeline.validate injection --parquet "$OUT/data/parquet" --results "$OUT/results" \
  --models "$OUT/models" --rates 0.1 0.2 > "$OUT/inject.log" 2>&1
grep -A7 "^shape" "$OUT/inject.log"

echo "== 6/6 compare with the truth"
python tests/check_truth.py "$OUT"
