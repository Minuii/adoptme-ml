"""Data checks: look for discrepancies between what the site shows, what the model uses and what the sources say.

    python data_check.py        # after build_site.py; writes site/checks.json, prints a summary

Runs in the site build (pages.yml) every 15 minutes, standard library only. Each check gets a status (ok / warn) and
up to a few examples; the Stats tab shows them, and the build log gets a GitHub warning line per failing check. It
never fails the build: a discrepancy is something to look at, not a reason to stop the site.

Started 2026-12-01 after a bug that sat unnoticed since the model was built: Elve's change log follows only one of a
pet's two normal variants, so the model rebuilt the other one as frozen (Balloon Unicorn no potion: 7 vs 194 real).
Check 1 below would have caught it on the first day.
"""
import csv
import gzip
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scraper import DATA, amvgg_variants, item_key as key

SITE = Path("site")
RESULTS = Path("results")
now = datetime.now(timezone.utc)
FC_KEY = {"default no potion": "r-np", "default fly ride": "r-fr", "neon fly ride": "n-fr", "mega fly ride": "m-fr"}
VARIANTS = ("fr", "f", "r", "np")
NOT_ITEMS = {"Add", "Add Big", "Add Small"}  # Elvebredd's "add something" requests (amvgg marks its own with "#")
MIN_FC_PETS = 700  # the model's universe is the ~800 pets on both lists; fewer means names stopped matching

site = json.loads((SITE / "data.json").read_text(encoding="utf-8"))
gg_coef = json.loads((DATA / "amvgg_coefficients.json").read_text(encoding="utf-8")) if (DATA / "amvgg_coefficients.json").exists() else {}
items = {key(it["name"]): it for it in site["items"]}
checks = []


def add(cid, title, bad, total, what, examples, warn_at=0, note="", info=False):
    """bad / total = rows failing; warn when bad > warn_at. examples: short strings. info: a count to know about, never
    a pass or a fail (shown grey, left out of the pass count)."""
    status = "info" if info else "warn" if bad > warn_at else "ok"
    checks.append({"id": cid, "title": title, "status": status, "bad": bad, "total": total,
                   "summary": f"{bad:,} of {total:,} {what}", "note": note, "examples": examples[:8]})


def off(a, b):  # how far apart two positive values are, as a factor (1 = equal)
    return max(a, b) / min(a, b) if a and b and a > 0 and b > 0 else None


# 1. The model's value vs the list: the forecast must be about the value the site shows (this is the check that would
#    have caught the frozen normal variants). Flags rows more than 1.5x off; a few % off is normal (the forecast is as
#    of yesterday, the list is newer).
for h in (30, 7, 90):
    f = RESULTS / f"direction_{h}d.csv"
    if not f.exists():
        continue
    head, *rows = f.read_text(encoding="utf-8").splitlines()
    bad, total, ex, pets = 0, 0, [], set()
    for r in csv.DictReader(rows):
        pets.add(r["name"])
        it, k = items.get(key(r["name"])), FC_KEY.get(r["label"])
        now_v = it and k and it["E"].get(k)
        if not now_v:
            continue
        total += 1
        x = off(float(r["value"]), now_v)
        if x and x > 1.5:
            bad += 1
            ex.append(f'{r["name"]} {r["label"]}: model {float(r["value"]):g}, list {now_v:g}')
    add(f"model_vs_list_{h}d", f"{h}-day forecast uses the list's value", bad, total,
        "forecast rows are more than 1.5x off Elvebredd's value today", sorted(ex, key=len))
    add(f"forecast_pets_{h}d", f"{h}-day forecast covers the usual pets", int(len(pets) < MIN_FC_PETS), 1,
        f"forecasts cover fewer than {MIN_FC_PETS} pets ({len(pets)} pets)", [])
    asof = datetime.strptime(head.removeprefix("# as of ")[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    age = (now - asof).days
    add(f"forecast_age_{h}d", f"{h}-day forecast is recent", int(age > 3), 1,
        f"forecast files are over 3 days old (as of {asof.date()}, {age} days ago)", [])

# 2. Same pet, two lists: in Frost Dragon units the lists should roughly agree. A pet 4x+ apart is usually a name
#    matched to the wrong item, a list typo, or one list not updating that pet.
fd = items.get(key("Frost Dragon"))
if fd:
    pairs, ex = 0, []
    for it in items.values():
        if it["cat"] != "pets":
            continue
        for k in ("r-fr", "n-fr", "m-fr"):
            e, a = it["E"].get(k), it["A"].get(k)
            if not e or not a or e < 1:  # under 1 Elve value both lists are coarse; ratios mean little
                continue
            pairs += 1
            x = off(e / fd["E"]["r-fr"], a / fd["A"]["r-fr"])
            if x and x > 4:
                ex.append((x, f'{it["name"]} {k}: Elvebredd {e:g}, amvgg {a:g} ({x:.1f}x apart in Frost Dragons)'))
    ex.sort(reverse=True)
    add("lists_agree", "The two lists roughly agree", len(ex), pairs,
        "pet variants (worth 1+ on Elvebredd) are 4x+ apart between the lists, in Frost Dragon units",
        [s for _, s in ex], warn_at=max(10, pairs // 50),
        note="Some disagreement is normal; a long or growing list, or a pet far apart on every variant, is worth a look.")

# 3. Neon >= normal and mega >= neon on each list (same potion). Breaking it usually means a parsing or matching error.
bad, total, ex = 0, 0, []
for it in items.values():
    if it["cat"] != "pets":
        continue
    for src in ("E", "A"):
        v = it[src]
        for p in VARIANTS:
            r, n, m = v.get(f"r-{p}"), v.get(f"n-{p}"), v.get(f"m-{p}")
            if r and n and m:
                total += 1
                if not (n >= r * 0.95 and m >= n * 0.95):
                    bad += 1
                    ex.append(f'{it["name"]} {"Elvebredd" if src == "E" else "amvgg"} {p}: normal {r:g}, neon {n:g}, mega {m:g}')
add("kind_order", "Neon is worth more than normal, mega more than neon", bad, total,
    "pet / potion combinations break that order on a list", ex, warn_at=5)

# 4. The change log vs the list: a variant whose logged history doesn't end at today's value. The site falls back to its
#    own snapshots for these, but the model has no such fallback, so this is the list of values it may have wrong.
for src, name in (("E", "Elvebredd"), ("A", "amvgg")):
    per, ex = Counter(), []
    tot = Counter()
    for it in items.values():
        for k, h in (it.get("hist", {}).get(src) or {}).items():
            now_v = it[src].get(k)
            if not h or not now_v:
                continue
            tot[k] += 1
            x = off(h[-1][1], now_v)
            if x and x > 1.05:
                per[k] += 1
                if x > 1.5:
                    ex.append((x, f'{it["name"]} {k}: log ends at {h[-1][1]:g}, list says {now_v:g}'))
    ex.sort(reverse=True)
    bad = sum(per.values())
    # the model's own variants are the ones that matter; the rest are listed for information
    model = [k for k in ("r-np", "r-fr", "n-fr", "m-fr") if tot[k]]
    shares = ", ".join(f"{k} {per[k] / tot[k]:.0%}" for k in sorted(tot, key=lambda k: -per[k] / tot[k]) if per[k])
    add(f"log_vs_list_{src}", f"{name}'s change log ends at today's value", bad, sum(tot.values()),
        "logged variants end more than 5% away from the list (share off, by variant: " + (shares or "none") + ")",
        [s for _, s in ex], info=True,  # informational: most of these are known unlogged variants
        note="Known: Elvebredd logs only some variants, and for many pets only one of the two normal ones; the model "
             "skips the ones its log stopped following. Watch the neon / mega fly ride share: it should stay near 0."
             if src == "E" else "")
    for k in ("n-fr", "m-fr"):  # Elve: the model trusts these completely. amvgg: only the live amvgg trial uses its log
        if tot[k]:
            add(f"log_vs_list_{src}_{k}", f"{name}'s log is complete for {k}", per[k], tot[k],
                f"{k} log histories end more than 5% off the list", [s for _, s in ex if f" {k}:" in s],
                warn_at=max(3, tot[k] // 100) if src == "E" else tot[k] // 20,
                note="" if src == "E" else "Only the amvgg trial forecast reads amvgg's log; the real forecast doesn't.")

# 5. Names in trade offers and completed trades that match no item on the site (a missing alias in NAME_ALIASES, or a
#    new item one list doesn't have yet). Last 2 days.
cut = (now - timedelta(days=2)).strftime("%Y-%m-%d")
miss, seen = Counter(), 0
for src in ("amvgg", "elve"):
    for d in sorted((DATA / "ads" / src).glob("20*")):
        if d.name < cut:
            continue
        for f in d.glob("*.jsonl.gz"):
            try:
                for line in gzip.open(f, "rt", encoding="utf-8"):
                    a = json.loads(line)
                    for x in a["give"] + a["get"]:
                        if x.startswith("#") or x.partition("|")[0] in NOT_ITEMS:
                            continue
                        seen += 1
                        n = x.partition("|")[0]
                        if key(n) not in items:
                            miss[n] += 1
            except (EOFError, OSError, json.JSONDecodeError):
                pass
for f in sorted((DATA / "trades").glob("*.jsonl")):
    if f.stem < cut:
        continue
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            t = json.loads(line)
        except json.JSONDecodeError:
            continue
        for s in t.get("sides", []):
            for i in s["items"]:
                seen += 1
                if key(i["name"]) not in items:
                    miss[i["name"]] += 1
bad = sum(miss.values())
add("names_match", "Item names in offers and trades are recognised", bad, seen,
    f"item mentions in the last 2 days' offers and trades match no item on the site ({len(miss)} names)",
    [f"{n} ({c:,}x)" for n, c in miss.most_common(8)], warn_at=seen // 200)

# 6. Two site items whose names match the same way (would merge data from different items).
k2 = Counter(key(it["name"]) for it in site["items"])
dup = [f"{k} ({c} items)" for k, c in k2.items() if c > 1]
add("names_unique", "Every site item has its own name key", len(dup), len(k2), "name keys are shared by more than one item", dup)

# 7. Values that can't be right: zero, negative, or not numbers.
bad, total, ex = 0, 0, []
for it in items.values():
    for src in ("E", "A"):
        for k, v in it[src].items():
            total += 1
            if not isinstance(v, (int, float)) or v <= 0:
                bad += 1
                ex.append(f'{it["name"]} {src} {k}: {v!r}')
add("values_positive", "All values are positive numbers", bad, total, "values are zero, negative or not numbers", ex)

# 8. The site shows what each list says: every value in data.json against the list's newest saved copy (0.1% tolerance).
#    Catches build-side bugs the other checks can't see, because they read the site's own numbers (until 1 Dec, values
#    were rounded to 4 decimals: 162 of them were off, e.g. amvgg 0.00925 shown as 0.0092).
ELVE_COL = {f"{v}-{p}": f"{v}value - {c}" for v in "rnm" for p, c in (("fr", "fly&ride"), ("f", "fly"), ("r", "ride"), ("np", "nopotion"))}
GG_COL = {"r-fr": "regularValue", "n-fr": "neonValue", "m-fr": "megaValue", "r-np": "npRegularValue", "n-np": "npNeonValue",
          "m-np": "npMegaValue", "r-r": "rValue", "r-f": "fValue", "n-r": "nrValue", "n-f": "nfValue", "m-r": "mrValue", "m-f": "mfValue"}
for src, folder, name, cols in (("E", "elve", "Elvebredd", ELVE_COL), ("A", "amvgg", "amvgg", GG_COL)):
    snaps = sorted((DATA / "values" / folder).glob("*.json.gz"))
    if not snaps:
        continue
    raw = {}  # (item key, variant) -> every value the list gives it (Elvebredd lists some pets twice)
    for i in json.loads(gzip.decompress(snaps[-1].read_bytes())):
        pet = i.get("type", i.get("kind")) == "pets"
        # amvgg.com doesn't show most pets' stored ride / fly / no-potion values; it works them out from fly ride. The
        # site copies that (scraper.amvgg_variants), so compare with what amvgg.com shows, not the stored fields.
        shown = amvgg_variants(i, gg_coef) if src == "A" and pet else {}
        for k, col in (cols.items() if pet else (("v", "value"),)):
            try:
                x = float(shown[k] if k in shown else i.get(col))
            except (TypeError, ValueError):
                continue
            if x > 0:
                raw.setdefault((key(i["name"]), k), []).append(x)
    bad, total, ex = 0, 0, []
    for (ik, k), xs in raw.items():
        it = items.get(ik)
        v = it and it[src].get(k)
        if v is None:
            continue
        total += 1
        if not any(abs(v - x) <= x * 0.001 for x in xs):
            bad += 1
            ex.append(f'{it["name"]} {k}: site {v:g}, {name} {"/".join(f"{x:g}" for x in xs)}')
    add(f"site_matches_{folder}", f"The site shows {name}'s values", bad, total,
        f"values on the site differ from {name}'s newest saved list", ex,
        note="The site is built from the same copy, so any difference is a bug in the site build.")

# 9. How fresh the lists are in the site data (the collectors' own health check covers the raw data).
for src, at in (("Elvebredd", site.get("elve_at")), ("amvgg", site.get("amvgg_at"))):
    if at:
        t = datetime.fromisoformat(at.replace("Z", "+00:00"))
        t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
        hrs = (now - t).total_seconds() / 3600
        add(f"fresh_{src.lower()}", f"{src}'s list is fresh", int(hrs > 3), 1, f"lists last checked over 3 hours ago ({hrs:.0f} h)", [])

warn = [c for c in checks if c["status"] == "warn"]
scored = [c for c in checks if c["status"] != "info"]
(SITE / "checks.json").write_text(json.dumps({"built": now.isoformat(timespec="minutes"), "checks": checks},
                                             separators=(",", ":")), encoding="utf-8")
for c in checks:
    print(f'{ {"warn": "WARN", "ok": "ok  ", "info": "info"}[c["status"]]} {c["title"]}: {c["summary"]}')
    for e in c["examples"][:3] if c["status"] == "warn" else []:
        print("       ", e)
for c in warn:  # shows as an annotation on the GitHub run
    print(f'::warning title=Data check: {c["title"]}::{c["summary"]}')
print(f"{len(scored) - len(warn)} of {len(scored)} checks ok ({len(checks) - len(scored)} for information only)")
