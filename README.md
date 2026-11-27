# Ghost Readers

**English** | [中文](README.zh-CN.md)

How much of Wikipedia's "human" traffic to city, neighborhood and landmark pages is actually undetected bots?

Course project for the NYU Big Data class, fall 2026. Team: Kevin Lin, Haozheng Liu, Haoyi Liu.

**Status (last update Nov 19, 2026):** the week-1 data audit is done. The Spark pipeline and the bot detector are not in this repo yet. Final presentation: Dec 10, 2026. The dated work log is in [PROGRESS.md](PROGRESS.md).

## Background

Researchers use daily pageviews of Wikipedia city articles as a measure of tourist interest. Alis et al. (2015) used them to nowcast UK outbound tourism, Khadivi and Ramakrishnan (2016) to forecast tourism demand in Hawaii, and Donovan et al. (2017) found that city pageviews correlate with official tourism indicators in later periods. Eustache and Favier (2026) matched Accor hotel room-nights to Wikipedia traffic for 704 French cities, 2018–2025. These studies count the views Wikimedia labels `user`, meaning human.

Wikimedia's bot filter decides that label, and it misses some bots:

- In Phabricator task T238357, Wikimedia engineers wrote that bot traffic, then measured at about 20%, was probably 5–8% higher overall.
- Wikimedia added a second bot label, `automated`, to the Pageviews API on 2020-04-29. Self-declared crawlers are labeled `spider`.
- Around May 2025, Wikimedia saw unusually high "human" traffic, mostly from Brazil. It updated its bot detection, reclassified March–August 2025, and reported human pageviews about 8% lower than in the same months of 2024 (Diff, Oct 17, 2025).

We found no prior work that measures bot contamination on city pages specifically.

## What we found so far

### 1. The public data no longer has the old labels for March–August 2025

`check_relabel.py` downloaded the full public dump for May 25, 2025 (`pageviews-20250525-user.bz2`, 617 MB), the peak day of the Brazil wave. It summed `user` views for 10 city pages and compared them with the Pageviews API for the same day. All 10 pages match exactly ([`results/dump_vs_api_2025-05-25.csv`](results/dump_vs_api_2025-05-25.csv)).

The file dates explain why. Every daily file for Mar 21 – Aug 28, 2025 was rewritten between Sep 26 and Oct 7, 2025. The file for Mar 20, 2025 was written on Mar 21, 2025; the file for Mar 21 was written on Sep 26, 2025.

The original plan was to compare old and new labels on the same traffic. Public data cannot support that comparison.

### 2. Wikimedia rewrites public files in batches

Outside these batches, a daily file is written 1–2 days after its data date. We found five batches since 2024 ([`results/dump_regeneration_windows.csv`](results/dump_regeneration_windows.csv)):

| Data dates | Files rewritten |
|---|---|
| Jul 5 – Dec 4, 2024 | Jan 2025 |
| Mar 21 – Aug 28, 2025 | Sep 26 – Oct 7, 2025 |
| Dec 1 – 31, 2025 | Apr 2026 |
| Jan 1 – Apr 6, 2026 | May 2026 |
| Jun 20 – Sep 7, 2026 | Nov 2026 |

The `user` count for a given day therefore depends on when you download it. Record the `Last-Modified` date of every file you use.

### 3. The automated share more than doubled in the rewritten window

![Monthly share of Wikipedia pageviews labeled automated, Jan 2024 – Oct 2026](results/fig_automated_share_monthly.png)

- All Wikipedia projects: 13.5% in March 2025, 28.9% in May 2025. Since September 2025 the share has stayed between 18.5% and 43.0%; October 2026 is the highest month in the series.
- Portuguese Wikipedia: 8.6% in March 2025, 43.8% in August 2025.
- Across the start of the rewrite (Mar 21, 2025), the all-projects share rose from 11.8% in the 14 days before to 17.0% in the 14 days after ([`results/rewrite_boundary_test.csv`](results/rewrite_boundary_test.csv)). We cannot yet separate the effect of the new detector from real growth in bot traffic.

Automated share here and below is automated / (user + automated). Spider views are excluded.

### 4. City pages on the peak day

May 25, 2025, new labels ([`results/api_city_pages_2025-05-25.csv`](results/api_city_pages_2025-05-25.csv)):

| Page | Human | Automated | Automated share |
|---|---:|---:|---:|
| en: New York City | 13,038 | 3,610 | 21.7% |
| pt: Brasília | 452 | 109 | 19.4% |
| pt: Rio de Janeiro | 957 | 229 | 19.3% |
| pt: São Paulo | 1,251 | 276 | 18.1% |
| en: São Paulo | 2,354 | 468 | 16.6% |
| en: Paris | 5,237 | 775 | 12.9% |
| pt: Lisboa | 461 | 65 | 12.4% |
| en: London | 8,116 | 1,119 | 12.1% |
| en: Tokyo | 5,415 | 632 | 10.5% |
| pt: Salvador | 49 | 5 | 9.3% |

From Jan 1 to Mar 20, 2025 (old labels), four of the five Portuguese pages had automated shares of 3.4–4.1%. Comparing that period with Mar 21 – Aug 28, 2025 ([`results/city_pages_by_period.csv`](results/city_pages_by_period.csv)):

- pt São Paulo: 3.6% → 10.8%
- pt Rio de Janeiro: 3.4% → 12.8%
- pt Brasília: 3.4% → 14.3%
- en London: 5.0% → 11.1%
- en Tokyo went the other way: 15.6% → 9.8%

We picked these 10 pages by hand, so they show direction only. Salvador gets under 100 views a day, so its shares are noisy.

## Plan from here

Since the old labels are gone, the Nov 19 plan is:

1. Train a bot detector on the rewritten months, which carry the new labels.
2. Apply it to Jan 1 – Mar 20, 2025, which still carry the old labels, to estimate how many "human" views the old filter missed.
3. Treat Mar 20 vs. Mar 21, 2025 as a natural experiment: adjacent days, same season, different detector.
4. Validate the detector by injecting synthetic bot traffic and checking that it is caught.

## Repository layout

```
.
├── README.md              this file
├── README.zh-CN.md        Chinese version of this file
├── PROGRESS.md            dated work log: what we did and found on Nov 17 and Nov 19
├── check_relabel.py       dump vs. API check for 10 city pages on one day
├── fetch_week1.py         re-downloads the raw data behind results/
├── raw/                   large dump files; ignored by git (see raw/README.md)
└── results/               tables and the chart from week 1
```

## How to run the scripts

You need Python 3.8 or newer (standard library only) and direct internet access to `dumps.wikimedia.org` and `wikimedia.org`.

1. Clone the repo:

   ```
   git clone https://github.com/k4ju1/ghost-readers.git
   cd ghost-readers
   ```

2. Wikimedia asks every client to send a User-Agent with a contact address. Open `check_relabel.py` and `fetch_week1.py` and replace the email in `USER_AGENT` with your own.

3. Run what you need:

   | Command | What it does | Time and size | Output |
   |---|---|---|---|
   | `python check_relabel.py --headers-only` | Reads size and `Last-Modified` of the user and automated dump files for 6 dates | Seconds | `results/dump_last_modified.csv` |
   | `python check_relabel.py` | The above, then downloads the user dump for 2025-05-25, scans every row for the 10 city pages, and compares with the API | 617 MB download; about 5–15 min | `raw/pageviews-20250525-user.bz2`, `results/dump_vs_api_2025-05-25.csv` |
   | `python check_relabel.py --date YYYY-MM-DD` | Same check for another day | One user dump file | `results/dump_vs_api_YYYY-MM-DD.csv` |
   | `python fetch_week1.py` | Dump file dates for Jan 2024 – Oct 2026; daily user, automated and spider views from the API for all projects, en, pt and the 10 city pages | 73 small requests, no large downloads | `results/raw_week1/*.csv` |

`fetch_week1.py` writes three files to `results/raw_week1/`: `dump_file_dates.csv`, `api_aggregate_daily.csv` and `api_city_pages_daily.csv`. Commit them with the date you ran the script in the commit message. They are small, and Wikimedia may rewrite the numbers later.

## How the files in `results/` were made

| File | Contents | Made by |
|---|---|---|
| `dump_last_modified.csv` | Size and `Last-Modified` of the user and automated files for 6 dates | `check_relabel.py`, step 1 (Nov 19) |
| `dump_vs_api_2025-05-25.csv` | User views for the 10 pages: dump, API, difference | `check_relabel.py`, full run (Nov 19) |
| `api_city_pages_2025-05-25.csv` | User and automated views and automated share for the 10 pages on 2025-05-25 | Pulled from the API by hand (Nov 19); no script in the repo |
| `monthly_agent_share.csv` | Mean daily user and automated views (millions) and automated share per month, Jan 2024 – Oct 2026; all projects, en, pt | Computed Nov 17; aggregation code not in the repo |
| `city_pages_by_period.csv` | User views per day and automated share for the 10 pages in five periods | Computed Nov 17; aggregation code not in the repo |
| `rewrite_boundary_test.csv` | Automated share 14 days before vs. after Mar 21 and Aug 28, 2025 | Computed Nov 17; aggregation code not in the repo |
| `dump_regeneration_windows.csv` | Runs of data dates whose files were rewritten later, and when | Computed Nov 17 from the dump directory listings; code not in the repo |
| `fig_automated_share_monthly.png` | Chart of `monthly_agent_share.csv` with the rewrite windows shaded | Made Nov 17; code not in the repo |

The Nov 17 tables came from the same API endpoints and directory listings that `fetch_week1.py` downloads, but the code that aggregated them was not saved. What the files themselves confirm:

- Automated share = automated / (user + automated), spider excluded. This matches every row of `api_city_pages_2025-05-25.csv` exactly and every row of `monthly_agent_share.csv` within rounding. The Portuguese rows differ by up to 0.6 points because their view columns are rounded to 0.1 million.
- Still unknown: whether the period shares in `city_pages_by_period.csv` are ratios of summed views or averages of daily shares, and how many days between data date and `Last-Modified` counted as "rewritten" in `dump_regeneration_windows.csv`.

The first item in Next steps is to rebuild these tables with a script.

## Data notes

- **Dump format.** Each daily file (`pageviews-YYYYMMDD-user.bz2`, `...-automated.bz2`) is bzip2 text, one row per wiki, page and access method. A row is `wiki title page_id access daily_total hourly_counts`, separated by spaces. Some rows have no `page_id` and only 5 fields, so `check_relabel.py` reads the numeric fields by position from the right. In `hourly_counts`, hours are encoded as letters (A = 0 through X = 23).
- **Names.** Wiki codes look like `pt.wikipedia` in both the dump and the API. Titles use underscores (`São_Paulo`), and the API needs them URL-encoded.
- **Rewrites.** See finding 2. A number is only reproducible together with the file's `Last-Modified` date.
- **Small pages.** Pages with under about 100 views a day, such as pt Salvador, give noisy shares.
- **Open discrepancy.** `dump_regeneration_windows.csv` gives the rewrite of the first 2025 block as Sep 27–30, while the Nov 19 entry in PROGRESS.md says the Mar 21 file was written on Sep 26. Check against `results/raw_week1/dump_file_dates.csv` after running `fetch_week1.py`.

## Next steps

Nothing in this repo is dated after Nov 19, 2026. The target dates below are from the Nov 19 plan. If you did any of this outside the repo, add the code here and a dated entry to PROGRESS.md.

- [ ] Write `analyze_week1.py`: rebuild every Nov 17 table and the chart in `results/` from `results/raw_week1/`, check the numbers against the current files, and settle the definitions listed above.
- [ ] Build the list of city, neighborhood and landmark pages from Wikidata (target Nov 18–23).
- [ ] Download the user and automated dumps for Mar 14–27, 2025 into `raw/` (target Nov 18–23). User files are about 0.5–0.6 GB a day; automated files were 0.2–0.9 GB in the files we checked.
- [ ] Spark pipeline: parse the dumps, write Parquet, join on `page_id`, build hourly features (target Nov 24–30).
- [ ] Detector, validation with injected synthetic bot traffic, comparison of city rankings before and after correction (target Dec 1–6).
- [ ] Figures, slides, final presentation (Dec 7–10).
- [ ] Check whether the Internet Archive kept the original March–August 2025 dump files. If it did, the old-vs-new comparison becomes possible.
- [ ] Possible second case: Phabricator task T413027 reports inflated "user" traffic since November 2025, much of it from Vietnam through a residential proxy provider used by scrapers. Its timing overlaps the data dates of two rewrite batches in finding 2 (Dec 2025 and Jan 1 – Apr 6, 2026).

## Sources

Accessed Nov 27, 2026.

- Wikimedia Foundation. "New user trends on Wikipedia." *Diff*, Oct 17, 2025. <https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/>
- Wikimedia Phabricator. T238357 (high-volume bot spike detection). <https://phabricator.wikimedia.org/T238357>
- Wikimedia Phabricator. T413027, "Inflated user traffic since November 2025." <https://phabricator.wikimedia.org/T413027>
- Wikimedia Analytics API changelog (2020-04-29: automated agent type). <https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/changelog.html>
- Wikimedia Analytics API, page views and agent types. <https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/page-views.html>
- Pageview dumps (`pageview_complete`) and readme. <https://dumps.wikimedia.org/other/pageview_complete/readme.html>
- Alis, C. M., Letchford, A., Moat, H. S., & Preis, T. (2015). Estimating tourism statistics with Wikipedia page views. *WebSci '15*, Oxford. <https://doi.org/10.1145/2786451.2786925> (open copy: <https://core.ac.uk/download/42623097.pdf>)
- Khadivi, P., & Ramakrishnan, N. (2016). Wikipedia in the tourism industry: Forecasting demand and modeling usage behavior. *Proceedings of the AAAI Conference on Artificial Intelligence*, 30(2), 4016–4021. <https://doi.org/10.1609/aaai.v30i2.19078>
- Donovan, C., Flaherty, E. T., & Quinn Healy, E. (2017). Using big data from Wikipedia page views for official tourism statistics. *Statistical Journal of the IAOS*, 33(4), 997–1003. <https://content.iospress.com/articles/statistical-journal-of-the-iaos/sji160320>
- Eustache, L., & Favier, P. (Jul 20, 2026). Behind the content: Wikipedia mobile views and tourism activity. Université Paris-Dauphine, ACSS-DIG blog. <https://acss-dig.psl.eu/blog/behind-the-content-wikipedia-mobile-views-and-tourism-activity>
