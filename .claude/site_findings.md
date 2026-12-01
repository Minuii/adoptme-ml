# Site test findings to audit (5 testers, 2026-12-01)

Claims from five Sonnet testers. Each is a CLAIM until reproduced. IDs: P = young player, T = trade advisor,
V = value manager, F = forecast skeptic, Q = phone/privacy/QA.

## Numbers / data
- P2: Neon Cow List B header "30d +7.5%" should be ~+4.3%: log has 82 (31 Oct) → 85.5 now, but the page uses sparse
  archive copies (79.5 on 6 Oct) because the log's last entry (85.0, 18 Nov) misses today's 85.5 (histFor falls back
  whenever the log doesn't end within 0.5% of today). May affect many variants and the "Biggest rise" sort.
- V1: 30d / 1y changes for items newer than the window use their first value as the start value ("since release"
  shown as 30d/1y). Haetyphoon List A r-fr 30d −94.7% though 24 days old; 1,116 List B variants get a 1y this way.
  (Note: index.html change() was changed today to allow cut >= min(first point, log start).)
- T3: activity.json rounds latest-trade side totals to 3 decimals (build_site.py round(x,3) ~line 390): cheap items
  show "0.005 ⇄ 0.005 fair" when exact is 0.0047 vs 0.0055; 39 sides lose their label (0.0004 → 0.0); 285 of 7,185
  fair/not-fair verdicts flip.
- T1: latest-trade "% more" is asymmetric (worthLine: round((y/x-1)*100)); mirrored trades show 9% vs 10%; when y<x
  it understates (22% shown, true ~29%).
- T2: "fair" threshold differs: item page rounds then |d|<5 vs Trades tab max/min-1<5% (Frost Dragon 305.5 vs 320 =
  4.7%: item page "5% more", Trades tab "Fair").
- T10: Compare "About even" uses |d|<5 relative to side A (asymmetric); Offers "Fair" and "asks +5%" bins overlap.
- P8: trade counts differ: Frost Dragon item page 889 completed trades vs Stats Most traded 862 (Cow 2,538 vs 2,333;
  Turtle 1,964 vs 1,857). Guess: item page sums per variant, so a trade with two variants counts twice.
- T5: item card / Most wanted tab count every listing (no once-per-poster-per-day filter); the Wanted vs offered chart
  dedupes. Chocolate Chip Bat Dragon A r-fr 7d: 9,563 offered raw vs 4,178 poster-days.
- T4: Crystal Egg card "Wanted about as often as offered" (705 vs 780 raw) vs chart "asked for 1.8× as often as
  offered" (shares of different totals) on the same page.
- T6: List B share denominators include "Add" / "Add Big" / "Add Small" (~16% of wanted mentions) in demand.json
  (build_site demand build passes them through vk); List A excludes its "#" markers.
- P5 / T7: "≈ 0 Frost Dragons (FR)" for Crystal Egg (0.00023 FD truncated to 0).
- P6: item activity headline ("Offered more often than wanted") is over all variants while the line under it is the
  chosen variant, which can say the opposite (Mega Turtle List B: 61 wanted vs 20 offered under an "offered more" verdict).
- P7: List A "demand High" for Cow / Turtle while offers show offered >> wanted. (Possibly just two different sources;
  judge whether it's a site bug or expected.)
- V3: Dylan, Pistachio, River are pets on the site but List A lists them as eggs with one value (A.v); the pet
  variant selector can't reach it; List B has them at 0.
- V2: List B typo duplicates appear as separate items (Basilik/Basilisk, Partidge/Partridge, Raccoon/Racoon,
  Snow/Snowy Mammoth, Skeleton Wing Glider 0.7 vs Skeleton Winged Glider 2.25, Auroa/Aurora Fox Sticker, ...).
- V4: possible unmatched pairs: Copter Hat (A) vs Copter Cap (B); Cloud Car (A) vs Cloud (B). Guess.
- V5: 325 repeated identical history points (amvgg demand-only log entries), cosmetic.
- T polish: "Ti� De Nadal" mojibake name.

## Forecast / honesty
- F1: shown "chance" is a raw model probability, higher than backtest hit rates (mean P(up) on up calls 56% at 30 d
  vs 44% backtest hit rate; live 7 d 36%); "Likely up" shown at 51% (P9). No calibration caveat.
- F2: rise panel ranks one row per pet by P(up); the backtest "top 20 gained +14%" ranks variants by P(up)−P(down);
  overlap 10 of 20. Tier buttons don't change the backtest sentence.
- F3: 115 of 2,415 forecast rows differ from the list value at all (data check only flags >1.5x: 32). Hedgehog r-np
  forecast from 118.5 while list 110.5, chip "▼ 95%".
- F4: live record counts overlapping days as if independent ("131 of 362").
- F5: README numbers vs results files: "85% at 30 days don't move" vs always-flat accuracy ~77%; "7–8% by chance" vs
  base rates ~10% up / 12.5% down; 90 d "+23%" mean vs median +13.5% with 3 of 13 months negative.
- F6: data check "change log ends at today's value" can never warn (warn_at = total) but shows green and counts as a pass.
- F7 / P1: Values-list ▲/▼ chips look like price changes; they show a forecast for a different variant than the row
  (row = fly ride values, chip = normal no potion call). Hedgehog "▼ 95%".
- F8: backtest months include partial months weighted equally (7 d 2026-11 n_test 12,030 vs ~70,000).

## Privacy / source hiding
- Q1: ads.json keeps List A offer ids (5th field) that point to the source's own offer page (amvgg.com/trade/<id>);
  link is removed on the page but the id is public. Unverified whether that page shows trader names.
- Q3: item images hot-link elvebredd.com (460) and amvgg.com (53): source names visible in devtools / network.

## UX
- P3: Values search "crystal egg" finds nothing (category defaults to Pets), no hint.
- P4: stray "null" text on non-pet item pages (replaceChildren gets null outlook).
- P11: chart note calls archive.org copies "this site's own checks" (Neon Cow List B "From 21 Jan 2026: this site's
  own checks").
- P12: Compare chart uses only the change log (complete(), not histFor): Crystal Egg missing from List A chart; no
  quantity input.
- Q2: browser Back skips views (only history.replaceState is used).
- Q4: first load ~1.95 MB gzip; forecast.json fetched 3–4×, checks.json 3× per session.
- Q5: phone tab bar scrolls sideways with Trades/Journal/Stats off screen; small tap targets (~16–19px).
- Q6: light-mode contrast ~2.8:1 for .dim text and footer.
- Q9 / T: Elve "Add" shows as an item chip in Offers ("includes “Add” / Can't value").
- T9: Trades tab "Most lopsided" topped by junk (+6,316,567% for 3.79 vs 0.0001).
- T8: "first side got N% more" wording unclear; P13: UTC vs local times; demand chart single x-tick; F/R/N/M toggles
  are single letters.
