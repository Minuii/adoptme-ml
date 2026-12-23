"""Offers tab search: every item's trade offers from the last 30 days, one file per item (site/offers/<slug>.json).
Project: https://github.com/Minuii/adoptme-ml (site: https://minuii.github.io/adoptme-ml/)

Run after build_site.py (it reads site/data.json for the item names). Items only: no trader names or ids, no offer ids.
A poster who lists the same offer more than once a day counts once (their newest listing). An item's busiest days are
trimmed to PER_DAY offers, spread evenly over the day, so a popular pet's file still covers the whole 30 days; the file
says how many there were before trimming.
"""
import json, re, sys, unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from offer_cache import per_day, read_lines, signature_of
from scraper import DATA, NOT_ITEMS, item_key as key

SITE = Path(__file__).parent / "site"
OUT = SITE / "offers"
DAYS, PER_DAY = 30, 100


def slug(name):  # the same as slug() in site/index.html
    s = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


names = {key(i["name"]): i["name"] for i in json.loads((SITE / "data.json").read_text(encoding="utf-8"))["items"]}
cut = (datetime.now(timezone.utc) - timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M")  # UTC, no zone suffix
T0 = datetime.fromisoformat(cut)


@lru_cache(maxsize=None)
def item_of(raw):
    name = raw.partition("|")[0]
    return None if name.startswith("#") or name.strip().lower() in NOT_ITEMS else names.get(key(name))


def day_offers(rows):
    """One day's offers per item: ({item: (offers before trimming, [(site, time, gives, wants)] oldest first)}, offers)."""
    latest = {}  # newest listing per (site, poster, what they give, what they want)
    for code, a in rows:
        k = (code, a.get("owner") or a["id"], tuple(sorted(a["give"])), tuple(sorted(a["get"])))
        if k not in latest or a["t"] > latest[k][1]:
            # interned: each name is stored once in the cache, not millions of times
            latest[k] = (code, a["t"][:16], [sys.intern(x) for x in a["give"]], [sys.intern(x) for x in a["get"]])
    by_item = defaultdict(list)
    for ad in latest.values():
        for n in {item_of(x) for x in ad[2] + ad[3]} - {None}:
            by_item[n].append(ad)
    out = {}
    for n, xs in by_item.items():
        xs.sort(key=lambda a: a[1])
        out[n] = (len(xs), xs if len(xs) <= PER_DAY else [xs[int(i * len(xs) / PER_DAY)] for i in range(PER_DAY)])
    return out, len(latest)


files = [(code, f) for src, code in (("amvgg", "A"), ("elve", "E")) for d in sorted((DATA / "ads" / src).glob("20*"))
         if d.name >= cut[:10] for f in sorted(d.glob("*.jsonl.gz"))]
# finished days come from the cache; it starts over when the item names or the code change
sig = signature_of(__file__, sorted(names.items()))
# the first day is cut off in the middle, at another minute each build: never cached
first = [(code, a) for code, f in files if f.parent.name <= (T0 + timedelta(days=1)).strftime("%Y-%m-%d")
         for line in read_lines(f) if (a := json.loads(line))["t"][:10] == cut[:10] and a["t"][:16] >= cut]
days = {cut[:10]: day_offers(first), **per_day("offers", files, (T0 + timedelta(days=1)).strftime("%Y-%m-%d"), day_offers, sig)}
n_offers = sum(n for _, n in days.values())
by_item = defaultdict(dict)  # item name -> day -> (offers before trimming, offers kept)
for day, (its, _) in days.items():
    for n, x in its.items():
        by_item[n][day] = x

mins = lru_cache(maxsize=None)(lambda t: int((datetime.fromisoformat(t) - T0).total_seconds() // 60))
OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.json"):
    f.unlink()
total = kept = size = 0
for n, item_days in by_item.items():
    tokens, tok_id, rows, counts = [], {}, [], {}

    def tok(raw):  # the same token format as ads.json: [site item name or raw name, badges, on the site?]
        if raw not in tok_id:
            it = item_of(raw)
            tok_id[raw] = len(tokens)
            tokens.append([it or raw.partition("|")[0].lstrip("#"), raw.partition("|")[2], 1 if it else 0])
        return tok_id[raw]

    for day, (count, xs) in item_days.items():
        counts[day] = count
        # time as whole minutes since `from` (short); the page turns it back into "YYYY-MM-DDTHH:MM"
        rows += [[c, mins(t), [tok(x) for x in g], [tok(x) for x in w]] for c, t, g, w in xs]
    rows.sort(key=lambda a: a[1], reverse=True)
    total += sum(counts.values())
    kept += len(rows)
    out = OUT / f"{slug(n)}.json"
    out.write_text(json.dumps({"item": n, "from": cut, "days": DAYS, "per_day": PER_DAY, "counts": dict(sorted(counts.items())),
                               "tokens": tokens, "ads": rows}, separators=(",", ":")), encoding="utf-8")
    size += out.stat().st_size
print(f"offers: {n_offers:,} in {DAYS} days, {len(by_item):,} items, {kept:,} of {total:,} item-offers kept,"
      f" {size / 1e6:.1f} MB")
