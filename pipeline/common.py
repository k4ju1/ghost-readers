"""Settings and small helpers shared by every pipeline step.

Change dates and paths here, not inside the step scripts.
"""
import datetime as dt
import re

# Wikimedia asks every client for a User-Agent with a contact address.
# Replace the address with your own before downloading anything.
USER_AGENT = "GhostReaders-NYU-BigData-class/0.2 (contact: kl5975@nyu.edu)"

DUMP_BASE = "https://dumps.wikimedia.org/other/pageview_complete"
WDQS_URL = "https://query.wikidata.org/sparql"

# Label regimes (see README, finding 2, and results/dump_regeneration_windows.csv).
# Files up to Mar 20, 2025 still carry the labels of the OLD bot filter.
# Files for Mar 21 - Aug 28, 2025 were rewritten in Sep-Oct 2025 with the NEW filter.
# Later dates went through other rewrite batches, so we keep them apart ("other").
OLD_LABEL_LAST_DAY = dt.date(2025, 3, 20)
NEW_LABEL_FIRST_DAY = dt.date(2025, 3, 21)
NEW_LABEL_LAST_DAY = dt.date(2025, 8, 28)

AGENTS = ("user", "automated")
ACCESS_VALUES = ("desktop", "mobile-web", "mobile-app")

# File name of a daily dump, as published by Wikimedia.
DUMP_NAME_RE = re.compile(r"pageviews-(\d{8})-(user|automated|spider)\.bz2$")

# Bump this when the parser changes, so every Parquet row says which parser wrote it.
PARSER_VERSION = "pvc-v3"


def parse_date(text):
    """'2025-03-21' or '20250321' -> date."""
    text = text.replace("-", "")
    return dt.date(int(text[:4]), int(text[4:6]), int(text[6:8]))


def date_range(start, end):
    """Inclusive list of dates from start to end ('YYYY-MM-DD' or date)."""
    if isinstance(start, str):
        start = parse_date(start)
    if isinstance(end, str):
        end = parse_date(end)
    days = (end - start).days
    return [start + dt.timedelta(days=i) for i in range(days + 1)]


def parse_dates_arg(text):
    """'2025-03-14:2025-03-27' or '2025-03-14,2025-04-01' -> list of dates."""
    out = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            a, b = part.split(":")
            out.extend(date_range(a, b))
        else:
            out.append(parse_date(part))
    return sorted(set(out))


def label_regime(date):
    """'old', 'new' or 'other' for a data date."""
    if date <= OLD_LABEL_LAST_DAY:
        return "old"
    if NEW_LABEL_FIRST_DAY <= date <= NEW_LABEL_LAST_DAY:
        return "new"
    return "other"


def dump_filename(date, agent):
    return f"pageviews-{date:%Y%m%d}-{agent}.bz2"


def dump_url(date, agent, base=DUMP_BASE):
    return f"{base}/{date:%Y}/{date:%Y-%m}/{dump_filename(date, agent)}"
