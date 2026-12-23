# Adopt Me value tracker and forecast

**Live site: https://minuii.github.io/adoptme-ml/**

A value list for Adopt Me (Roblox) pets that puts the two big community value lists, [Elvebredd](https://elvebredd.com)
and [amvgg](https://amvgg.com), side by side, with every logged value change, real trading activity, and a model that
forecasts which pets' Elvebredd values are likely to rise or drop over the next 7, 30 or 90 days. The forecasts are
checked against what actually happened, in public, on the site.

Not affiliated with Adopt Me, Uplift Games, Elvebredd or amvgg.

## What the site shows

- **Values:** every item on both lists (about 3,500), filterable by variant (normal / neon / mega, fly / ride), rarity,
  category and amvgg demand, with 30-day and 1-year changes. A side panel lists the 20 pets most likely to rise or drop.
- **Item pages:** current value on both lists, value history charts (1M to all, or drag to zoom), the model's outlook,
  completed trades and trade offers from the last 7 days, and how the item actually trades against its listed value.
- **Most wanted:** pets and items ranked by how often trade offers asked for them in the last 7 days, against how
  often they were offered.
- **Journal:** every pet and item by category, each with facts from the game's own catalog and update notes (where it
  comes from, which egg, whether it's still sold), its values, trading and the update notes that name it.
- **Value changes, Compare, Offers, Stats:** the change feed, a two-sided trade calculator, recent trade offers
  (no trader names), and data totals plus the forecast's live track record (with and without amvgg's value
  moves as extra model input).

## How it works

```
scraper.py (every 15 min, GitHub Actions)  ->  data/          value lists, change logs, completed trades, offers, news
elve_model.py forecast (daily)             ->  results/       30 / 7 / 90-day calls, plus a saved copy of each day's calls
build_site.py (every 15 min)              ->  site/*.json    -> GitHub Pages
track_record.py                            ->  scores each saved day's calls once its 7 / 30 / 90 days are over
```

1. **Collection.** A bot reads both value lists hourly, Elvebredd's and amvgg's change logs, amvgg's completed trades
   and both sites' trade offers every 15 minutes (trades every 5), and the official update posts from playadopt.me.
   Elvebredd's change log goes back to September 2023 (61,000+ changes), which is the model's training history.
2. **Model.** Gradient boosting (logistic regression at 90 days) on one row per pet variant per day. It predicts
   whether Elvebredd's value moves up, down or neither (by 2% / 5% / 10% at 7 / 30 / 90 days) from:
   the pet's own value history (recent changes, how often and how long ago it moved), what its other variants just did,
   the mood of the market and of its rarity, how often it is wanted versus offered in trade ads (counted once per
   poster per day, so spam doesn't count), and game news (new pets, pets leaving or returning).
   It predicts three variants per pet (normal no potion, neon fly ride, mega fly ride), the ones Elvebredd logs reliably,
   plus normal fly ride for pets worth more than 10.
3. **Testing.** Walk-forward by month: the model is trained only on data from before each test month (with a gap as
   long as the horizon), so it never sees the future. Features for a day use data up to the end of that day only.

## Results

Walk-forward tests, offers + news model (plus amvgg's value changes at 7 days), compared with "repeat the last change" and with the average pet.
"Up calls right" = share of "likely up" calls that rose by the threshold; "top 20" = mean change of the 20 strongest
up calls, with new picks every horizon so each bet counts once.

| Horizon | Threshold | Test months | Up calls right | Down calls right | Top 20 change | All pets | Repeat last change: up right, top 20 |
|---|---|---|---|---|---|---|---|
| 7 days | 2% | 5 | 61% | 67% | +10.3% | −0.2% | 20%, +1.9% |
| **30 days** | 5% | 17 | 46% | 53% | **+15.0%** | +0.2% | 30%, +5.6% |
| 90 days | 10% | 14 | 49% | 48% | +22% | +0.6% | 36%, +15% |

The 7-day row covers August to 15 December 2026 only, because amvgg's change log starts in June 2026. On the same
months the version without amvgg scored 56% / 67% / +6.7%; over 19 months it scored 52% / 57% / +6.2%. In live use the
gain from amvgg has been smaller: the top 20 made +4.9% a week against +3.3% over 34 days.

At 30 days the gain holds without penny pets and for each variant, and the top 20 beat the average pet in
17 of 17 months (median month +12.5%; the mean is lifted by a few strong months). Most values don't move in a given
month (about 77% at 30 days in the tested months), so the model calls few moves; when it does, it is right 46% (up)
to 53% (down) of the time, against about 11% each way by chance. The 90-day figure rests on 14 months, 1 of them
negative; its median is +17%, and five strong months in a row (+46% to +63%) lift the mean to +22%.
(Rerun 1 Dec 2026 after the model stopped using normal variants Elvebredd's log no longer follows; before: 30 days
44% / +14.0%.)

The percentages the site shows next to a call are the model's scores. They run higher than how often calls came
true in these tests (for example, "likely up" at 30 days averages a score of 56% against 46% coming true), so the
site states the tested rates next to them.

**What didn't work** (kept here on purpose):

- *amvgg moves first, Elvebredd follows* was the starting idea. As a plain rule it is worse than repeating the last
  change. As model features amvgg's changes do help at 7 days (5 of 5 test months, and live), so the 7-day forecast uses
  them since 23 Dec 2026. At 30 days they are behind in the live trial and stay out.
- *Predicting how much* a value will move: the expected change and its 10–90% range barely beat "repeat the last
  change", and the range covered only 29% of real moves. The site shows chances, not amounts.
- *Gradient boosting at 90 days* lost to plain logistic regression, which the 90-day forecast now uses. (In the
  1 Dec 2026 rerun its top 20 caught up, +22.6% vs +22.1%, but its up calls were right only 37% of the time vs 49%.)

These are tests on past data. **The live track record** on the site's Stats tab scores the real daily calls, made
before the outcome, once their 7 / 30 / 90 days are over (first results 20 Nov 2026 for 7 days, 13 Dec for 30 days).

Full numbers: `results/*.md`. Every decision and finding, in order: `log.md`.

## Running it

```bash
python scraper.py auto            # one collection run (standard library only)
python build_site.py              # build site/*.json from data/
python -m http.server 8767 -d site
pip install -r requirements.txt   # for the model
H=30 python elve_model.py forecast   # today's 30-day calls (about 10 minutes, ~5 GB RAM)
H=30 python elve_model.py both       # walk-forward test; slow (1 h+), faster on a GPU with xgboost
python tests/test_scraper.py && python tests/test_track_record.py
```

`HANDOFF.md` describes every file, the rules (name matching, no leakage, git workflow with the bot) and the current state.

## Data and permissions

All data is in `data/` and public. Elvebredd's value change pages and amvgg's pages are public.
The site shows items and aggregates only: no trader names or ids. Pictures and item facts come from playadopt.me
(houses from amvgg).
