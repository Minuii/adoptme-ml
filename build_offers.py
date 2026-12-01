"""Offers tab search: every item's trade offers from the last 30 days, one file per item (site/offers/<slug>.json).

Run after build_site.py (it reads site/data.json for the item names). Items only: no trader names or ids, no offer ids.
A poster who lists the same offer more than once a day counts once (their newest listing). An item's busiest days are
trimmed to PER_DAY offers, spread evenly over the day, so a popular pet's file still covers the whole 30 days; the file
says how many there were before trimming.
"""
import gzip, json, re, unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from scraper import DATA, item_key as key

SITE = Path(__file__).parent / "site"
OUT = SITE / "offers"
DAYS, PER_DAY = 30, 100
NOT_ITEMS = {"add", "add big", "add small", "big add", "small add"}  # Elvebredd's "add something" requests


def slug(name):  # the same as slug() in site/index.html
    s = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


names = {key(i["name"]): i["name"] for i in json.loads((SITE / "data.json").read_text(encoding="utf-8"))["items"]}
cut = (datetime.now(timezone.utc) - timedelta(days=DAYS)).strftime("%Y-%m-%dT%H:%M")  # UTC, no zone suffix


@lru_cache(maxsize=None)
def item_of(raw):
    name = raw.partition("|")[0]
    return None if name.startswith("#") or name.strip().lower() in NOT_ITEMS else names.get(key(name))


# newest listing per (site, poster, day, what they give, what they want)
latest = {}
for src, code in (("amvgg", "A"), ("elve", "E")):
    for d in sorted((DATA / "ads" / src).glob("20*")):
        if d.name < cut[:10]:
            continue
        for f in sorted(d.glob("*.jsonl.gz")):
            for line in gzip.open(f, "rt", encoding="utf-8"):
                a = json.loads(line)
                if a["t"][:16] < cut:
                    continue
                k = (code, a.get("owner") or a["id"], a["t"][:10], tuple(sorted(a["give"])), tuple(sorted(a["get"])))
                if k not in latest or a["t"] > latest[k][1]:
                    latest[k] = (code, a["t"][:16], a["give"], a["get"])

by_item = defaultdict(lambda: defaultdict(list))  # item name -> day -> offers
for ad in latest.values():
    for n in {item_of(x) for x in ad[2] + ad[3]} - {None}:
        by_item[n][ad[1][:10]].append(ad)

T0 = datetime.fromisoformat(cut)
mins = lambda t: int((datetime.fromisoformat(t) - T0).total_seconds() // 60)
OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.json"):
    f.unlink()
total = kept = size = 0
for n, days in by_item.items():
    tokens, tok_id, rows, counts = [], {}, [], {}

    def tok(raw):  # the same token format as ads.json: [site item name or raw name, badges, on the site?]
        if raw not in tok_id:
            it = item_of(raw)
            tok_id[raw] = len(tokens)
            tokens.append([it or raw.partition("|")[0].lstrip("#"), raw.partition("|")[2], 1 if it else 0])
        return tok_id[raw]

    for day, xs in days.items():
        xs.sort(key=lambda a: a[1])
        counts[day] = len(xs)
        if len(xs) > PER_DAY:
            xs = [xs[int(i * len(xs) / PER_DAY)] for i in range(PER_DAY)]
        # time as whole minutes since `from` (short); the page turns it back into "YYYY-MM-DDTHH:MM"
        rows += [[c, mins(t), [tok(x) for x in g], [tok(x) for x in w]] for c, t, g, w in xs]
    rows.sort(key=lambda a: a[1], reverse=True)
    total += sum(counts.values())
    kept += len(rows)
    out = OUT / f"{slug(n)}.json"
    out.write_text(json.dumps({"item": n, "from": cut, "days": DAYS, "per_day": PER_DAY, "counts": dict(sorted(counts.items())),
                               "tokens": tokens, "ads": rows}, separators=(",", ":")), encoding="utf-8")
    size += out.stat().st_size
print(f"offers: {len(latest):,} in {DAYS} days, {len(by_item):,} items, {kept:,} of {total:,} item-offers kept,"
      f" {size / 1e6:.1f} MB")
