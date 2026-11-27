# raw/

Large Wikimedia dump files go here. Git ignores everything in this folder except this note, because each daily file is 0.2–0.9 GB and GitHub rejects files over 100 MB.

## What was here on Nov 19, 2026

| File | Size | Source |
|---|---|---|
| `pageviews-20250525-user.bz2` | 617 MB | <https://dumps.wikimedia.org/other/pageview_complete/2025/2025-05/pageviews-20250525-user.bz2> (Last-Modified: Mon, 29 Sep 2025 23:57:46 GMT) |

## How to get it again

```
python check_relabel.py
```

The script downloads the file into this folder and skips the download if the file is already here. Any other day follows the same URL pattern:

```
https://dumps.wikimedia.org/other/pageview_complete/YYYY/YYYY-MM/pageviews-YYYYMMDD-{user|automated}.bz2
```

Wikimedia rewrites these files from time to time (see the main README), so a file you download today may differ from the one we used. Record the `Last-Modified` header of every file you put here; `python check_relabel.py --headers-only` prints it for the dates in `HEADER_DATES`.
