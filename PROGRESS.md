# Ghost Readers — Progress Log

Project: How much of Wikipedia's "human" traffic to city, neighborhood and landmark pages is actually undetected bots?
Team: Kevin Lin, Haozheng Liu, Haoyi Liu
Milestones: Nov 19 checkpoint (form + 1–2 min talk) · Dec 10 final presentation

---

## Dec 10, 2026

### Slides in Danny's format
Danny's email of Dec 9 asks for Google Slides with a title slide plus five content slides (problem and goal, related work, method, results, discussion), extra material as supplemental slides at the end, pasted into his master deck before 6 p.m. Our slot is 7:33–7:41 p.m. (5 minutes talk, 3 minutes questions).
- Talk slides: 1 title (with 7:33–7:38 p.m. ET), 2 problem and goal (revision history; the box now states the goal), 3 related work (new: a "What links here" page listing Alis 2015, Khadivi 2016, Donovan 2017, Eustache 2026, and Phabricator T238357), 4 method, 5 results, 6 discussion (Main Page: 1.3% / 2.7%, the training-window finding, the label-change rule Danny asked about, the four checks).
- Supplemental slides 7–11: training window, four checks, label-change guideline, manual check, limits.
- The page tabs of slides 2–6 name the five parts of the talk, with the current one underlined.
- Script rewritten for the new split: Kevin slides 1–3, Haozheng 4, Haoyi 5–6 (changed from Haozheng 4–5 at the team's request); 587 spoken words, about 4:30 at 130 words a minute. Speaker notes carry the same words.
- Google Slides drops the category labels of imported PowerPoint charts (the by-type bars showed 1–4 instead of names). `charts.py` draws the four affected charts as PNGs; `CHART_IMG=1 node build.js` writes `ghost_readers_gslides.pptx` with the images, which was converted to Google Slides in Drive and shared with Haozheng and Haoyi.

### Ghost lookup page
- `lookup/index.html` + `lookup/data.json`: a Wikipedia-style search page over `results/ghost_by_page.csv` (43,739 pages) and `results/anomaly_flags.csv` (392 flagged page-days). For each page: reported human views Jan 1 – Mar 20, 2025, estimated ghost views and share, corrected views, rank within its Wikipedia and type before and after, and flagged spike days. Published at https://claude.ai/artifact/JUQNZb3ZjfJT2HevDYF8C1.
- One supplemental slide for it (`ONLY=lookup node build.js` writes `ghost_lookup_slide.pptx`; also slide 12 of the full deck), with a screenshot and a QR code.

## Dec 8, 2026

### Deck review before Dec 10
- Checked every number on the 8 talk slides against `results/` (detector_metrics.json, ghost_by_*.csv, injection_test.csv, invariance_check_pages.csv, ranking_change.csv, trend_*.csv, prefilter_report.csv). All match.
- The natural-experiment correlations are 0.7246 (detector) and 0.7251 (raw old labels). Shown before as "0.72 vs. 0.73", which reads as a gap; now 0.725 for both, here, in both READMEs and on slide 6.
- Slides 6 and 7 had 131 and 154 words for 40 and 30 seconds of talk. Cut to the results and rules, larger type. Notes for slides 1 and 8 shortened; the 8 notes now read at about 2 words a second.
- Claude Slides copy of the deck updated to match.

### Manual check of the three largest full-run flags
- en Angkor Wat and en Petra (Mar 23, 2025) and en Lagos (Mar 22). Recomputed from our filtered dumps: the totals (191,145, 111,402, 111,594) equal `anomaly_flags.csv`; the article's own title carries 99.84%, 99.97% and 99.60% of each page ID's views; mobile web is 98.4%, 99.1% and 99.1%; the hourly mobile-web curves of Angkor Wat and Petra on Mar 23 correlate 0.9896.
- From the API and edit histories (Dec 8 check, not recomputed here): each spike is the page's highest day from Jan 2024 to Oct 2026; no spike of similar size in the other language versions checked; no edits on Lagos and Petra that day, one maintenance-bot edit on Angkor Wat.
- The Angkor Wat equinox sunrise ran Mar 21–23, 2025 (85,453 visitors, APSARA National Authority), so Angkor Wat stays unclear; Petra moves with it hour by hour, so it is unclear too. Lagos fits the likely-automated pattern of the first check. Rows added to `results/manual_check.csv`; backup slide 15 and the next-steps slide updated. Verdicts confirmed by the team on Dec 8.

### Final report and deck design
- Final report written as a shared doc (10 sections and an appendix): abstract, background, data, method, pipeline diagram, results with a forest plot of ghost share by page type, city size and country and a daily chart of published vs. estimated automated share, validation, bots past both filters, limitations, conclusion. Every figure checked against `results/`.
- Deck rebuilt so every slide is a Wikipedia page: page tabs above a serif title; the title slide is the article "Ghost readers" with a hatnote, a [citation needed] on the claim that pageviews measure people, a table of contents and a taxobox whose image is the real daily series; the relabel is a revision history with the overwritten labels struck through; checks are a comparison table with Yes / Tie / Partial cells; the label-change rules are a guideline page with shortcuts; limits are a talk page; the close is a Main Page with featured article, In the news, Did you know and On this day. Numbered references in every footer. Icons and dark slides removed. Numbers and speaker notes unchanged, except the slide 2 note, which now mentions the revision history.

---

## Nov 29, 2026

### Proposal check
Compared the work with the 9 answers submitted to Danny on Oct 29. Done: detector from the 2025 relabel, city-attention rankings before vs. after cleaning, validation by relabel and injected traffic, Spark join of the page list with the dumps. Missing: share by city size and page type (only by language), neighborhoods and transit pages (only cities and 34 landmarks), scale (2 weeks vs. "tens of billions of hourly rows per year"), trends (one week of rankings). All four addressed below.

### What we did
- `breakdown.py`: ghost share by city size, page type and country, with page-bootstrap intervals.
- `city_pages.py`: neighborhood and transit types, 19 landmark classes, slow queries split (tested in the browser first: all 19 landmark classes in one query took about 55 s for en, close to the 60 s limit), country names. Run on Kevin's laptop: 47,558 pages (18,846 cities, 14,908 landmarks, 6,172 neighborhoods, 7,632 transit), 226 country names.
- `prefilter_dumps.py` (laptop) + `run_filtered.sh` (Spark): download, count every line, keep only listed pages; Spark on the filtered files. Same Parquet tables as the bz2 path on the fake dumps. Mac launcher added (`run_more_days_mac.sh`).
- Laptop run, Jan 1 - May 31, 2025: 302 files, 162.9 GB, 14,581,153,540 lines, 0 bad lines, 27.6 million kept. It stopped at 2:29 am after 161 files (laptop went to sleep or the window closed) and finished after a restart; about 4 h of work in all. 296 of 302 file totals equal the API exactly; Apr 10 and May 26 differ only in the user/automated split; Mar 19 is still open.
- Parser `pvc-v4`: page-ID map by the title's share of views under each page ID. With a one-day map the v3 rule picked Mukbang for Ahuachapán again, and missed renamed pages (Klagenfurt, Hamm, Saïda) and titles with two page IDs (es Ámsterdam). Page IDs looked up on Mar 14, Apr 15 and May 15, 2025.
- `train_detector.py --train-days`, `window_sensitivity.py`: training on all of Mar 21 - May 24 gave a 5.7-6.4% ghost share for the old days and doubled the natural-experiment error; the automated share of our pages rose from 6.7% (Mar 21-23) to 22.3% (May 26-31) under the same filter. Main result uses the first 14 new-label days (Mar 21 - Apr 3).
- `trends.py`: daily published vs. estimated automated share, weekly ranking changes, chart.

### Results (full run)
- Ghost share, Jan 1 - Mar 20, 2025 (net): 1.28% overall (clipped 2.65%); pt 2.6%, en 1.5%, de 1.3%, es 0.2%, fr -0.1%. By month: Jan 0.9%, Feb 1.4%, Mar 1-20 1.7%.
- By type: landmarks 2.7% (2.5-2.9%), transit 2.2% (1.2-2.8%), cities 0.65% (0.46-0.82%), neighborhoods 0.2% (-3.6-2.4%).
- Training windows 7/14/28/65 days: 1.3% / 1.3% / 2.1% / 5.7%.
- Natural experiment: tie with the raw old labels (corr 0.725 vs. 0.725; MAE 0.036 vs. 0.037). Held-out week Apr 4-10: weighted error 0.042 vs. 0.060 baseline, automated views underestimated by 19% (bots growing).
- Injection: burst 24-52%, flat 7-29%, human-rhythm copy none. Page-level invariance ratio 1.02.
- Flags: 392 page-days on 309 pages, 155 after Mar 21. Largest: en Angkor Wat Mar 23 (191,145 user views, 1.5% desktop), en Lagos Mar 22, en Petra Mar 23.
- First-run result files moved to `results/archive_mar14-27_cities/`.

### Not done
- Manual check part 2 (309 flagged pages); rerun the laptop filter with `pf-v2` if second page IDs matter; score 2024; the Mar 19 gap; slides.

---

## Nov 28, 2026

### Why
Two points from the team chat: (1) the README did not explain the model; Haozheng had mentioned it in class. (2) Danny asked what we do if new labels or format changes make new data look different from old data, and wants it answered in the presentation.

### What we did
- Wrote the whole pipeline in `pipeline/` (Spark): download with a version manifest and change check; Wikidata city list; dump parser with per-line format checks, quarantine and a per-file format report; page-day features; GBT detector; invariance checks; bot injection test.
- Settled the model design. Features are built on total traffic (user + automated), which the relabel should not change. The target is the new filter's automated share. Train on new-label days, apply to old-label days, ghost views = predicted share × total − old automated views.
- Built fake dumps in the real format with known hidden bots and the real quirks: '-' titles, redirects, lines without page_id, broken lines. `tests/smoke_test.sh` runs everything end to end in about 2 minutes.
- README (en + zh): new sections "The model", "When labels or formats change" (answer to Danny), and a runbook. Added `notebooks/run_on_colab.ipynb`.

### What we found (fake data only)
- Parser and features reconcile exactly with the generator's counts for every page-day.
- Ghost share of reported human views in the old-label week: true 7.02%, estimated 6.91% (net); page-level correlation 0.989.
- Held-out weighted MAE of the share: 0.018 vs. 0.086 for the per-wiki baseline.
- Injection test: the detector finds bot shapes it saw in training (bursts) but not flat bots far outside the training range, and not bots that copy the human daily rhythm. This is a real limit: the detector only knows what the 2025 filter knew.

### First real result (later on Nov 28)
- Ran the invariance check (runbook step 2) on Wikimedia's daily API totals, Jan 2024 - Oct 2026, through the built-in browser on Kevin's laptop (JavaScript port of `pipeline.validate invariance-api`; the raw daily data was not saved). Output: `results/invariance_check_api.csv`.
- At Mar 21, 2025: automated +48.7% (z 3.4) on all projects and +46.8% (z 4.5) on en, while user + automated moved -0.3% and +0.1% (z near 0). The relabel moved views between files, as the model assumes. pt is too noisy to tell (automated +15.6%, z 0.9).
- At Aug 29, 2025 the sum fell 6.6-7.9% (z -1.8 to -2.6), driven by automated. At Jun 20, 2026 (start of the 2026 rewrite, possibly KAPOW): user -6.7% (z -1.8), automated +9.9% (z 1.2), not clearly significant.
- All 102 monthly figures matched the Nov 17 table, so the API totals were not rewritten in between.
- Haoyi compiled a timeline of Wikimedia's label changes (2020, 2025, late June 2026 / KAPOW); checked against the sources and added to the README with our rewritten answer to Danny.

### Running Spark on real data (evening of Nov 28)
- Neither the cloud workspace nor the sandbox on Kevin's laptop can reach Wikimedia, but Python on Windows can. Plan: download on Windows (`run_downloads_windows.bat`, double-click), move files to the cloud workspace in 300 MB pieces (checked by SHA-256), run Spark there.
- Tested the route with the 617 MB file for 2025-05-25: two 300 MB pieces, reassembled, checksum identical.
- First Spark run on a real file: the format report flagged 5,611,822 of 54,008,184 lines (10.4%) with page_id = "null". Parser v1 quarantined them and undercounted English pages by up to 155 views a day. Among our 10 pages these were the mobile-app views. Parser v2 (`pvc-v2`) treats "null" as missing and matches on title; rows with exactly the listed title now equal the API for all 10 pages.
- Redirects: counting by page_id adds views through redirect titles. pt Salvador_(Bahia): 49 by title (= API) vs. 348 as an article.
- Speed: Spark's Java bzip2 reader needed about 5.5 min per pass over 617 MB on 2 cores, and parser v1 made 4 passes (22 min). Parser v2 reads each file once (format report via Spark Observation), and `pipeline/parse_daywise.sh` decompresses with lbzip2 first (36 s for the same file). Total for that file: about 5.6 min including the one-time page_id lookup.

### Full run on Mar 14-27, 2025 (evening of Nov 28)
- Download on Kevin's laptop with `run_downloads_windows.bat`: 28 files, 17.25 GB, about 35 minutes; `--check-only` afterwards: all 28 unchanged. `fetch_week1.py` saved `results/raw_week1/`.
- City list: the first Wikidata run failed on es.wikipedia (rows multiplied by repeated population/coordinate statements until the endpoint timed out mid-response) and lost the en/pt results. Fixed with GROUP BY, saving after each query and skipping failures. Rerun: 18,880 pages (en 3,975, pt 3,368, es 3,723, fr 3,894, de 3,886 cities; 34 landmarks).
- Transfer: files split into 245 MiB pieces on the laptop, staged to the cloud workspace, reassembled and checked against the manifest's SHA-256: 28 of 28 identical.
- Parse (lbzip2 + Spark, one day at a time, 2 cores): about 70 minutes for 1,512,767,756 lines. No line failed a format check; 6.9% had page_id "null". For 26 of 28 files, the total of all lines equals the API all-projects total exactly; the two Mar 19 files are 3.5% (user) and 4.1% (automated) above the API (open question).
- Detector (first run, before the page-ID fix below): validation weighted MAE 0.028 vs. 0.034 baseline. Ghost views in Mar 14-20 (net) = 1.8% of reported human views on city pages: pt 3.1%, en 1.9%, es 1.4%, fr 1.0%, de 1.0%. Natural experiment correlation 0.70 (vs. 0.65 for the raw old labels). City rankings barely change (Spearman >= 0.998). Page-level invariance ratio 1.02. Injection: burst 36-61%, flat 12-35%, human-rhythm copy ~0%.
- Bots both filters miss (first run, superseded below): `flag_anomalies.py` flags 25 page-days on 15 en pages, 1.8% of city-page user views; top case en Ahuachapán (about 2,000 views/day normally, 36,000-104,000 on 8 of 14 days, >99% mobile web, night-time UTC peak, Spanish page flat).
- Live relabel: the API's July-October 2026 numbers changed between Nov 17 (and a browser read at 3:30 pm) and the 4:25 pm download; user + automated unchanged. Both monthly versions kept.

### Manual check of the flags (night of Nov 28)
Checked the 15 flagged pages by hand: the API's daily user and automated views for Jan 2024 - Oct 2026 per title (built-in browser), edits on the spike day, desktop share, and which title in the dump carried the views. Table: `results/manual_check.csv`.
- en Ahuachapán was our bug. Lines with the town's title also carried Mukbang's page_id (46215453), and `build_id_map` kept every page_id seen under a listed title. 36 unrelated articles had come in this way: 794,511 views, 2.3% of the kept views. Fix: parser `pvc-v3` keeps one page_id per listed title (the one with the most views under it); `pipeline/fix_id_map.py` repaired the existing Parquet (`parser_version` = `pvc-v2+fix_id_map`). Reran features, detector, checks and flags.
- Corrected detector results: ghost views (net) = 1.57% of reported human views in Mar 14-20 (clipped 2.46%): pt 2.3%, en 1.8%, es 0.9%, fr 0.7%, de 0.6%. Validation weighted MAE 0.028 vs. 0.034. Natural experiment 0.70 vs. 0.65. Spearman >= 0.9995, largest en move 341 places. Page-level invariance ratio 1.02 for user + automated. Injection: burst 35-65%, flat 12-33%, human-rhythm copy ~0%.
- Verdicts for the other 14 pages: 5 automated with high confidence (redirects "Education in Dublin", "Cali, Diocese of", "Waterford Parks" with traffic only in March 2025; Preston and Chandler with two-day bursts every 5 days in March 2025), 8 likely automated (mobile-web spikes at 1-10% desktop on en; de Dohuk at 99% desktop), 1 unclear (en Hassan).
- Contrast: real news spikes kept desktop share near the usual ~45% (en Townsville 34% on Feb 2, 2025, floods; en Naypyidaw 40% on Mar 28, 2025, earthquake).
- The hourly signal missed the largest suspect spikes (en Lagos Mar 22, 2025: 111,594 user views, 1% desktop, hourly curve normal). Added a device signal to `flag_anomalies.py`: desktop share under half or over twice the page's median. Now 57 page-days on 39 pages, 1.56% of city-page user views. The signal was chosen after seeing these cases, so the new flags are unchecked candidates.
- The Wikimedia API's `top` endpoint returned 404 for en.wikipedia on 2025-03-22. After about 20 quick per-article requests the API returned HTTP 429; pausing 3 s between requests avoided it.

### Not done
- Manual check part 2 (new desktop-signal candidates, random sample of top ghost pages; March 2025 clickstream for the redirects); more training days (April-May 2025) and more old-label days to score; the Mar 19 dump/API gap.

---

## Nov 19, 2026

### What we did
1. **Ran `check_relabel.py` end to end.** It downloaded the full public dump for May 25, 2025 (`pageviews-20250525-user.bz2`, 617 MB, the peak day of the Brazil bot wave), scanned every row, pulled out 10 city pages, and compared them with the Pageviews API for the same day.
   - Pages: São Paulo, Rio de Janeiro, Brasília, Salvador, Lisboa (Portuguese Wikipedia); New York City, Paris, London, São Paulo, Tokyo (English Wikipedia).
   - Output: `results/dump_vs_api_2025-05-25.csv`, `results/dump_last_modified.csv`.
2. **Pulled bot vs. human counts for the same 10 pages on May 25, 2025** from the API → `results/api_city_pages_2025-05-25.csv`.
3. **Looked for prior work** on (a) using Wikipedia city pageviews as a tourism / attention signal and (b) bot contamination in Wikipedia pageviews.
4. Made the checkpoint slides, the English progress report, and filled in the class update form.

### What we found

**1. The dump and the API are identical: the old labels are gone from both.**
All 10 pages match exactly (difference = 0 on every row), e.g. São Paulo (pt) 1,251 = 1,251; New York City 13,038 = 13,038. Both public sources now carry Wikimedia's new labels. There is no public copy of the old "human" numbers for March–August 2025.

**2. The rewrite dates confirm it.**

| Data date | File written | User file | Automated file |
|---|---|---|---|
| 2024-05-25 | 2024-05-26 (normal) | 520 MB | 227 MB |
| 2025-04-12 | 2025-09-27 | 538 MB | 480 MB |
| 2025-05-25 | 2025-09-29/30 | 617 MB | 883 MB |
| 2025-06-15 | 2025-10-01 | 608 MB | 630 MB |
| 2025-08-15 | 2025-10-06 | 669 MB | 467 MB |
| 2025-10-15 | 2025-10-16 (normal) | 622 MB | 406 MB |

Files for April–August 2025 were all rewritten months later. On May 25, 2025 the bot file was larger than the human file; on the same day in 2024 it was less than half the size.

Also: in the March 2025 folder, the file for Mar 20 was written on Mar 21, 2025, but the file for Mar 21 was written on Sep 26, 2025. The rewrite starts exactly at Mar 21.

**3. City pages were hit hard on the peak day.** Bot share on May 25, 2025 (bot / (bot + human)):

| Page | Human | Bot | Bot share |
|---|---|---|---|
| pt: Brasília | 452 | 109 | 19.4% |
| pt: Rio de Janeiro | 957 | 229 | 19.3% |
| pt: São Paulo | 1,251 | 276 | 18.1% |
| pt: Lisboa | 461 | 65 | 12.4% |
| pt: Salvador | 49 | 5 | 9.3% |
| en: New York City | 13,038 | 3,610 | 21.7% |
| en: São Paulo | 2,354 | 468 | 16.6% |
| en: Paris | 5,237 | 775 | 12.9% |
| en: London | 8,116 | 1,119 | 12.1% |
| en: Tokyo | 5,415 | 632 | 10.5% |

For comparison, the Portuguese city pages were only 3–4% bots from Jan 1 to Mar 20, 2025 (old labels). Salvador has under 100 views a day, so its numbers are noisy.

**4. Prior work: people use these numbers but trust the "human" label.**
- Tourism: Alis et al. (WebSci 2015) estimated tourism statistics from Wikipedia pageviews; Khadivi & Ramakrishnan (AAAI 2016) forecast tourism demand; Donovan et al. (Statistical Journal of the IAOS, 2017) found city pageviews correlate with later official tourism indicators; Eustache & Favier (Paris-Dauphine, 2026) linked hotel room-nights to Wikipedia traffic for 704 French cities, 2018–2025.
- Bots: Wikimedia's own engineers wrote (Phabricator T238357) that bot traffic was about 20% and probably 5–8% higher than measured. They added the "automated" agent type in April 2020. Undetected bots keep showing up (e.g. nl.wiktionary in 2024; a bot on Basque Wikipedia that adjusted its pattern after being caught).
- 2025: Wikimedia saw unusual "human" traffic from Brazil around May 2025, updated its detection, relabeled March–August 2025, and reported human pageviews about 8% lower than in 2024.
- Gap: we didn't find prior work auditing bot contamination on city pages specifically.

### What this means for the plan
The original idea (compare old vs. new labels on the same traffic) is not possible with public data. New plan:
- Train a detector on the relabeled months (new labels).
- Apply it to Jan 1–Mar 20, 2025, which still has old labels, to estimate how many "human" views the old filter missed.
- Use Mar 20 vs. Mar 21, 2025 as a natural experiment (same season, different detector).
- Validate with injected synthetic bot traffic.

### Next
- Nov 18–23: city page list from Wikidata; download Mar 14–27, 2025.
- Nov 24–30: Spark pipeline (parse → Parquet → join on page ID → hourly features).
- Dec 1–6: detector, validation, city ranking comparison.
- Dec 7–10: figures, slides, final presentation.
- Still to check: whether the Internet Archive kept the original 2025 files.

---

## Nov 17, 2026

### What we did
- Read the modification dates and sizes of all 2,070 daily dump files (Jan 2024–Oct 2026). No big downloads.
- Pulled daily user / automated / spider views from the API for all projects, English and Portuguese Wikipedia, and the 10 city pages (Jan 2024–Oct 2026).
- Computed monthly bot share, and bot share 14 days before vs. after the edges of the 2025 rewrite.
- Ran everything from the laptop browser, since our cloud workspace can't reach Wikimedia. `fetch_week1.py` reproduces the raw data.

### What we found
- Every daily file for Mar 21–Aug 28, 2025 was rebuilt between Sep 26 and Oct 7, 2025, matching Wikimedia's relabel of March–August 2025.
- Five batch rewrites since 2024:

| Data dates | Rewritten |
|---|---|
| Jun 20 – Sep 7, 2026 | Nov 2026 |
| Jan 1 – Apr 6, 2026 | May 2026 |
| Dec 1 – 31, 2025 | Apr 2026 |
| Mar 21 – Aug 28, 2025 | Sep 26 – Oct 7, 2025 |
| Jul 5 – Dec 4, 2024 | Jan 2025 |

  So the same day's "human" count can change depending on when you download it.
- Bot share across all projects: 13.5% in March 2025 → 28.9% in May 2025. Portuguese Wikipedia peaked at 43.8% in August 2025.
- At the start of the rewrite (Mar 21), bot share rose from 11.8% (14 days before) to 17.0% (14 days after). Can't tell yet how much is the new detector vs. real bot growth.
- City pages, Jan 1–Mar 20 vs. Mar 21–Aug 28, 2025: pt São Paulo 3.6% → 10.8%, pt Rio 3.4% → 12.8%, pt Brasília 3.4% → 14.3%, en London 5.0% → 11.1%. Tokyo went down (15.6% → 9.8%).

### Files
- `check_relabel.py` — dump vs. API check for 10 city pages (needs Python; ~5–15 min)
- `fetch_week1.py` — re-downloads all the week-1 raw data from the API and dump listings
- `results/` — all tables and the chart (`fig_automated_share_monthly.png`)
- `raw/pageviews-20250525-user.bz2` — the 617 MB dump file used in the check

### Sources
- Wikimedia Foundation, "New user trends on Wikipedia," Diff, Oct 17, 2025: https://diff.wikimedia.org/2025/10/17/new-user-trends-on-wikipedia/
- Dump files: https://dumps.wikimedia.org/other/pageview_complete/
- Pageviews API: https://wikimedia.org/api/rest_v1/metrics/pageviews/
- Phabricator T238357 (bot spikes): https://phabricator.wikimedia.org/T238357
- Analytics API changelog (automated agent, 2020): https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/changelog.html
- Alis et al. 2015: https://core.ac.uk/download/42623097.pdf
- Khadivi & Ramakrishnan 2016: https://ojs.aaai.org/index.php/AAAI/article/view/19078
- Donovan et al. 2017: https://content.iospress.com/articles/statistical-journal-of-the-iaos/sji160320
- Eustache & Favier 2026: https://acss-dig.psl.eu/blog/behind-the-content-wikipedia-mobile-views-and-tourism-activity
- Deck cut to 10 slides: the 8 talk slides plus two backup slides, the manual check (now with a table of the three largest flags) and the talk page of limits and next steps. The other backup material is in the final report; the slide functions stay in `slides/build.js`.
- Dec 9: slide text cut down. Each talk slide keeps its Wikipedia element and the numbers the script points at; long sentences, the contents and citation boxes on slide 1, the training-window paragraph and error column, and the guideline examples were removed. Speaker notes unchanged.
