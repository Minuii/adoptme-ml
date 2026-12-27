# HANDOFF — read this first

For any AI (or person) picking this project up. It tells you what exists, what state it is in, and what to do next.
The full history of every decision and finding is in `log.md` (newest at the bottom). **Add to `log.md` whenever you decide
or find something**, and update the "Current state" and "Next steps" sections here when they change.

_Last updated: 2026-12-26._

## What this project is

Adopt Me (Roblox) pet-value tracking and prediction.
1. **Collects** value lists, value-change logs, completed trades, trade offers and game-update news from Elvebredd,
   AMVGG and playadopt.me, into `data/`. A GitHub Actions bot runs every 15 minutes.
2. **Publishes** a value-list website: https://minuii.github.io/adoptme-ml/ (repo `Minuii/adoptme-ml`, public).
3. **Predicts** Elvebredd value moves per pet variant, 7 / 30 / 90 days ahead (`elve_model.py`). Heavy runs happen on Kaggle (GPU).

## Files

Top level: the six programs the bot, the site build and Kaggle run by name (`scraper.py`, `build_site.py`, `build_offers.py`, `data_check.py`, `elve_model.py`, `track_record.py`), the docs agents read first, and `data/`, `results/`, `site/`, `checks/`. Everything else sits in `features/` (model inputs), `tests/`, `scripts/` (one-off tools) and `docs/`. Run everything from the project folder.

| File | What it does |
|---|---|
| `scraper.py` | All collectors. `python scraper.py auto` is what the bot runs; `health` exits 1 if any collector has gone quiet. The docstring at the top lists every subcommand. Also has the shared helpers `item_key()` (name matching across sites), `elve_canonical()` (Elve's duplicate entries), `load_*()` loaders. |
| `scripts/ads_backfill.py` | One-off, resumable offer-history backfill (AMVGG + Elve). **Done**; don't rerun. |
| `features/ad_features.py` | Per-pet daily offer features (wanted vs offered shares). Run alone: `python -m features.ad_features`. |
| `features/event_features.py` | Per-pet and market features from playadopt.me news posts (new pets, leaving, returning). |
| `features/amvgg_features.py` | Per-pet daily features from AMVGG's own change log (has AMVGG already moved?). Only from 2026-07 on. |
| `features/trade_features.py` | Per-pet daily features from completed trades (traded above or below its value, how often). From 2026-11-18. Tested 23 Dec, no gain yet, not used by the forecast. |
| `elve_model.py` | Builds the daily value panel and features, and runs walk-forward tests. Modes are listed in its docstring: (none), `ads`, `events`, `both`, `amvgg`, `trades`, `size`. Env vars: `H` = horizon in days (default 7), `FLAT` = flat band, `VALUE_FLOOR` = smallest value counted in the "no penny pets" picks (default 0.25). |
| `tests/` | `python tests/test_scraper.py` (name matching and the page parser, no network; run it after touching `scraper.py`) and `python tests/test_track_record.py`. |
| `requirements.txt` | What the model needs (the collectors and the site use the standard library only). |
| `build_site.py` | Builds `site/data.json`, `stats.json`, `ads.json`, `activity.json`, `demand.json` (daily wanted / offered counts), `traded.json` (most traded by period), `forecast.json`, `trades.json` (all completed trades, items only) and `journal.json` (Journal facts + news mentions) from `data/` and `results/`. |
| `site/index.html` | The website (single page, d3). Run locally: `python -m http.server 8767 -d site`. |
| `build_offers.py` | Offers tab search: each item's offers from the last 30 days → `site/offers/<slug>.json` (gitignored; max 100 per item per day, poster repeats removed). Run after `build_site.py` (reads `site/data.json`). |
| `offer_cache.py` | Per-day offer results kept between site builds in `.cache/` (gitignored; `pages.yml` carries it with `actions/cache`). Used by `build_site.py` (demand.json) and `build_offers.py`. Only days with new files are redone; safe to delete. Tests: `python tests/test_offer_cache.py`. |
| `data_check.py` | Discrepancy checks run after `build_site.py` on every site build (stdlib): forecast value vs the list, the two lists vs each other, change logs vs the lists, unmatched names, freshness. Writes `site/checks.json` (Stats tab → Data checks) and warning annotations on the pages run. **Look at it after any model or name-matching change.** |
| `track_record.py` | Scores the saved daily 30-day forecasts once their 30 days are over (stdlib; used by `build_site.py`). Tests: `python tests/test_track_record.py`. |
| `scripts/amvgg_archive.py` | amvgg pet values from before its change log (2026-06-02), from archived copies of its pages on web.archive.org → `data/amvgg_archive/`. Ran once (10 copies, Sep 2025 to May 2026); rerun only if archive.org gains older copies. Site charts only, not used by the model. |
| `scripts/elve_archive.py` | Elvebredd's full list (all 12 pet variants) from archived copies of its calculator on web.archive.org → `data/elve_archive/` (23 copies, Jan to Nov 2026; 2025 copies use an older layout). For the variants Elvebredd's log doesn't keep; site charts only, not the model. |
| `scripts/fetch_images.py` | Official item catalog from playadopt.me → `data/catalog.json` (rarity, origin event, images). |
| `results/` | Model results (`*_model*.md` summaries, `*_folds.csv` per month, `forecast*.csv`). |
| `docs/STATS.md` | Auto-written data summary (bot). |
| `.github/workflows/scrape.yml` | Bot. Triggered by workflow_dispatch from an external cron (GitHub's own cron barely fires). Every run dispatches `pages.yml` (site rebuilt every 15 minutes); its :00 run also checks values hourly and collects news. Each run then polls trades twice more, 5 minutes apart, and ends with `scraper.py health`. Commits go through `.github/commit_data.sh`. |
| `.github/workflows/forecast.yml` | Daily (dispatched by the scrape workflow's 01:00 UTC run): `H=30 python elve_model.py forecast` → commits `results/direction_30d.csv`, then rebuilds the site. ~10 min on GitHub. |
| `.github/workflows/pages.yml` | Builds and deploys the site. |
| `checks/` | One-off check sheets (the 20 Nov scheduled task fills `top20_rise_7d_2026-11-12.xlsx`). Keep the path. |

## Data (`data/`)

- `values/<source>/*.json.gz`: full value lists (snapshot written only when the list changed; `checked.txt` = last check).
- `elve_updates/`: Elvebredd's change log since 2023-09 (old → new value per variant). **This is the model's training data.**
- `amvgg_updates/`: AMVGG's change log (only since 2026-06-02, fly ride only; nothing older exists on amvgg: its feed, API search and pet pages all stop there).
- `elve_archive/`: Elvebredd's whole list from 23 archived copies of its calculator, Jan to Nov 2026 (matches its change log on 48,690 of 48,690 logged values).
- `amvgg_archive/`: amvgg's pet list (normal / neon / mega fly ride) from 10 archived copies of its pages, Sep 2025 to May 2026. Only the copies' dates are known.
- `trades/<day>.jsonl`: AMVGG completed trades (since 2026-11-11; only ~100 visible at a time, so polling must keep up).
- `ads/<source>/...`: trade offers (bot files + `backfill/`). Elve back to 2025-02, AMVGG back to 2026-08-20.
- `news.jsonl`: playadopt.me/news posts since 2020.
- `catalog.json`, `images/`, `amvgg_coefficients.json` (AMVGG's per-category potion multipliers).

## Rules and gotchas (important)

- **Git:** the bot commits `data:` every 15 minutes. Always `git pull --rebase origin main` before you push (plain `git pull --rebase` fails here: "Cannot rebase onto multiple branches"). Other AI sessions may be working in the repo at the same time, so check `git log origin/main` before adding a log entry. `data/**/*.jsonl` uses `merge=union`, so dedupe on id when loading.
- **Commit identity:** the repo uses the GitHub no-reply email. Don't commit with a personal email.
- **Permissions:** Elvebredd's robots.txt disallows `/api`. Its head value manager (David) approved using the trade listings, and on 2026-12-01 up to 15x the original ~240 requests a day (3,600 a day; the bot makes ~3,300). Stay under that, and don't add new Elve `/api` collectors without asking. amvgg (Jung) allowed 3x the original load on 2026-12-05: at most ~1,150 offer-feed requests a day (4 pages per poll, 3 polls a run); its offers API has been behind a Cloudflare check since 5 Dec ~01:00 UTC, never try to get around it. playadopt.me is fine.
- **Wording:** write "amvgg" in lowercase in everything people read (site, README); the user prefers it. Code names and these notes can stay as they are.
- **Site text (user, 26 Dec):** everyday words a player knows and full short sentences that explain the number; no rows of fragments joined with "·", no model jargon (calls, precision, calibrated, variant, log). Fine print goes in a folded `help("How does this work?", ...)`.
- **Site privacy:** the site shows aggregates and items only. No trader names or ids on the site (raw data in the repo is public, which the user accepted).
- **Name matching:** always go through `scraper.item_key()` and `elve_canonical()`. Sites differ in case, accents, "The", and typos (`NAME_ALIASES`).
- **Model universe:** only the 802 pets AMVGG also lists. Only 3 variants are predicted (default no potion, neon fly ride, mega fly ride), because Elve logs the other three unreliably.
- **No leakage:** features for day t use data up to the end of day t only. Training stops H days before each test month.
- **Offer features are shares, not counts** (the sampling rates differ by source and period).
- **A failed scrape run usually means `health` found a stale collector** (GitHub emails the owner). Open the run's last step: it lists each collector with the age of its newest data. Data is committed before that step, so nothing is lost by the failure itself.
- **Reading the results tables:** the headline "top-20 mean" counts overlapping daily picks. Trust the *new picks every H days* column and the month-resampled range more; *value >= 0.25* shows whether penny pets carry the result. Results made before 2026-11-12's scoring change (`elve_model.md`, `events_model*.md`, `ads_model.md`) don't have these columns, and they used the old uncapped `age_days`, so new runs won't match them exactly.
- **scikit-learn quirk:** histogram boosting crashes on columns that are constant in training. `varying()` drops them per fold.
- **Kaggle:** notebook `minii23/notebook6bbaa04ff7` (GPU T4). It clones the repo (`--depth 1`), so **push before running**. Easiest from this PC with the Kaggle CLI: `kaggle kernels pull minii23/notebook6bbaa04ff7 -p <dir> -m`, edit the cells in the `.ipynb`, `kaggle kernels push -p <dir>` (starts a full background run, like *Save & Run All*), `kaggle kernels status ...`, then `kaggle kernels output minii23/notebook6bbaa04ff7 -p <dir>`. The notebook copies `results/` to its output and deletes the clone, so the download is small. The CLI sometimes times out; the browser works too (drafts die when the tab sleeps, so use *Save Version*). On a GPU the boosting model is XGBoost, locally it's scikit-learn, so numbers differ slightly. The last full run (4 jobs: 30-day both / size / news, 7-day size) took ~1.5 h.
- A full local model run takes ~1 h+ and ~4 GB RAM. Use `python elve_model.py <mode> 1` (last month only) for smoke tests, and don't commit the results files those produce.

## Model results so far (gradient boosting, Kaggle, full history)

**Current numbers, stricter scoring (2026-11-12, 30 days):** gradient boosting's top-20, new picks every 30 days, gains
**+13.9% a month** (90% range over months +11.2 to +17.0%), against +0.5% for all pets and +5.5% for repeat-last-change;
it beats the average pet in 31 of 33 months, and the gain holds without penny pets and for each kind (default / neon /
mega +13.9 / +11.1 / +10.1%). News adds nothing to the picks at 30 days (it helps down calls only). On the offer months
(2025-06 on) offers lift the overlapping picks from +11.0% to +13.2%, but non-overlapping both are ~+14%: a small gain.
Details in `log.md` and `results/events_model_30d.md`, `both_model_30d.md`, `size_model_30d.md`. The older table below
used the looser scoring:

| Horizon | Up precision | Down precision | Top-20 picks' mean change | All pets | Notes |
|---|---|---|---|---|---|
| 7 days, base | 38% | 42–43% | +4.4% / week | ~0% | ~11x chance on up calls |
| 7 days, + news | 35% | 50% | +4.3% | | news helps drops only |
| 7 days, + offers (2025-05 on) | 46 → 48% | 54 → 55% | +4.5 → +5.5% | | small, consistent gain |
| **30 days, + news** | 40% | 52% | **+12.9% / month** | +0.5% | best so far; better in 25 of 34 months |
| 90 days, + news | 44% | 46% | +22.5% / 90 d | +2.8% | not better than "repeat last change" (macro F1 0.48 vs 0.43): not worth it |

Recall is low everywhere (the model calls few moves, but is right about half the time). **30 days is the chosen horizon.**

## Current state (2026-12-05)

- **Site wording rewritten (26 Dec):** every page (log.md). Menu names changed: Offers -> Trade offers, Compare -> Trade calculator, Trades -> Completed trades, Stats & track record -> Forecast results & stats. Links (`#ads`, `#compare`, `#trades`, `#stats`) are the same; older notes here use the old names.

- **Time filters (26 Dec):** the Offers and Trades tabs have a Time filter (last hour up to 7 days, 30 days on Trades, or custom From / To dates in the viewer's time zone), kept in the link. `timeRange()` in `site/index.html`. Without an item the Offers tab only holds about the last hour (`ads.json`), and says so. Item pages' Latest trades list every completed trade of the selected variant (or all variants), 20 at a time, with the same filter (`drawLatest()`); they load `trades.json` (2.5 MB zipped, growing ~1.7 MB a month) when the section comes near the screen: split it per item when that gets slow. So the Trades tab's code no longer hides much.

- **Non-pet items (5 and 12 Dec):** toys, pet wear, vehicles, food and gifts have too few item-by-item value changes to forecast (the top 47 vehicles / food / toys / gifts: 367 changes in all history, mostly in list-wide relists; log.md). The Stats tab's "Top items by value" tracks them instead (top 20 vehicles, 10 food, 10 toys, 7 gifts, 20 pet wear; `TOP_KINDS` in `site/index.html`): values, changes, sparkline, trades, wanted / offered.

- **amvgg offers blocked, then capped (5 Dec):** amvgg's offers API showed a Cloudflare check from 5 Dec ~01:00 to 6 Dec ~12:00 UTC (no offers in between). Jung allowed 3x the original load, so the bot now fetches at most 4 pages per poll (~1,150 requests a day; peaks sampled, ~4-minute gaps at busy hours). Never work around such a check. `HEALTH_PAUSED` in `scraper.py` is empty again since 8 Dec, so an amvgg outage fails the run again.

- **Offers check, 1–7 Dec (8 Dec, log.md):** per day amvgg ~70k offers with no gaps (2–4 Dec, before the cap), Elvebredd ~70–86k (~15x). Offer features shifted only a little: Elve's rarest third of pets moved *up* (median +0.46 `want_7`, about half a normal weekly swing), amvgg unchanged; scaling `SMOOTH` doesn't help. Pages build ~2.7 min (was ~1.4), `site/offers` 157 MB (likely ~400 MB once 30 full days).

- **Neural network tested, rejected (2 Dec):** `elve_model.py nn` (top 100 pets, 30 d): a small MLP's top 20 gain +5.1% a month vs +13.0% for the site's boosting on the same rows, below repeat-last-change (+8.6%); averaging the two also hurts. See log.md, `results/nn_model_30d.md`.

- **Frozen no-potion values (2 Dec):** no potion is also left out once fly ride has 2+ logged changes since its own last one (`UNTRACKED_TWIN_MOVES`; Amethyst Penguin 798 vs 120). 0.3% of rows; backtests not rerun. See log.md.

- **Cleanup (1 Dec):** shared value-column maps and `NOT_ITEMS` live in `scraper.py`, forecast labels and flat bands in `track_record.py`; define new shared constants there, not per file. See log.md.

- **Second outside review (1 Dec, checked claim by claim, see log.md):** site build 208 s → 46 s (cached `item_key()` / `vk()`, faster news matching, demand loop skips pre-October offers). Calibration curves' top steps pooled to 500+ rows (no more 100%), up + down kept within 100%, and the honest check now waits for outcomes to be known: **7 d and 30 d "up" calibrated chances hold; 30 d "down" runs 10–25 points high and 90 d is off both ways** (site wording not changed yet). `elve_model.py calib-refit` refits from saved predictions in seconds. `elve-ads-wait` can no longer stall the scrape run (275 s budget, 2 quick tries).

- **Outside audit fixes (1 Dec):** the logistic regression (90-day forecast) now fills gaps with the training mean (`_linear()`; it used 0 before scaling, i.e. "100% of offers"); trades are de-duplicated on load and the collector checks 7 days back (101 trades were logged twice); amvgg offers sharing the newest stored second are no longer dropped; months with no calls don't score precision 0. 90-day reruns on Kaggle (versions 8, 9): mean fill alone was slightly worse than the old 0-fill, so `_linear()` now adds a "was missing" flag per feature; the site's 90-day model then scores up calls 49% right (was 53.5%), top 20 +22.1% per 90 d (was +23.9%), 13 of 14 months beating the average pet (was 11). All within the month-to-month noise (+10 to +34%); kept for being correct. See log.md.

- **Elvebredd offers, 15x polling (1 Dec):** David allowed 15x the requests; the bot polls Elve's newest listings every ~17 s during its two 5-minute waits (~3,300 requests a day), catching ~40% of listings instead of ~3%. Still a sample, but ~12x bigger.
- **Offers tab, 30-day item search (1 Dec):** a full item name in Offering / Looking for loads that item's last 30 days of offers from `site/offers/` (`build_offers.py`). Watch the Pages build time and size as full amvgg collection fills the 30 days (~250 MB expected); lower `PER_DAY` if it gets slow.
- **amvgg offers now collected in full (1 Dec):** the bot used to keep ~1 in 6 (4 pages per 15-minute run); it now pages back to the last stored offer, and the 5-minute trade polls collect offers too. Site offer counts rise ~5–6x as the 7-day windows fill (by ~8 Dec). Offers grow ~6–7 MB a day instead of ~1.2. Elvebredd stays sampled. See log.md.
- **Normal fly ride forecast (1 Dec):** the model also calls default fly ride for pets whose Elvebredd value is above 10 (`FR_FLOOR`), shown as a fourth outlook card. Backtests not rerun with these rows.
- **Untracked normal variants left out (1 Dec):** Elve's log often follows only one of a pet's two normal variants, so the other's rebuilt value froze (Balloon Unicorn no potion: 7 vs 194). `features()` now skips a normal variant with no logged change in a year while its twin had some, and fly ride also needs a change at least as recent as no potion's. Newest day: no potion 771 pets at 98.6% matching Elve, fly ride 43 at 86% (rest a day behind). Backtests not rerun; see log.md.
- **Site test fixes (1 Dec):** 5 Sonnet testers + an auditor (log.md); all confirmed problems fixed, see log.md. Kaggle backtests rerun after the untracked-variant fix: slightly better at every horizon (30 d: 46% up, top 20 +15.0%).
- **Most traded and value charts (1 Dec):** Stats tab → Most traded by period (`site/traded.json`). Value charts keep the logged history before this site's own checks and mark unlogged changes; the 30d / 1y changes read the same history (`histFor` in `site/index.html`). Site values had been rounded to 4 decimals (162 wrong); now 6 significant digits.
- **Data checks (1 Dec):** `data_check.py` runs in every site build; Stats tab → Data checks. First run: 19 of 22 pass; the 3 warnings are the 1 Dec forecasts made before the untracked-variant fix (should clear 2 Dec). Nothing else wrong found in the audit (see log.md).
- **Wanted vs offered chart (1 Dec):** item pages chart each day's or week's (Day / Week buttons, week by default; days added up in the browser) share of all asks / offers (both sites averaged) from `site/demand.json`, built by `build_site.py` from every offer; from Oct 2026 only (`DEM_FROM`), with its own From / To dates.
- **Trades tab (27 Nov):** a code-locked tab (`6767`) lists every completed amvgg trade, items only, from `site/trades.json` (built by `build_site.py`). The code is a soft lock: the file is public, so it must never contain trader names. See log.md.
- **Calibrated forecast chances (1 Dec):** raw scores were too confident at every horizon (30 d "likely up": 60% score, 47% came true); isotonic curves in `results/calibration_<7|30|90>d.json` turn scores into tested hit rates, applied from the 2 Dec forecast. Calls and rankings stay on raw scores. See log.md.
- **Sources shown again (1 Dec):** `HIDE_SOURCES = false` in `site/index.html` (it was true from 20 Nov, showing "List A" / "List B"); set it to `true` to hide them again. Offer ids stay out of `ads.json` either way (they lead to the poster).
- Bot, site, all backfills: done and running. The bot now polls completed trades every 5 minutes (3 polls per run) and checks its own collectors at the end of each run.
- **Site (2026-11-12):** item pages show trading activity for the last 7 days (completed AMVGG trades in total and for the chosen variant, wanted vs offered on each site, the 5 latest trades as item chips, no trader names) from `site/activity.json`, which `build_site.py` writes. Every value also shows "≈ X Frost Dragons (FR)": Frost Dragon fly ride is the yardstick that makes the two lists' scales comparable, also used for the Compare totals. AMVGG values it only calculates from fly ride (773 pets, the `Ad` list in `data.json`) are dotted with a tooltip. Blank 30-day changes show "–" with the reason, offer cards say why they can't be valued, and the Stats tab shows offers collected in the last 24 h. History charts have a soft gradient fill under the step line.
- **Scoring was tightened (2026-11-12, see log.md):** per-kind and no-penny-pet picks, non-overlapping picks, a month-resampled range, average precision and precision at 30% recall; `age_days` is capped. All earlier Kaggle numbers in the table above predate this.
- **AMVGG test (local, `results/amvgg_model*.md`):** the plain rule "AMVGG moved, so Elve will follow" is worse than repeat-last-change. As model features AMVGG's moves helped a lot at 7 days, but on 3 test months only, and gave no clear answer at 30 days (1 test month). Promising, not proven.
- **Side panel and horizons (2026-11-13):** the Values tab's panel lists the 20 pets most likely to rise or drop, for 7 / 30 / 90 days (thresholds 2 / 5 / 10%), each with its own backtest (rerun 1 Dec after the untracked-variant fix: 7 d: up calls right 52%, top 20 +6.2%/week; 30 d: 46%, +15.0%/month; 90 d: logistic regression, 54%, +24%/90 days, only 14 test months). `forecast.yml` makes all three daily.
- **Item pages for value managers (2026-11-13):** "Traded vs its value" (median of completed trades where one side was only this item, by each list's values) and each latest trade's side totals. Values list rows show ▲/▼ 30-day chips. A yellow banner appears if the lists haven't been checked for 3+ hours.
- **Most wanted tab (2026-11-13):** items / pet variants ranked by how often offers asked for them in the last 7 days vs offered, with search and filters; built in the browser from `activity.json`. Failed AMVGG trades are left out on purpose (the completed-trades page doesn't list them; see log.md).
- **7-day forecast uses amvgg's value moves (23 Dec):** see next step 7 and log.md. The 7-day chances still use the older curve (`calibration_7d.json`, fitted without amvgg): a refit on Aug-Oct was no better on the 34 live days.
- **Live AMVGG trial (2026-11-13; 30 days only since 23 Dec):** `forecast.yml` also runs `elve_model.py forecast amvgg` (7 and 30 days): the real model plus AMVGG's value moves, logged to `results/forecast_log/<H>d_amvgg/` and scored on the Stats tab against the real model on the same days. First results ~21 Nov (7 d), ~14 Dec (30 d). Not shown as a forecast.
- **Site (2026-11-13, later):** short links (`#wanted`, `#shadow-dragon&var=m`; old `#tab=`/`#item=` links still work), an item search dropdown with pictures, item pages ordered trading activity → value histories → latest trades, and Elve's "Fly/Ride A Pet Potion Forever" merged with AMVGG's "Fly/Ride-A-Pet Potion" (`NAME_ALIASES`).
- **Sidebar and Journal (2026-11-13):** the site has a sidebar (Market / Info / Model). Info → Journal: category tiles, picture grids and an entry per item with facts from the official catalog and update notes (`site/journal.json`, built by `build_site.py`) plus our own value and trading data. Value-history range buttons, dates and drag-to-zoom on item pages.
- **Offer features count a pet once per poster per day** (spam / repeat filter, 2026-11-13): no harm in the test, slightly better ranking.
- **Site forecast (2026-11-13):** `elve_model.py forecast` trains the offers + news classifier on all rows with a known 30-day outcome and calls the newest day; `build_site.py` turns `results/direction_30d.csv` into `site/forecast.json`; item pages show it. Runs daily on GitHub (scikit-learn); the calls agree with Kaggle's XGBoost (correlation 0.95 on P(up) and P(down)). Most calls are "no clear move" (2,245 of 2,406), ~130 down, ~30 up.
- **7-day top-20 check (20 Nov):** of the 20 pets the 12 Nov forecast rated most likely to rise 2%+ in 7 days, 7 did (35%, vs the model's 62% average chance and 48% in earlier tests); average change −3.0%. One week, small sample; `checks/top20_rise_7d_2026-11-12.xlsx`, see log.md.
- **Value tiers (27 Nov, `elve_model.py tiers`, `results/tiers_model_30d.md`):** calls get more accurate as value rises (up precision 20% for pets <= 1 up to 52% for > 100; <= 1 up calls lose to repeat-last-change), but top picks beat their tier's average in every tier (+10 to +19% a month). No separate models needed; the rise / drop panel now has value-range buttons (All / ≤10 / 10–60 / 60–100 / 100+). See log.md.
- **Full-history Kaggle results with the stricter scoring are in (2026-11-12, see the summary above and log.md).** The 30-day classifier's gain survives every check. The **size model does not** clear the bar for showing amounts: its rank IC (0.35 for the median, 0.33 for the two-part) is barely above repeat-last-change (0.33), and its 10–90% range covers 82% of all outcomes but only 29% of real moves (it is a narrow band around "no change"). At 7 days half its ranges have zero width. Today's forecast is in `results/forecast_30d.csv`.

## Next steps

1. **Forecast lag fix confirmed (20 Nov):** the daily forecast is as of yesterday and logs a new day each morning. First live 7-day result (12 Nov's calls): up 11/33, down 74/108, top 20 −1.8% vs −0.7% for all pets; one day only, see log.md.
2. **Live track record: built (2026-11-13) for 7 / 30 / 90 days; first results 20 Nov (7 d), 13 Dec (30 d), 11 Feb (90 d).** `forecast.yml` saves each day's calls to `results/forecast_log/30d/<day>.csv.gz` (~33 KB a day); `track_record.py` scores a day once its 30 days are over, from the site's own Elvebredd snapshots, with the backtest's definitions; the Stats tab shows it ("Forecast track record (live)"). First 30-day days scored 12–15 Dec (16 Dec report, log.md): up 27% / down 79% / top 20 +1.9% vs −2.4% for all pets, in a falling market (base rates 4.4% up, 13.8% down); 7 days over 27 days: up 47% / down 74% / top 20 +2.9% a week vs −0.7%. Judge over months against the test (46% up / 53% down / top 20 +15%, rerun 1 Dec). 26 Dec, week by week (log.md): 7-day up calls improved (46% to 61%), down calls slipped (82% to 71%); no clear overall trend yet.
3. **20 Nov: done.** The 7-day top-20 sheet is filled: 7 of 20 rose 2%+ (35%), average −3.0% (see Current state and log.md).
4. README: done (2026-11-13). Keep its results table in step with new tests and the live track record.
5. Trades polling: checked 14 Nov, no full-page polls in 5,897 trades (peak 362 an hour); recheck only if the Stats tab's hourly trade chart shows dips.
6. **Moving offers and trades to `Minuii/adoptme-data` (started 23 Dec; stages in log.md).** Stage 1 is on: the bot saves to both repos, this one is still the one everything reads. **Trial passed 27 Dec: 348 of 348 saves identical; stage 2 is ready, waiting for the user (copy before the site build, see log.md).** From 26 Dec: check the scrape runs for "data repo matches" and no mismatch warnings, then switch the readers (stage 2). Removing the old copies here (stage 3) needs the user's OK. Background:
   **Size and growth (measured 2026-11-13; since 1 Dec full amvgg offers add ~6–7 MB a day, so the pack passes ~500 MB in late January 2027 (261 MB on 23 Dec). The user wants finished months of offers archived monthly; note that removing files from git doesn't shrink history, so a real fix keeps the full stream out of git, e.g. release assets or a separate data repo):** the repo grows ~1.8 MB a day (offers 1.2, value snapshots 0.34, trades 0.25); the pack is ~54 MB, so ~700 MB after a year. No cheap win: offers hold no duplicates and are already ~40 bytes each; merging a day's offer files saves only 12–23% and would add duplicate blobs to history; shorter poster ids save ~1%. `site/data.json` is 3.9 MB but GitHub serves it gzipped (0.6 MB), and own-snapshot history is already trimmed to where the logs fall short. Actions and Kaggle clone with depth 1, so only a full local clone feels it. Revisit when the pack passes ~500 MB: then move finished months of offers out of git (e.g. release archives) and store value snapshots as changes only. Memory too: `features/ad_features.py` and `build_site.py`'s demand.json read every offer ever stored into Python sets; with full amvgg collection, make them work a day at a time (or keep daily counts) before the Pages / forecast runners run out of RAM.
7. Rerun `python elve_model.py amvgg` (7 and 30 days) monthly, and watch the live AMVGG trial on the Stats tab (from ~21 Nov). Promote the 30-day one only if it beats the shown model over a few months. 16 Dec: at 7 days the trial beats the real model on the same 27 days (up 52% vs 47%, top 20 +4.8% vs +2.9%, better on 24 of 27 days); 30 days about even after 4 days. 23 Dec: 7 days still ahead (34 days: top 20 +4.9% vs +3.3%, better on 29), 30 days behind (11 days: +8.1% vs +10.5%). **7-day backtest on the site's own model (23 Dec): better in 5 of 5 months and 19 of 20 weeks, top 20 +7.4 -> +10.7% a week; matches the live trial on the same days (log.md).** **Switched on 23 Dec with the user's OK.** `track_record.SHOWN` names the version the site shows per horizon (7 days: `_amvgg`, so `direction_7d_amvgg.csv` and `forecast_log/7d_amvgg/`); the version without amvgg keeps running in `forecast_log/7d/` as the comparison. To switch back: that line, `forecast.yml` and the backtest file in `build_site.horizon_block`. 30 days stays a trial.
8. Completed trades: first test 23 Dec, no gain (only 1-3 weeks of training days with trades; see log.md). Rerun `python elve_model.py trades` in early March 2027, once February is a full test month.
9. Value tiers (27 Nov): per-tier lists are on the site (value-range buttons on the rise / drop panel). Still open: leave pets <= 1 out of the rise list, or test a per-pet flat band.
10. **Calibration (done 1 Dec):** `elve_model.py calib 12` per horizon → `results/calibration_<H>d.json`; the daily forecast applies it and the site shows calibrated chances. `calib-refit` redoes the curves from the saved predictions (gitignored `calib_preds_<H>d.csv.gz`). Open: 30-day drop and 90-day chances run high in the later-months check; decide whether the site shows them as tested rates or as model scores. Rerun every few months, after model changes, and compare the live track record's hit rates with the calibrated chances.
12. **Drops (26 Dec, log.md):** big-rise and panic-trading (offer jump) features tested at 7 and 30 days: no gain, not used. Retest offer jumps, and "people stop overpaying after a big rise", in March 2027 with more data. **On the site since 26 Dec:** the 7-day drop list has two levels, "Likely to drop" (raw P(down) above `track_record.SURE_DOWN`: 78% right in 8 test months, 88% live) and "Might drop" (51% in tests); the test counts are in `results/drop_levels_7d.csv`. Recheck them after a model change.
11. Optional: size model retry (train the range on movers only), or show the typical past rise / drop size per pet instead.
