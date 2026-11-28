#!/usr/bin/env bash
# Parse dumps one day at a time, for machines with few cores.
#
# Spark's built-in bzip2 reader is pure Java and slow. On 2 cores, one full
# pass over the 617 MB file for 2025-05-25 took about 5.5 minutes, while
# lbzip2 (native, multi-threaded) decompressed it in 36 seconds. So this
# script decompresses each day with lbzip2, lets Spark read the plain text,
# and deletes the text before moving to the next day (a day is about 6-7 GB
# of text).
#
# Usage, from the repository root:
#   bash pipeline/parse_daywise.sh 2025-03-14:2025-03-27 [extra parse_dumps args]
# Environment: RAW_DIR (default raw), TEXT_DIR (default $TMPDIR/gr_text), PYTHON.
set -euo pipefail
DATES="$1"; shift || true
RAW="${RAW_DIR:-raw}"
TXT="${TEXT_DIR:-${TMPDIR:-/tmp}/gr_text}"
PY="${PYTHON:-python3}"
mkdir -p "$TXT"
command -v lbzip2 >/dev/null || { echo "lbzip2 not found: apt-get install lbzip2 (or conda install -c conda-forge lbzip2)"; exit 1; }

for d in $("$PY" -c "from pipeline.common import parse_dates_arg; print(' '.join(x.strftime('%Y%m%d') for x in parse_dates_arg('$DATES')))"); do
  iso="${d:0:4}-${d:4:2}-${d:6:2}"
  t0=$(date +%s)
  for a in user automated; do
    f="$RAW/pageviews-$d-$a.bz2"
    if [ -f "$f" ]; then lbzip2 -dc "$f" > "$TXT/pageviews-$d-$a.txt"; else echo "missing $f"; fi
  done
  "$PY" -m pipeline.parse_dumps --dates "$iso" --raw-dir "$TXT" --suffix .txt \
        --manifest "$RAW/manifest.csv" "$@"
  rm -f "$TXT"/pageviews-"$d"-*.txt
  echo "== $iso done in $(( $(date +%s) - t0 )) s"
done
