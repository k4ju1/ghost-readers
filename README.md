# Ghost Readers

**English** | [中文](README.zh-CN.md)

How much of Wikipedia's "human" traffic to city, neighborhood and landmark pages is actually undetected bots?

Course project for the NYU Big Data class, fall 2026. Team: Kevin Lin, Haozheng Liu, Haoyi Liu.

**Status (last update Nov 28, 2026):** the full pipeline has run on two weeks of real data (Mar 14–27, 2025: 28 dump files, 17.25 GB, 1.51 billion lines) for 18,880 city and landmark pages in five Wikipedias. First results are in findings 5–7 below. Next: train on more new-label days, including April–May 2025 when the Brazil bot wave peaked, score more old-label days (Jan 1 – Mar 13, 2025), and check the flagged pages by hand. Final presentation: Dec 10, 2026. The dated work log is in [PROGRESS.md](PROGRESS.md).

## Background

Researchers use daily pageviews of Wikipedia city articles as a measure of tourist interest. Alis et al. (2015) used them to nowcast UK outbound tourism, Khadivi and Ramakrishnan (2016) to forecast tourism demand in Hawaii, and Donovan et al. (2017) found that city pageviews correlate with official tourism indicators in later periods. Eustache and Favier (2026) matched Accor hotel room-nights to Wikipedia traffic for 704 French cities, 2018–2025. These studies count the views Wikimedia labels `user`, meaning human.

Wikimedia's bot filter decides that label, and it misses some bots:

- In Phabricator task T238357, Wikimedia engineers wrote that bot traffic, then measured at about 20%, was probably 5–8% higher overall.
- Wikimedia added a second bot label, `automated`, to the Pageviews API on 2020-04-29. Self-declared crawlers are labeled `spider`.
- Around May 2025, Wikimedia saw unusually high "human" traffic, mostly from Brazil. It updated its bot detection, reclassified March–August 2025, and reported human pageviews about 8% lower than in the same months of 2024 (Diff, Oct 17, 2025).
- In late June 2026 it improved bot detection again, with a new system called KAPOW, and reported that the changes lowered reported human pageviews (Diff, Nov 19, 2026).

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

### 5. The 2025 filter catches about 1.6% more of city-page "human" views

The detector was trained on Mar 21–27, 2025 (new labels) and applied to Mar 14–20 (old labels), for the 15,926 listed pages that had views ([`results/detector_metrics.json`](results/detector_metrics.json), [`results/ghost_by_wiki.csv`](results/ghost_by_wiki.csv)):

| Wikipedia | Reported human views, Mar 14–20 | Ghost views (net) | Share of reported human views |
|---|---:|---:|---:|
| Portuguese | 740,657 | 17,096 | 2.3% |
| English | 10,823,298 | 200,149 | 1.8% |
| Spanish | 1,415,943 | 12,597 | 0.9% |
| French | 1,056,504 | 7,145 | 0.7% |
| German | 1,666,147 | 10,009 | 0.6% |
| All five | 15,702,549 | 246,997 | 1.6% |

These numbers replace a first version (1.8% overall) that included views of 36 unrelated articles; see "Some titles carry another page's ID" under Data notes.

- Held-out days (Mar 26–27): weighted error of the predicted share 0.028, against 0.034 for the per-wiki baseline.
- Natural experiment: for 8,891 pages, the predicted share in the old-label week correlates 0.70 with the actual share in the first new-label week; the raw old-label share correlates 0.65.
- Within each wiki, city rankings barely change (Spearman 0.9995 or higher), but individual pages move: on English Wikipedia the largest move is 341 places.
- Portuguese pages come out highest, as expected from the Brazil wave, but mid-March 2025 is early in that wave; the automated share peaked in May. Training on April–May 2025 as well would teach the detector the bots of the peak; only days up to Mar 20, 2025 can be scored, because later days already carry the new labels.
- Injection test on real pages: the detector picks up 35–65% of injected burst traffic and 12–33% of flat traffic, and none of the traffic that copies the human daily rhythm ([`results/injection_test.csv`](results/injection_test.csv)).
- The most important features are desktop share, page size, correlation with the wiki's daily rhythm, and the wiki ([`results/feature_importance.csv`](results/feature_importance.csv)).

**By city size, page type and country** ([`results/ghost_by_size.csv`](results/ghost_by_size.csv), [`results/ghost_by_type.csv`](results/ghost_by_type.csv), [`results/ghost_by_country.csv`](results/ghost_by_country.csv); `pipeline/breakdown.py`). Shares are net ghost views over reported human views; the 95% intervals come from resampling pages.

| City population | Page entries | Ghost share | 95% interval |
|---|---:|---:|---|
| 100,000–250,000 | 7,669 | 2.0% | 1.8–2.2% |
| 250,000–500,000 | 3,402 | 1.6% | 1.3–2.0% |
| 500,000–1 million | 1,969 | 1.4% | 0.9–1.8% |
| 1–5 million | 2,157 | 1.1% | 0.6–1.5% |
| over 5 million | 691 | 1.7% | 1.4–2.0% |

- A page entry is one city in one language. Smaller cities have the highest share; the intervals of the smallest group and the 1–5 million group do not overlap.
- Page type: cities 1.6% (15,888 entries); landmarks 4.3% (interval 3.0–5.5%), but these are only 34 pages. Neighborhoods and transit stations are being added (Next steps).
- Countries with at least 20 page entries (98 countries): the highest shares are North Korea 5.1% (87 entries), China 3.7% (1,235), Angola 3.3%, the Philippines 3.2% and Japan 3.0%. Brazil is at 2.0%, India 1.8%, the United States 0.6% (interval −0.1–1.2%) and Germany 0.6%.

These are lower bounds: they count only what the 2025 filter would catch.

### 6. Some bots get past both filters

The detector cannot find bots the new filter also misses, so `pipeline/flag_anomalies.py` lists candidates with a rule that does not use Wikimedia's labels: at least 1,000 user views, at least 5 times the page's usual total, at least 5 times the same place's spike in other languages, and either an hourly curve that runs against the wiki's rhythm or a desktop share under half or over twice the page's usual share.

On Nov 28 we checked by hand the 15 pages flagged by the first version of the rule, which had only the hourly signal ([`results/manual_check.csv`](results/manual_check.csv)). For each page we looked at the API's daily user and automated views for Jan 2024 – Oct 2026, the edits on the spike day, the desktop share, and which title carried the views.

- **One flag was our own error.** en Ahuachapán, the clearest case in the first version of this README, was carrying the views of the article Mukbang. Our page-ID lookup had picked up Mukbang's ID from lines with the town's title. It is fixed (Data notes), and the town is no longer flagged.
- **5 pages: automated traffic labeled human, high confidence.** In 3 of them the spike went to an obscure redirect, not the article. "Education in Dublin" (a redirect to Dublin), "Cali, Diocese of" (to Cali) and "Waterford Parks" (to Allen, Texas) got 51,046, 35,029 and 19,957 user views in March 2025, and no more than 300 in any other month from Jan 2024 to Oct 2026. The other 2, en Preston and en Chandler, Arizona, had two-day bursts every 5 days through March 2025 that stopped in April.
- **8 pages: likely automated.** On English Wikipedia, Townsville, Lagos, Cartagena, Matsuyama, Naypyidaw, Odesa and Matamoros had spikes at 1–10% desktop share with 0 or 1 edits that day. On German Wikipedia, Dohuk got 1,065 views on Mar 18, 2025, 99% from desktop, against a median of 28 a day.
- **1 page unclear** (en Hassan): it had similar spikes in April–May 2024, and its desktop share is always low.
- **Real events look different.** Both of these pages usually get about 45% of their views from desktop. On Feb 2, 2025, the day Townsville ordered evacuations during the North Queensland floods, en Townsville had 34%. On Mar 28, 2025, the day of the Myanmar earthquake, en Naypyidaw had 40%. Their suspect spikes fell to 1% and 10%. We have not searched the news for every suspect spike; the patterns above do not fit news, but a mobile-only referral source cannot be ruled out for the 8 "likely" pages.

For 9 of the 14 pages, the unusual traffic appears only in March 2025 in the 34 months of API data. The API still labels it human.

The check also showed that the hourly signal missed the biggest suspect spikes. en Lagos on Mar 22, 2025 had 111,594 user views at 1% desktop, and its hourly curve followed the wiki's rhythm. So we added the desktop-share signal. With both signals the rule flags 57 page-days on 39 pages, holding 1.56% of all city-page user views in the two weeks: 42 page-days on English Wikipedia, 7 German, 4 Spanish, 2 French, 2 Portuguese. We chose the desktop signal by looking at the checked cases, so the 57 are candidates; only the 15 pages above have been checked.

### 7. Wikimedia relabeled again while we worked

Between Nov 17 and Nov 28, 2026, the API's numbers for July–October 2026 changed: across all projects, July went from 423.6 to 395.0 million user views a day, and the automated share from 33.6% to 38.1%. User plus automated stayed the same to within 0.1 million a day. The other 90 of 102 monthly figures, including all of 2024 and 2025, did not change. Both versions are kept: [`results/monthly_agent_share.csv`](results/monthly_agent_share.csv) (Nov 17) and [`results/monthly_agent_share_2026-11-28.csv`](results/monthly_agent_share_2026-11-28.csv).

## The model

### What it estimates

For every city page and every day that still carries the old labels (up to Mar 20, 2025), the model estimates how many views the old bot filter counted as human but the 2025 filter would have called automated. We call these **ghost views**. They are a lower bound on bots: the model only finds what the 2025 filter can find.

### Key idea: build features on what both label versions agree on

Wikimedia's relabel moved views from the `user` file to the `automated` file. It should not have changed how many views a page got in total (`user + automated`); check 2 below tests that. So:

```
new-label days (Mar 21, 2025 on):  features of total traffic --GBT--> automated share given by the NEW filter   (train)
old-label days (to Mar 20, 2025):  features of total traffic --GBT--> predicted NEW-filter automated share      (apply)
ghost views = predicted share x total views - automated views under the OLD filter
```

Every feature is computed from total traffic, so it means the same thing on old and new days. Only the target, `share_auto = automated / total`, depends on which filter wrote the labels. The model learns how the new filter labels traffic and applies that to days the new filter never saw.

### Features

One row per page and day. All 12 features come from that page's total hourly traffic (`pipeline/build_features.py`):

| Feature | What it measures | Bot pattern it targets |
|---|---|---|
| `profile_corr` | Correlation of the page's 24-hour curve with the wiki's average curve that day | No human daily rhythm |
| `hour_entropy` | How evenly views spread over 24 hours (1 = even) | Flat crawlers, or all-in-one-hour bursts |
| `max_hour_share` | Share of the day's views in the busiest hour | Single-hour bursts |
| `roughness` | Average hour-to-hour jump relative to the hourly mean | Bursty traffic |
| `active_hours` | Hours with at least one view | Bursts on small pages |
| `spike_ratio` | Today's total / median of the 3 days before and after | Sudden spikes |
| `cross_lang_ratio` | `spike_ratio` divided by the same place's spike ratio in other languages | Spike in one language only |
| `wiki_sync` | Share of the wiki's city pages whose busiest hour is the same hour | Many unrelated pages hit at once |
| `desktop_share` | Share of views from desktop | Crawlers are mostly desktop |
| `app_share` | Share of views from the mobile app | Bots rarely use the app |
| `log_total` | Size of the page that day | Different bot rates by page size |
| `dow` | Day of week | Weekly human rhythm |

These cover the signals in our proposal: daily rhythm, desktop vs. mobile, single-hour spikes, spikes shared by unrelated pages, and spikes in one language only.

### Model and training

- Spark MLlib gradient-boosted trees (`GBTRegressor`, depth 5, 80 trees), target `share_auto`, the wiki as a categorical input. Rows are weighted by √total, so big pages count more without drowning out small ones.
- Baseline: each wiki's average automated share on the training days.
- Time split: the last 2 new-label days are held out for validation; the final model is then refit on all new-label days.
- Outputs (`pipeline/train_detector.py`): ghost views per page and per wiki, city rankings before and after removing ghost views, feature importance, and all scores in `results/detector_metrics.json`.

### How we check it

1. **Held-out days.** Weighted error of the predicted share on the 2 held-out new-label days, compared with the baseline.
2. **The assumption.** If the relabel only moved views between files, `user` and `automated` jump at Mar 21 and Aug 29, 2025, but `user + automated` does not. `pipeline.validate invariance-api` tests this on daily API totals in minutes; `invariance-pages` tests it per city page. If the total does jump, the ghost estimate has to be corrected by that jump, and we report it.
3. **Natural experiment.** Mar 20 and 21, 2025 are adjacent days with different filters. For each page, the predicted new-filter share in the last old-label week should be close to the actual share in the first new-label week. The raw old-label share should not be.
4. **Injected bots.** We add fake bot traffic of known size to real new-label days in three shapes: flat over 24 hours, a burst in the quietest hour, and a copy of the human daily rhythm. We then measure how much of it the detector counts.
5. **Manual check (started Nov 28).** Flagged pages are checked by hand: the page's API history over several years, edits on the spike day, desktop share, and which title carried the views (finding 6). News searches so far cover only the two comparison events. The first 15 pages are done. Still to do: the new candidates from the desktop signal, and a random sample of the detector's top ghost pages, spread across languages and city sizes.

### Result on synthetic data

`tests/smoke_test.sh` builds fake dumps in the real format. They contain known "evasive" bots that only the new filter catches, plus the format quirks of real files. It then runs the whole pipeline (about 2 minutes). Results from Nov 28, 2026:

| Check | Result |
|---|---|
| Ghost share of reported human views, old-label week | true 7.02%, estimated 6.91% (net) |
| Page-level correlation, estimated vs. true ghost views | 0.989 (129 pages) |
| Held-out error of the share (weighted MAE) | 0.018, vs. 0.086 for the baseline |
| Natural experiment: correlation with next week's actual share | 0.88 for the prediction, −0.14 for the raw old-label share |
| Injected bots at 10% of traffic, share detected | burst 73%, flat 39%, human-like rhythm none (−8%) |

This shows the code computes what it should when the assumption holds. It does not show how well it works on real traffic. The fake bots are simpler than real ones, so real numbers will differ.

### First result on real data: the assumption holds at Mar 21, 2025

On Nov 28 we ran check 2 on Wikimedia's daily API totals for Jan 2024 – Oct 2026 ([`results/invariance_check_api.csv`](results/invariance_check_api.csv)). Jump from Mar 20 to Mar 21, 2025, and its robust z-score against the other days within 60 days (|z| above about 3 is unusual):

| Scope | `user` | `automated` | `user + automated` |
|---|---|---|---|
| All Wikipedia projects | −6.6% (z −1.7) | **+48.7% (z 3.4)** | −0.3% (z 0.0) |
| English Wikipedia | −4.9% (z −1.1) | **+46.8% (z 4.5)** | +0.1% (z 0.1) |
| Portuguese Wikipedia | −6.8% (z −1.0) | +15.6% (z 0.9) | −5.0% (z −0.7) |

- At the boundary the model relies on, automated views jumped by almost half while the sum of user and automated did not move. So the relabel moved views between the two files, as the model assumes. Portuguese Wikipedia is noisier day to day, so there the jump is not distinguishable from noise.
- At the end of the 2025 rewrite (Aug 29), the sum fell 6.6% across all projects (z −1.8) and 7.9% on English Wikipedia (z −2.6), driven by fewer automated views. That is not a clean relabel signature. The model does not use this boundary, but we report it.
- At Jun 20, 2026, where the 2026 rewrite batch starts, `user` dipped 6.7% (z −1.8) and `automated` rose 9.9% (z 1.3) across all projects. That is in the direction of a relabel, but neither is clearly outside normal day-to-day noise.
- The browser read (3:30 pm) matched all 102 monthly figures of the Nov 17 pull. The download made by `fetch_week1.py` an hour later showed July–October 2026 relabeled (finding 7); the boundaries above come out the same in both, except the Sep 8, 2026 edge, where only the split between user and automated changed.

The first run used a JavaScript port of `pipeline.validate invariance-api` in a browser. The committed file is the Python version, run on the raw daily data that `fetch_week1.py` saved on Nov 28 ([`results/raw_week1/`](results/raw_week1/)); for Mar 21, 2025 the two agree to within rounding.

### Limits

- **Lower bound.** Ghost views only count bots the 2025 filter would catch.
- **Only known bot types.** The detector learns from what the new filter labeled. Bots that look like nothing in the training days, or that copy the human daily rhythm, are not found (injection test). Tree models also do not extrapolate beyond the training range.
- **The assumption.** The estimate relies on `user + automated` staying the same through the relabel. Check 2 tests this; we report the result either way.
- **Traffic changes too.** Bot traffic itself grew in spring 2025. Training and scoring on adjacent weeks (Mar 14–20 vs. Mar 21–27) keeps that small.
- **Granularity.** The dumps give hourly counts per page, not individual requests or IP addresses.

## When labels or formats change

Danny asked what we do if new labels, or changes in format, make new data look different from old data. This section is our answer. Timeline compiled by Haoyi, checked against the sources on Nov 28, 2026.

### Timeline: Wikimedia's bot-label changes

| When | Change | Announced | What we see in the dump files |
|---|---|---|---|
| Apr 29, 2020 | `automated` label added to the Pageviews API, for automated traffic that does not declare itself | Analytics API changelog | Before our study period |
| 2025 (unusual "human" traffic noticed around May) | Bot detection updated; March–August 2025 traffic reclassified | Diff, Oct 17, 2025 | Files for Mar 21 – Aug 28, 2025 rewritten Sep 26 – Oct 7, 2025, **before** the post |
| Late June 2026 | Detection improved again; new system called KAPOW (the post does not say which of its updates introduced KAPOW) | Diff, Nov 19, 2026 | Files for Jun 20 – Sep 7, 2026 rewritten in Nov 2026. We saw this on Nov 17, **two days before** the post. That these are the same change is our inference from the timing; the daily totals show only a small, not clearly significant shift from `user` to `automated` at Jun 20. |

The other three rewrite batches we found (data for Jul 5 – Dec 4, 2024; Dec 2025; Jan 1 – Apr 6, 2026; see finding 2) match none of these announcements.

What Wikimedia itself says:

- Its bot detection applies different rules at different points in time, so the data must be interpreted with care (Diff, Oct 2025).
- KAPOW cannot be applied to data more than 90 days old, because detailed logs are discarded, so earlier periods cannot be consistently reclassified. It advises against direct year-over-year comparisons and asks readers to separate changes in measurement from changes in reader behavior (Diff, Nov 2026).

### Our answer

> Wikipedia's labels have already changed under our data. Wikimedia added the `automated` label in April 2020. In 2025 it updated its bot detection and reclassified March–August 2025 traffic (announced October 17, 2025). It improved detection again in late June 2026, introducing a new system called KAPOW (announced November 19, 2026). Wikimedia itself says its bot rules differ across periods and advises against direct year-over-year comparisons.
>
> Announcements alone are not enough. Our file-date audit found five batches of rewritten files since 2024, and only two match these announcements. In both 2025 and 2026 the files changed before the announcement; we saw the rewrite of June 20 – September 7, 2026 data on November 17, two days before Wikimedia's post. So we detect changes from the data itself:
>
> 1. **Detect.** A manifest records each file's Last-Modified date, size and checksum, and a check before every run flags any file that changed on the server. Every line is checked for format; lines that fail are quarantined and counted per file, so a new format shows up as a jump.
> 2. **Keep every version.** We never overwrite a file. Every row records its file's snapshot date and parser version.
> 3. **Never mix label regimes.** Each day is tagged with the detector that labeled it. We train within one regime and compare regimes only through our model.
> 4. **Translate instead of assuming.** Relabeling moves views between "user" and "automated" but should not change their sum. Our model's features use that sum, so the model learns the new labels and applies them to old-label days. We test this assumption at every boundary and report the result.
>
> When a change is detected, we download the new version, rerun the format and invariance checks, retrain on the newest regime, and report results per regime. Our results do not assume the data stays the same: every number can be traced to the file version and label regime it came from.

**For the presentation (about 30 seconds):** "Wikimedia changed its bot labels three times, and in both recent cases the files changed before the announcement. So we don't wait for announcements. Our pipeline checks every file's version and format before each run, keeps old versions, never mixes label regimes, and translates old labels into new ones with a model built on total traffic, which both label versions agree on."

On Nov 28, while the pipeline was running, the API's numbers for July–October 2026 changed again (finding 7). The two API pulls of that day, an hour apart, disagreed; the daily data is kept with its download date, and the sum of user and automated was unchanged, as the model assumes.

### What the pipeline does, by type of change

| Change | Where we saw it | What the pipeline does |
|---|---|---|
| Labels redefined | Mar 21 – Aug 28, 2025 relabeled by a new bot filter; again from late June 2026 | Every page-day carries a `regime` (old / new / other). The model trains within one regime and never mixes them. Features are built on total traffic, which both regimes agree on, so the model can translate old labels into new ones. |
| Files rewritten without notice | Five rewrite batches since 2024 (finding 2) | `raw/manifest.csv` records each file's `Last-Modified`, size and SHA-256. `fetch_dumps --check-only` exits with code 3 if any file changed on the server. A changed file is downloaded again and the old copy is kept. Every Parquet row carries its file's snapshot date. |
| Format quirks and new values | On the first real file, the format report flagged 5.6 million lines (10.4%) whose `page_id` is the string `null`, a case the old readme does not describe; many lines titled `-`; redirect titles; the `automated` label itself was added in 2020 | Every line is checked (field count, access value, numbers, hourly code). Failing lines go to a quarantine table, never silently dropped. `results/format_report.csv` counts each kind of line per file, so a new kind shows up as a jump; that is how we caught the `null` page IDs and fixed the parser (version `pvc-v2`). Pages are joined on `page_id`, not title. Every row records the `parser_version`. The manual check caught a quirk that passes every format check: lines whose title is one article and whose page ID is another. Parser `pvc-v3` handles it, and `fix_id_map.py` repairs older output. |

## Runbook: run the pipeline on real data

Run on Linux, macOS, WSL or Google Colab ([`notebooks/run_on_colab.ipynb`](notebooks/run_on_colab.ipynb) does every step below). On plain Windows, Spark needs Hadoop's `winutils` to write Parquet, so use WSL or Colab. You need Python 3.9 or newer, Java 11 or newer, and `pip install -r requirements.txt`. Put your own email in `USER_AGENT` in `pipeline/common.py`.

| Step | Command | Output |
|---|---|---|
| 1. Test the setup (about 2 min, no internet) | `bash tests/smoke_test.sh` | Ends with `PASS` |
| 2. First real check of the assumption (minutes) | `python fetch_week1.py` then `python -m pipeline.validate invariance-api` | `results/invariance_check_api.csv` |
| 3. City page list | `python -m pipeline.city_pages` (or `cp data/city_pages_seed.csv data/city_pages.csv` for the 10 week-1 pages) | `data/city_pages.csv` |
| 4. Download Mar 14–27, 2025 | `python -m pipeline.fetch_dumps --dates 2025-03-14:2025-03-27` | `raw/*.bz2`, `raw/manifest.csv` |
| 5. Parse | `python -m pipeline.parse_dumps --dates 2025-03-14:2025-03-27`, or on a machine with few cores `bash pipeline/parse_daywise.sh 2025-03-14:2025-03-27` | `data/parquet/pageviews`, `results/format_report.csv` |
| 6. Features | `python -m pipeline.build_features` | `data/parquet/page_day` |
| 7. Detector | `python -m pipeline.train_detector` | `results/detector_metrics.json`, `results/ghost_by_*.csv`, `results/ranking_change.csv` |
| 8. Checks | `python -m pipeline.validate invariance-pages` and `python -m pipeline.validate injection` | `results/invariance_check_pages.csv`, `results/injection_test.csv` |
| 8b. Breakdown and trends | `python -m pipeline.breakdown` and `python -m pipeline.trends` | `results/ghost_by_*.csv`, `results/trend_*.csv`, `results/fig_trend_boundary.png` |
| 9. Save | Commit `results/`, `data/city_pages.csv`, `raw/manifest.csv`; add a dated entry to PROGRESS.md | |

Size and time:

- The 28 files for Mar 14–27, 2025 are roughly 13 GB. This is an estimate from the file sizes in `results/dump_last_modified.csv`.
- Spark's own bzip2 reader is slow on few cores: on 2 cores one pass over the 617 MB file for May 25, 2025 took about 5.5 minutes. `lbzip2` decompressed the same file in 36 seconds, and Spark then parsed the 3.5 GB of text in 5 minutes, including the one-time page ID lookup. `pipeline/parse_daywise.sh` does this one day at a time and deletes the text afterwards. The parser reads each file once.
- On Windows, `run_downloads_windows.bat` runs steps 2–4 (standard library only): double-click it. Spark is easier to run on Linux, WSL or Colab.
- To scale up, add more new-label days for training (for example every 7th day from April to August) and more old-label days to score (Jan 1 – Mar 13, 2025). On NYU HPC, set `SPARK_MASTER` and `SPARK_DRIVER_MEMORY` for the node.

## Week-1 scripts

The two scripts from week 1 use only the Python standard library. Before running them, replace the email in their `USER_AGENT` with your own.

| Command | What it does | Time and size | Output |
|---|---|---|---|
| `python check_relabel.py --headers-only` | Reads size and `Last-Modified` of the user and automated dump files for 6 dates | Seconds | `results/dump_last_modified.csv` |
| `python check_relabel.py` | The above, then downloads the user dump for 2025-05-25, scans every row for the 10 city pages, and compares with the API | 617 MB download; about 5–15 min | `raw/pageviews-20250525-user.bz2`, `results/dump_vs_api_2025-05-25.csv` |
| `python check_relabel.py --date YYYY-MM-DD` | Same check for another day | One user dump file | `results/dump_vs_api_YYYY-MM-DD.csv` |
| `python fetch_week1.py` | Dump file dates for Jan 2024 – Oct 2026; daily user, automated and spider views from the API for all projects, en, pt and the 10 city pages | 73 small requests, no large downloads | `results/raw_week1/*.csv` |

`fetch_week1.py` writes three files to `results/raw_week1/`: `dump_file_dates.csv`, `api_aggregate_daily.csv` and `api_city_pages_daily.csv`. Commit them with the date you ran the script in the commit message. They are small, and Wikimedia may rewrite the numbers later.

## Repository layout

```
.
├── README.md / README.zh-CN.md   this file, in English and Chinese
├── PROGRESS.md                   dated work log
├── requirements.txt              Python packages for the Spark pipeline
├── check_relabel.py              week 1: dump vs. API check for 10 city pages on one day
├── fetch_week1.py                week 1: daily API counts and dump file dates
├── pipeline/
│   ├── common.py                 dates of the label regimes, User-Agent, file names
│   ├── fetch_dumps.py            download dumps; manifest of file versions; change check
│   ├── city_pages.py             city and landmark pages from Wikidata
│   ├── parse_dumps.py            Spark: parse, check format, quarantine, keep city pages
│   ├── parse_daywise.sh          lbzip2 + Spark, one day at a time, for few-core machines
│   ├── fix_id_map.py             repair Parquet from parser v1/v2 (one page ID per title)
│   ├── build_features.py         Spark: one row per page and day, 12 features
│   ├── train_detector.py         Spark MLlib: train on new labels, score old-label days
│   ├── validate.py               invariance checks and bot injection test
│   ├── flag_anomalies.py         bots both filters missed: rule-based candidates
│   ├── breakdown.py              ghost share by city size, page type and country
│   ├── trends.py                 daily automated share and weekly rankings, before vs. after correction
│   └── prefilter_dumps.py        laptop side: download, count every line, keep listed pages only
├── run_downloads_windows.bat     Windows: double-click to download steps 2-4
├── run_city_pages_windows.bat    Windows: double-click to rebuild data/city_pages.csv
├── tests/                        fake dumps with known bots; end-to-end smoke test
├── notebooks/run_on_colab.ipynb  the runbook as a Colab notebook
├── data/city_pages.csv           18,880 city and landmark pages (Wikidata, Nov 28)
├── data/city_pages_seed.csv      the 10 week-1 pages, for a quick first run
├── raw/                          dump files (ignored by git) and manifest.csv (kept)
└── results/                      tables and charts
```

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
| `invariance_check_api.csv` | Jump in user, automated, their sum, and all agents at 4 rewrite edges; all projects, en, pt | `pipeline.validate invariance-api` on `raw_week1/` (Nov 28) |
| `raw_week1/*.csv` | Daily API counts by agent (all projects, en, pt, 10 city pages) and dump file dates, Jan 2024 – Oct 2026 | `fetch_week1.py`, run Nov 28 on Kevin's laptop |
| `monthly_agent_share_2026-11-28.csv` | Same as `monthly_agent_share.csv`, from the Nov 28 download | Computed from `raw_week1/` (Nov 28) |
| `format_report.csv` | Per dump file: lines, null page IDs, `-` titles, access values, failed checks, total views | `parse_dumps.py` on Mar 14–27, 2025 (Nov 28) |
| `detector_metrics.json`, `feature_importance.csv`, `ghost_by_page.csv`, `ghost_by_wiki.csv`, `ranking_change.csv`, `boundary_consistency.csv` | Detector scores and ghost-view estimates | `train_detector.py` (Nov 28, rerun after the page-ID fix) |
| `invariance_check_pages.csv`, `injection_test.csv` | Page-level invariance check; injection test | `validate.py` (Nov 28) |
| `anomaly_flags.csv` | Page-days that look like bots both filters missed, with the signal that fired | `flag_anomalies.py` (Nov 28, after the manual check) |
| `manual_check.csv` | Verdict and evidence for the 15 pages flagged by the first rule, plus 2 real news spikes for comparison | Checked by hand in the API and edit histories (Nov 28) |

The Nov 17 tables came from the same API endpoints and directory listings that `fetch_week1.py` downloads, but the code that aggregated them was not saved. What the files themselves confirm:

- Automated share = automated / (user + automated), spider excluded. This matches every row of `api_city_pages_2025-05-25.csv` exactly and every row of `monthly_agent_share.csv` within rounding. The Portuguese rows differ by up to 0.6 points because their view columns are rounded to 0.1 million.
- On Nov 28 we recomputed all 102 rows of `monthly_agent_share.csv` from the API: mean daily views per month, share = summed automated / summed (user + automated). Every row matched.
- Still unknown: whether the period shares in `city_pages_by_period.csv` are ratios of summed views or averages of daily shares, and how many days between data date and `Last-Modified` counted as "rewritten" in `dump_regeneration_windows.csv`.

The first item in Next steps is to rebuild these tables with a script.


## Data notes

- **Dump format.** Each daily file (`pageviews-YYYYMMDD-user.bz2`, `...-automated.bz2`) is bzip2 text, one row per wiki, page and access method: `wiki title page_id access daily_total hourly_counts`, separated by spaces. In `hourly_counts`, hours are encoded as letters (A = 0 through X = 23).
- **What a real file looks like (May 25, 2025, user, parsed Nov 28).** 54,008,184 lines, all with 6 fields; no line failed a format check. 5,611,822 lines (10.4%) have the string `null` as page ID; among our 10 test pages these were the mobile-app views. 477,025 lines have `-` as title. Parser v1 quarantined the `null` lines and undercounted English pages by up to 155 views; parser v2 matches them on title. The views of rows with exactly the listed title now equal the API for all 10 pages.
- **Redirects matter.** Counting by page ID adds views that arrive through redirect titles, which the API's per-article numbers leave out. On May 25, 2025, pt Salvador_(Bahia) had 49 views by title (the API's number) but 348 as an article, mostly through the redirect "Salvador"; en New York City had 13,038 vs. 13,377. Studies that take per-article API numbers miss these views.
- **The two weeks we processed (Mar 14–27, 2025).** 28 files, 17.25 GB compressed, 1,512,767,756 lines; no line failed a format check; 6.9% had a `null` page ID. For 26 of the 28 files, the total of all lines equals the API's all-projects total for that day and agent exactly. The two files for Mar 19, 2025 are 3.5% (user) and 4.1% (automated) above the API; both were written on Mar 21, 2025. We have not found out why.
- **The city list (Nov 28).** 18,880 pages from Wikidata: 3,368–3,975 cities with at least 100,000 people per Wikipedia (en, pt, es, fr, de), plus 34 landmarks. 15,734 of the listed titles were found in the dumps.
- **Titles are unreliable; page IDs mostly are not.** Many dump lines have `-` as the title (Phabricator T365321), and redirects appear under their own titles. In Wikimedia's pageview tables the page ID is the article after redirects (Johnson, "Analysis gotchas"). So the pipeline looks up each listed title's page ID once and then keeps every line with that ID.
- **Some titles carry another page's ID.** In the March 2025 files, some lines with a city's title had the page ID of an unrelated article: en Ahuachapán lines carried the ID of Mukbang (46215453). Parser v2 kept every page ID seen under a listed title, which pulled 36 unrelated articles into the city set: 794,511 views, 2.3% of the views we kept. Parser `pvc-v3` keeps, for each listed title, only the page ID with the most views under that title. `pipeline/fix_id_map.py` repairs Parquet written by v1 or v2. All numbers in this README are after the fix.
- **Names.** Wiki codes look like `pt.wikipedia` in both the dump and the API. Titles use underscores (`São_Paulo`), and the API needs them URL-encoded.
- **Rewrites.** See finding 2. A number is only reproducible together with the file's `Last-Modified` date.
- **Small pages.** Pages with under about 100 views a day, such as pt Salvador, give noisy shares.
- **Open discrepancy.** `dump_regeneration_windows.csv` gives the rewrite of the first 2025 block as Sep 27–30, while the Nov 19 entry in PROGRESS.md says the Mar 21 file was written on Sep 26. Check against `results/raw_week1/dump_file_dates.csv` after running `fetch_week1.py`.

## Next steps

Target dates are from the Nov 19 plan, updated Nov 28. If you did any of this outside the repo, add the code here and a dated entry to PROGRESS.md.

- [x] Spark pipeline: download with version manifest, parse with format checks, join on `page_id`, page-day features (code done Nov 28; tested on fake data only).
- [x] Detector and checks: GBT on new labels, ghost views, ranking change, invariance checks, injection test (code done Nov 28; tested on fake data only).
- [x] Invariance check on daily API totals (Nov 28, in a browser): the assumption holds at Mar 21, 2025. Still to do: run `python fetch_week1.py` on a machine with access to save the raw daily data in `results/raw_week1/`.
- [ ] Build the city page list from Wikidata (`pipeline.city_pages`). The query has not been run against the live service yet; check the counts it prints.
- [x] Spark parser run on one real file (May 25, 2025, Nov 28): matches the API for all 10 test pages after fixing the `null` page IDs.
- [x] Mar 14–27, 2025 downloaded on Kevin's laptop (17.25 GB, about 35 minutes) and run through the whole pipeline in the cloud workspace (about 70 minutes on 2 cores), Nov 28.
- [ ] Scale-up, started Nov 28 (`run_more_days_windows.bat`, or `run_more_days_mac.sh` on a Mac): a page list with neighborhoods, more landmarks and transit stations (`city_pages.py`), and Jan 1 – May 31, 2025 downloaded and filtered on the laptop (`prefilter_dumps.py`, about 170 GB). Then: train on Mar 21 – May 31 (the peak of the Brazil wave), score Jan 1 – Mar 20, and rerun the breakdown and `trends.py`.
- [ ] Find out why the Mar 19, 2025 dump files are 3.5–4.1% above the API.
- [x] Manual check of the 15 pages flagged by the first rule (Nov 28): 1 pipeline error (fixed), 5 automated, 8 likely automated, 1 unclear (`results/manual_check.csv`).
- [ ] Manual check, part 2 (target Dec 4–6): the new desktop-signal candidates in `results/anomaly_flags.csv`, then a random sample of the detector's top ghost pages. Clickstream data for March 2025 (referrers per article) could show where the redirect traffic came from.
- [ ] Write `analyze_week1.py`: rebuild every Nov 17 table and the chart in `results/` from `results/raw_week1/`, check the numbers against the current files, and settle the definitions listed above.
- [ ] Figures, slides, final presentation (Dec 7–10). Include the "When labels or formats change" answer.
- [ ] Check whether the Internet Archive kept the original March–August 2025 dump files. If it did, the old-vs-new comparison becomes possible directly, and it would be the best test of the model.
- [ ] Possible second case: Phabricator task T413027 reports inflated "user" traffic since November 2025, much of it from Vietnam through a residential proxy provider used by scrapers. Its timing overlaps the data dates of two rewrite batches in finding 2 (Dec 2025 and Jan 1 – Apr 6, 2026).

## Sources

Accessed Nov 27–28, 2026.

- Wikimedia Foundation. "New user trends on Wikipedia." *Diff*, Oct 17, 2025. <https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/>
- Wikimedia Foundation. "The new era of Wikimedia traffic: thinking beyond pageviews." *Diff*, Nov 19, 2026. <https://diff.wikimedia.org/2026/11/19/the-new-era-of-wikimedia-traffic-thinking-beyond-pageviews/>
- Wikimedia Phabricator. T238357 (high-volume bot spike detection). <https://phabricator.wikimedia.org/T238357>
- Wikimedia Phabricator. T413027, "Inflated user traffic since November 2025." <https://phabricator.wikimedia.org/T413027>
- Wikimedia Phabricator. T365321, "Pageviews complete dumps have lots of rows with article name = '-'." <https://phabricator.wikimedia.org/T365321>
- Johnson, I. (Wikimedia Foundation). "Analysis gotchas." Meta-Wiki user page. <https://meta.wikimedia.org/wiki/User:Isaac_(WMF)/Analysis_gotchas>
- Wikimedia Analytics API changelog (2020-04-29: automated agent type). <https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/changelog.html>
- Wikimedia Analytics API, page views and agent types. <https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/concepts/page-views.html>
- Pageview dumps (`pageview_complete`) and readme. <https://dumps.wikimedia.org/other/pageview_complete/readme.html>
- Alis, C. M., Letchford, A., Moat, H. S., & Preis, T. (2015). Estimating tourism statistics with Wikipedia page views. *WebSci '15*, Oxford. <https://doi.org/10.1145/2786451.2786925> (open copy: <https://core.ac.uk/download/42623097.pdf>)
- Khadivi, P., & Ramakrishnan, N. (2016). Wikipedia in the tourism industry: Forecasting demand and modeling usage behavior. *Proceedings of the AAAI Conference on Artificial Intelligence*, 30(2), 4016–4021. <https://doi.org/10.1609/aaai.v30i2.19078>
- Donovan, C., Flaherty, E. T., & Quinn Healy, E. (2017). Using big data from Wikipedia page views for official tourism statistics. *Statistical Journal of the IAOS*, 33(4), 997–1003. <https://content.iospress.com/articles/statistical-journal-of-the-iaos/sji160320>
- Eustache, L., & Favier, P. (Jul 20, 2026). Behind the content: Wikipedia mobile views and tourism activity. Université Paris-Dauphine, ACSS-DIG blog. <https://acss-dig.psl.eu/blog/behind-the-content-wikipedia-mobile-views-and-tourism-activity>
