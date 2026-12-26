"""Data checks: look for discrepancies between what the site shows, what the model uses and what the sources say.
Project: https://github.com/Minuii/adoptme-ml (site: https://minuii.github.io/adoptme-ml/)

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

from scraper import DATA, ELVE_SNAP as ELVE_COL, GG_SNAP as GG_COL, NOT_ITEMS, amvgg_variants, item_key as key
from track_record import KEYS as FC_KEY, SHOWN

SITE = Path("site")
RESULTS = Path("results")
now = datetime.now(timezone.utc)
VARIANTS = ("fr", "f", "r", "np")
MIN_FC_PETS = 700  # the model's universe is the ~800 pets on both lists; fewer means names stopped matching

site = json.loads((SITE / "data.json").read_text(encoding="utf-8"))
gg_coef = json.loads((DATA / "amvgg_coefficients.json").read_text(encoding="utf-8")) if (DATA / "amvgg_coefficients.json").exists() else {}
items = {key(it["name"]): it for it in site["items"]}
checks = []


def add(cid, title, bad, total, what, examples, warn_at=0, note="", info=False, summary=None):
    """bad / total = rows failing; warn when bad > warn_at. examples: short strings. info: a count to know about, never
    a pass or a fail (shown grey, left out of the pass count)."""
    status = "info" if info else "warn" if bad > warn_at else "ok"
    checks.append({"id": cid, "title": title, "status": status, "bad": bad, "total": total,
                   "summary": summary or f"{bad:,} of {total:,} {what}.", "note": note, "examples": examples[:8]})


def off(a, b):  # how far apart two positive values are, as a factor (1 = equal)
    return max(a, b) / min(a, b) if a and b and a > 0 and b > 0 else None


# 1. The model's value vs the list: the forecast must be about the value the site shows (this is the check that would
#    have caught the frozen normal variants). Flags rows more than 1.5x off; a few % off is normal (the forecast is as
#    of yesterday, the list is newer).
for h in (30, 7, 90):
    f = RESULTS / f"direction_{h}d{SHOWN.get(h, '')}.csv"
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
    add(f"model_vs_list_{h}d", f"The {h}-day forecast starts from the right values", bad, total,
        "forecasts start from a value far away from Elvebredd's value today", sorted(ex, key=len))
    add(f"forecast_pets_{h}d", f"The {h}-day forecast covers enough pets", int(len(pets) < MIN_FC_PETS), 1,
        "", [],
        summary=f"It covers {len(pets)} pets. We expect at least {MIN_FC_PETS}.")
    asof = datetime.strptime(head.removeprefix("# as of ")[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
    age = (now - asof).days
    add(f"forecast_age_{h}d", f"The {h}-day forecast is recent", int(age > 3), 1,
        "", [],
        summary=f"It was made on {asof:%d %B %Y}. We expect one from the last 3 days.")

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
    add("lists_agree", "The two lists roughly agree with each other", len(ex), pairs,
        "pet versions are worth at least 4 times more on one list than on the other, counted in Frost Dragons",
        [s for _, s in ex], warn_at=max(10, pairs // 50),
        note="It's normal for the lists to disagree now and then. It only matters if there are many of these, or if every version of a pet is far apart.")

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
    "times a list has it the other way round", ex, warn_at=5)

# 4. The change log vs the list: a variant whose logged history doesn't end at today's value. The site falls back to its
#    own snapshots for these, but the model has no such fallback, so this is the list of values it may have wrong.
NAMES = {f"{a}-{b}": f"{x} {y}" for a, x in (("r", "normal"), ("n", "neon"), ("m", "mega"))
         for b, y in (("fr", "fly ride"), ("f", "fly"), ("r", "ride"), ("np", "no potion"))} | {"v": "items without versions"}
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
    shares = ", ".join(f"{NAMES.get(k, k)} {per[k] / tot[k]:.0%}" for k in sorted(tot, key=lambda k: -per[k] / tot[k]) if per[k])
    add(f"log_vs_list_{src}", f"The changes {name} published lead to today's value", bad, sum(tot.values()),
        "value histories end more than 5% away from today's value, because some changes were never published "
        "(" + (shares or "none") + ")",
        [s for _, s in ex], info=True,  # informational: most of these are known unlogged variants
        note="We know about this. Elvebredd doesn't publish every version's changes, and for many pets only one of the two "
             "normal ones. The forecast skips the versions it stopped publishing."
             if src == "E" else "")
    FULL = {"n-fr": "neon fly ride pets", "m-fr": "mega fly ride pets"}
    for k in FULL:  # Elve: the model trusts these completely. amvgg: the 7-day forecast uses its log
        if tot[k]:
            add(f"log_vs_list_{src}_{k}", f"We have all of {name}'s changes for {FULL[k]}", per[k], tot[k],
                f"{FULL[k][:-5]} histories end more than 5% away from today's value", [s for _, s in ex if f" {k}:" in s],
                warn_at=max(3, tot[k] // 100) if src == "E" else tot[k] // 20,
                note="" if src == "E" else "Only the 7-day forecast uses amvgg's changes.")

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
                        if x.startswith("#") or x.partition("|")[0].strip().lower() in NOT_ITEMS:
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
add("names_match", "We recognise the items in offers and trades", bad, seen,
    f"items in offers and trades from the last 2 days have a name we don't know ({len(miss)} different names)",
    [f"{n} ({c:,}x)" for n, c in miss.most_common(8)], warn_at=seen // 200)

# 6. Two site items whose names match the same way (would merge data from different items).
k2 = Counter(key(it["name"]) for it in site["items"])
dup = [f"{k} ({c} items)" for k, c in k2.items() if c > 1]
add("names_unique", "No two items are mixed up", len(dup), len(k2), "names belong to more than one item", dup)

# 7. Values that can't be right: zero, negative, or not numbers.
bad, total, ex = 0, 0, []
for it in items.values():
    for src in ("E", "A"):
        for k, v in it[src].items():
            total += 1
            if not isinstance(v, (int, float)) or v <= 0:
                bad += 1
                ex.append(f'{it["name"]} {src} {k}: {v!r}')
add("values_positive", "Every value is a real number above zero", bad, total, "values are zero, below zero or not a number", ex)

# 8. The site shows what each list says: every value in data.json against the list's newest saved copy (0.1% tolerance).
#    Catches build-side bugs the other checks can't see, because they read the site's own numbers (until 1 Dec, values
#    were rounded to 4 decimals: 162 of them were off, e.g. amvgg 0.00925 shown as 0.0092).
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
    add(f"site_matches_{folder}", f"This site shows the same values as {name}", bad, total,
        f"values on this site are different from {name}'s newest list", ex,
        note="These should always be the same. If not, it's a mistake on our side.")

# 9. How fresh the lists are in the site data (the collectors' own health check covers the raw data).
for src, at in (("Elvebredd", site.get("elve_at")), ("amvgg", site.get("amvgg_at"))):
    if at:
        t = datetime.fromisoformat(at.replace("Z", "+00:00"))
        t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
        hrs = (now - t).total_seconds() / 3600
        add(f"fresh_{src.lower()}", f"{src}'s list is up to date", int(hrs > 3), 1, "", [],
            summary=f"We last checked it {hrs:.1f} hours ago. That should never be more than 3 hours.")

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
