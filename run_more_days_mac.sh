#!/usr/bin/env bash
# Ghost Readers scale-up on a Mac (same job as run_more_days_windows.bat).
#   1. Builds data/city_pages_v2.csv: city, landmark, neighborhood, transit pages.
#   2. Downloads the dump files for Jan 1 - May 31, 2025 (about 185 GB in total)
#      and keeps only the lines of listed pages in filtered/. Each raw file is
#      deleted once it is filtered (--delete-raw), so only a few GB are on disk
#      at a time; raw/manifest.csv keeps each file's size, date and SHA-256.
#   3. Packs filtered/ into _transfer/filtered_partNN.tar.
# Takes about 6 hours, mostly downloading. If it stops, run it again: finished
# files are skipped.
#
# Usage, in Terminal, from the repository folder:
#   caffeinate -dims bash run_more_days_mac.sh
# (caffeinate keeps the Mac awake while the script runs.)
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p logs data

PY=""
for c in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo "Python 3.8 or newer was not found. Install it with:  xcode-select --install"
  exit 1
fi
echo "Using Python: $PY ($("$PY" --version 2>&1))"

# HTTPS check: python.org installers need their certificates installed first.
if ! "$PY" -c "import urllib.request; urllib.request.urlopen('https://dumps.wikimedia.org/other/pageview_complete/', timeout=30)" 2>logs/https_check.log; then
  echo "Python cannot open https://dumps.wikimedia.org (see logs/https_check.log)."
  if grep -q CERTIFICATE_VERIFY_FAILED logs/https_check.log; then
    echo "Fix: open Finder > Applications > Python 3.x and double-click 'Install Certificates.command', then run this again."
  fi
  exit 1
fi

free_gb=$(df -g . | awk 'NR==2 {print $4}')
echo "Free disk space here: ${free_gb} GB (needs about 25 GB)"
if [ "${free_gb:-0}" -lt 25 ]; then
  echo "Not enough free space. Free up some space or run from an external drive."
  exit 1
fi

if [ ! -f logs/city_pages_v2.done ]; then
  echo
  echo "[1/2] Querying Wikidata for city, landmark, neighborhood and transit pages..."
  "$PY" -u -m pipeline.city_pages --wikis en,pt,es,fr,de \
    --types city,landmark,neighborhood,transit --out data/city_pages_v2.csv 2>&1 | tee logs/city_pages_v2.log
  grep -q "saved" logs/city_pages_v2.log && echo done > logs/city_pages_v2.done
fi

echo
echo "[2/2] Downloading and filtering Jan 1 - May 31, 2025. Progress is also in logs/prefilter.log"
"$PY" -u -m pipeline.prefilter_dumps --delete-raw \
  --pages data/city_pages.csv,data/city_pages_v2.csv \
  --dates 2025-03-14:2025-03-27,2025-03-28:2025-05-31,2025-03-13:2025-01-01
status=$?
echo
if [ $status -eq 0 ]; then
  echo "Finished. Tell Claude \"done\". The files to send are in $(pwd)/_transfer"
else
  echo "Some files failed. Run the same command again to retry them."
fi
