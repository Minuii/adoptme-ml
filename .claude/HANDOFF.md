# Delegation brief: site test (2026-12-01)

Read this instead of the chat. Project overview: `HANDOFF.md` in the repo root (read its "Rules and gotchas").

## What to test
The Adopt Me value site: https://minuii.github.io/adoptme-ml/ (live). A local copy of the same build runs at
http://localhost:8767 (may be slightly newer). Single page: `site/index.html` (d3, hash routes like `#frost-dragon`,
`#stats`, `#wanted`). Data files it loads (all public, fetch them directly): `data.json` (items, values on both lists,
histories), `forecast.json`, `activity.json`, `demand.json`, `traded.json`, `stats.json`, `checks.json`, `ads.json`,
`journal.json`, `trades.json` (code-locked tab, code 6767).

Two lists: "List A" = amvgg, "List B" = Elvebredd. The site hides source names on purpose (`HIDE_SOURCES = true`):
showing "amvgg" / "Elvebredd" / their URLs anywhere a visitor can see is a bug. Raw data for cross-checks is in the repo:
`data/values/<elve|amvgg>/*.json.gz` (newest = current list), `data/elve_updates/`, `data/amvgg_updates/`,
`data/trades/*.jsonl`, `data/ads/`, `results/direction_<7|30|90>d.csv` (forecasts), `results/both_model*_folds.csv`.

## Recently changed (most likely to have bugs)
- Item pages: "Wanted vs offered" chart (Wanted / Offered toggles, % / Number), "How to read this?" fold-out.
- Value history charts: logged history + this site's own checks, unlogged change ringed in yellow (e.g. Crystal Egg on
  List A). The 30d / 1y changes in the header must agree with the chart (`histFor` in index.html).
- Outlook cards: a 4th "Normal Fly Ride" card for pets over 10 (only after the 2 Dec forecast; today's forecast still
  has 3 variants).
- Stats tab: "Most traded" (period buttons, pets/other, search), "Data checks" section.
- Values were rounded to 4 decimals until today (fixed).

## Known and accepted (don't report)
- Today's forecasts were made before a model fix: ~32 rows are off the list value (Data checks shows 3 warnings).
- Trades only since 11 Nov 2026; own list copies only since 11 Nov 2026.
- Many List B variants aren't in its change log; the chart falls back to own checks / archived copies on purpose.

## Rules
- **Read only. Do not edit, commit or push anything. No file writes in the repo.**
- No trader names or ids may appear on the site (privacy rule). Report any you see.
- Report each finding as: what, where (URL / tab / item), steps, expected vs actual, evidence (numbers, quotes,
  file + field), severity (high = wrong number / broken feature / privacy; medium = misleading; low = polish).
- Prefer evidence from the data files and source over impressions. Say clearly when something is a guess.
- Keep the final report under ~600 words, findings ranked by severity.
