"""Build the GitHub Pages value list: data/ -> site/data.json (git-ignored; the pages workflow runs this).
Project: https://github.com/Minuii/adoptme-ml (site: https://minuii.github.io/adoptme-ml/)

    python build_site.py   # then open site/index.html through a local server: python -m http.server -d site
"""
import functools, gzip, json, statistics
from urllib.parse import quote
from pathlib import Path

from offer_cache import per_day, signature_of
from scraper import DATA, GG_SNAP, ELVE_SNAP, NOT_ITEMS, amvgg_variants, elve_canonical, item_key as key, lines

SITE = Path(__file__).parent / "site"

# Variant code = <r|n|m><potion>, potion: fr fly ride, f fly, r ride, np no potion. Non-pets have one value: "v".
ELVE_LABEL = {"default": "r", "neon": "n", "mega": "m", "no potion": "np", "fly ride": "fr"}
GG_KIND = {"petwear": "pet wear"}  # AMVGG /values/<kind> -> Elvebredd's category names ("houses" stays: its own category)
CAT_FIX = {"mahi spinning rod": "food"}  # Elvebredd files it under "other"; the user wants it with food


def num(v):
    # 6 significant digits, not 4 decimals: amvgg values cheap items in ten-thousandths (Crystal Egg 0.00035 came out as
    # 0.0003 with round(v, 4); fixed 2026-12-01)
    try:
        return float(f"{float(v):.6g}") if v not in (None, "") and float(v) > 0 else None
    except (TypeError, ValueError):
        return None


def latest(source):
    f = sorted((DATA / "values" / source).glob("*.json.gz"))[-1]
    checked = DATA / "values" / "checked.txt"  # lists are read hourly; a file is only written when one changed
    return json.loads(gzip.decompress(f.read_bytes())), max(f.name[:16], checked.read_text(encoding="utf-8").strip() if checked.exists() else "")


elve, elve_at = latest("elve")
gg, gg_at = latest("amvgg")
gg_upd = lines("amvgg_updates")
gg_coef = json.loads((DATA / "amvgg_coefficients.json").read_text(encoding="utf-8")) if (DATA / "amvgg_coefficients.json").exists() else {}
elve_upd = [c for c in lines("elve_updates") if "newValue" in c]
elve_items = elve_canonical(elve, elve_upd)  # one entry per name; Elvebredd lists some items twice
elve_id = {i["id"]: k for k, i in elve_items.items()}
catalog = {key(i["name"]): i for i in json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))} \
    if (DATA / "catalog.json").exists() else {}

items = {}
for k, i in elve_items.items():
    pet = i.get("type") == "pets"
    vals = {v: num(i.get(f)) for v, f in ELVE_SNAP.items()} if pet else {}
    if not any(vals.values()):  # non-pets, and the few pets listed with one value only (Dylan, Pistachio, River: Dolls 2023)
        vals = {"v": num(i.get("value") or i.get("rvalue"))}
    items[k] = {"name": i["name"], "cat": i.get("type") or "other", "rarity": (i.get("rarity") or "").replace("none", ""),
                             "E": {k: v for k, v in vals.items() if v}, "A": {}, "img": "https://elvebredd.com" + i["image"] if i.get("image") else ""}
for i in gg:
    kind = i.get("kind", "pets")  # snapshots before 2026-11-11 came from the calculator: pets only
    it = items.setdefault(key(i["name"]), {"name": i["name"], "cat": GG_KIND.get(kind, kind), "rarity": "", "E": {}, "A": {}, "img": ""})
    if kind == "pets":
        vals = {v: num(x) for v, x in amvgg_variants(i, gg_coef).items()}  # ride/fly/no potion: derived like amvgg.com does
        it["Ad"] = sorted(v for v, x in vals.items() if x and num(i.get(GG_SNAP.get(v))) is None)  # calculated, not listed
        dem = {v: i.get(f[:-5] + "Demand") for v, f in GG_SNAP.items()}  # potion demand is only set for a few pets:
        it["demand"] = {v: d or dem[v[0] + "-fr"] for v, d in dem.items() if d or dem[v[0] + "-fr"]}  # else the fly ride one
    else:
        vals = {"v": num(i.get("value"))}
        it["demand"] = {"v": i["demand"]} if i.get("demand") else {}
    it["A"] = {k: v for k, v in vals.items() if v}
for k, it in items.items():
    if it["cat"] == "pets" and set(it["E"]) <= {"v"} and set(it["A"]) <= {"v"} and (it["E"] or it["A"]):
        it["single"] = True  # a pet with one value and no variants on both lists (the page reads its "v" value)
    c = catalog.get(k)
    if c:
        it["img"] = c.get("thumbnail") or it["img"]
        it["rarity"] = it["rarity"] or c.get("rarity", "").replace("_", " ").replace("-", " ")
        it["origin"] = c.get("origin", "")
    # potions are food in the game (Elvebredd files them under "other"); the few other strays go where they belong
    if it["cat"] == "other" and "potion" in k.split():
        it["cat"] = "food"
    it["cat"] = CAT_FIX.get(k, it["cat"])
    if not it["img"] and it["A"]:  # houses and a few others: AMVGG's own picture (its /items/<name>.webp, apostrophes dropped)
        it["img"] = "https://amvgg.com/items/" + quote(it["name"].replace("'", "").replace("’", "")) + ".webp"
    it["hist"] = {"E": {}, "A": {}}


def add(k, src, v, t, old, new):
    it = items.get(k)
    if not it or new is None:
        return
    h = it["hist"][src].setdefault(v, [])
    if not h and old is not None:  # value before the first recorded change
        h.append([t, old])
    h.append([t, new])


for c in sorted(elve_upd, key=lambda c: c["effectiveAt"]):
    k = elve_id.get(c.get("petId"))  # by id: the log follows one of an item's duplicate entries
    if k not in items:
        continue
    v = "-".join(ELVE_LABEL.get(p, p) for p in c["label"].split(" ", 1)) if items[k]["cat"] == "pets" else "v"
    add(k, "E", v, c["effectiveAt"][:16], num(c["previousValue"]), num(c["newValue"]))
for c in sorted(gg_upd, key=lambda c: c["updatedAt"]):
    k = key(c["itemName"])
    for col, v in (("Regular", "r-fr"), ("Neon", "n-fr"), ("Mega", "m-fr"), ("Item", "v")):
        if k in items and items[k]["cat"] != "pets" and col != "Item":
            v = "v" if col == "Regular" else None  # non-pets: AMVGG keeps the value in Regular or Item
        if v and c.get(f"new{col}Value") is not None:
            add(k, "A", v, c["updatedAt"][:16], num(c.get(f"previous{col}Value")), num(c[f"new{col}Value"]))

# AMVGG before its change log (2026-06-02): pet values from archived copies of its pages (scripts/amvgg_archive.py,
# web.archive.org, Sep 2025 to May 2026). Only the copies' dates are known, so a change between two of them shows at the
# later one. Added in front of the logged history; a pet with no logged change since then gets today's value at the log
# start (its log is empty because nothing changed).
GG_LOG_FROM = "2026-06-02T00:00"
archive = []
for f in sorted((DATA / "amvgg_archive").glob("*.json.gz")):
    t = f"{f.name[:4]}-{f.name[4:6]}-{f.name[6:8]}T{f.name[8:10]}:{f.name[10:12]}"
    archive.append((t, {key(p["name"]): p for p in json.loads(gzip.decompress(f.read_bytes()))}))
n_arch = 0
for k, it in items.items():
    if it["cat"] != "pets":
        continue
    for col, v in (("regularValue", "r-fr"), ("neonValue", "n-fr"), ("megaValue", "m-fr")):
        pts = []
        for t, pets in archive:
            x = num((pets.get(k) or {}).get(col))
            if x and (not pts or pts[-1][1] != x):
                pts.append([t, x])
        if not pts:
            continue
        h = it["hist"]["A"].get(v) or ([[GG_LOG_FROM, it["A"][v]]] if it["A"].get(v) else [])
        if h and pts[-1][1] == h[0][1]:
            pts.pop()  # same value as where the log picks up: no step there
        elif pts and h and h[0][0] > GG_LOG_FROM:
            pts.append([GG_LOG_FROM, h[0][1]])  # the log's first "before" value already held when the log began
        if pts and h:
            it["hist"]["A"][v] = pts + h
            n_arch += 1
print(len(archive), "archived amvgg copies:", n_arch, "pet variants get history from before", GG_LOG_FROM[:10])



# ---- Own observations: value history from this site's own snapshots of both lists (since 2026-11-11) ----
# The change logs miss a lot: Elvebredd never logs fly-only / ride-only values and logs no-potion unreliably; AMVGG only
# logs fly ride, and its log starts 2026-06-02. Where a variant's logged history doesn't end at today's value (the site's
# own test, 1%), the item page charts what the snapshots saw instead: a first point at the first snapshot, then a point
# at every snapshot where the value changed. Snapshots are only written when a list changes, so this is complete.
def complete(h, now):
    return bool(h) and now is not None and abs(h[-1][1] - now) <= now * .01


@functools.lru_cache(maxsize=None)  # Elvebredd's are needed twice (value history, track record); callers don't change them
def snapshot_values(source, folder=None):
    """[(time "YYYY-MM-DDTHH:MM", {item key: {variant: value}})] for every snapshot file, oldest first.
    folder: another folder of whole-list copies in the same format (data/elve_archive: archived copies, named by capture time)."""
    out_ = []
    for f in sorted((folder or DATA / "values" / source).glob("*.json.gz")):
        t = f"{f.name[:13]}:{f.name[13:15]}" if not folder else f"{f.name[:4]}-{f.name[4:6]}-{f.name[6:8]}T{f.name[8:10]}:{f.name[10:12]}"
        vals = {}
        for i in json.loads(gzip.decompress(f.read_bytes())):
            if source == "elve":
                k = elve_id.get(i.get("id"))  # Elvebredd's ids are stable, archived copies included
                if k is None:
                    continue
                v = {x: num(i.get(c)) for x, c in ELVE_SNAP.items()} if i.get("type") == "pets" else {"v": num(i.get("value") or i.get("rvalue"))}
            else:
                k = key(i["name"])
                pet = i.get("kind", "pets") == "pets"
                v = {x: num(y) for x, y in amvgg_variants(i, gg_coef).items()} if pet else {"v": num(i.get("value"))}
            vals[k] = {x: y for x, y in v.items() if y}
        out_.append((t, vals))
    return out_


n_obs = 0
OWN_FROM = min((f"{f.name[:13]}:{f.name[13:15]}" for s_ in ("elve", "amvgg") for f in (DATA / "values" / s_).glob("*.json.gz")), default="")
# Elvebredd before this site's own checks: archived copies of its calculator (scripts/elve_archive.py, web.archive.org,
# since mid 2025), for the variants its change log doesn't keep. Only the copies' dates are known.
for src, source, snaps in (("E", "elve", snapshot_values("elve", DATA / "elve_archive") + snapshot_values("elve")),
                           ("A", "amvgg", snapshot_values("amvgg"))):
    for t, vals in snaps:
        for k, v in vals.items():
            it = items.get(k)
            if not it:
                continue
            obs = it.setdefault("obs", {}).setdefault(src, {})
            for var, val in v.items():
                h = obs.setdefault(var, [])
                if not h or h[-1][1] != val:
                    h.append([t, val])
for it in items.values():  # keep observations only where the logs fall short
    for src, obs in list(it.get("obs", {}).items()):
        for var in [v for v in obs if complete(it["hist"][src].get(v), it[src].get(v)) or it[src].get(v) is None]:
            del obs[var]
        if not obs:
            del it["obs"][src]
        n_obs += len(obs)
    if not it.get("obs"):
        it.pop("obs", None)
first_obs = OWN_FROM  # where this site's own checks begin; obs points before it come from archived copies
n_arch_e = sum(1 for it in items.values() for h in it.get("obs", {}).get("E", {}).values() if h[0][0] < OWN_FROM)
print(n_obs, "item variants charted from own snapshots (own checks from", first_obs + ";", n_arch_e, "Elvebredd ones reach back via archived copies)")

out = [it for it in items.values() if it["E"] or it["A"]]
SITE.mkdir(exist_ok=True)
(SITE / "data.json").write_text(json.dumps({"elve_at": elve_at, "amvgg_at": gg_at, "obs_from": first_obs, "gg_log_from": GG_LOG_FROM, "items": out},
                                           separators=(",", ":")), encoding="utf-8")
print(len(out), "items,", sum(bool(i["A"]) for i in out), "on AMVGG,", sum(bool(i["E"]) for i in out), "on Elvebredd,",
      round((SITE / "data.json").stat().st_size / 1e6, 2), "MB")

# ---- Journal (Info tab): facts per item from the official item catalog (playadopt.me/discover) and the official news
# posts that name it. Values, history and trading come from data.json / activity.json, already on the page. ----
import re
cat_id = {i["id"]: i for i in catalog.values()}
YES = {"Yes": 1, "No": 0}


def pretty(s):  # "candy_2025" -> "Candy 2025", "ultra_rare" -> "Ultra rare"
    return " ".join(s.replace("-", "_").split("_")).capitalize() if s else ""


journal = {}
for it in out:
    c = catalog.get(key(it["name"]))
    if not c:
        continue
    egg = cat_id.get(c.get("origin_items") or "")
    f = {"origin": c.get("origin") or "", "egg": egg["name"] if egg else pretty(c.get("origin_items") or ""),
         "sale": YES.get(c.get("is_for_sale")), "gift": YES.get(c.get("donatable")),
         "slot": pretty(c.get("accessory_type") or c.get("equip_type") or ""), "uses": c.get("uses"),
         "boost": pretty(c.get("ailment_to_boost") or ""), "cur": pretty(c.get("currency_id") or ""),
         "cost": c.get("cost") if c.get("currency_id") else None, "isegg": YES.get(c.get("is_egg"))}
    journal[it["name"]] = {k: v for k, v in f.items() if v not in ("", None)}

# official news posts that name the item: its full name as written, whole words, not inside a longer item name
# ("Dragon" in "Frost Dragon" doesn't count). One-word names only for pets: "Stroller" or "Balloon" is usually just a word.
cat_of = {it["name"]: it["cat"] for it in out}
names = [nm for nm in journal if len(nm) >= 4 and (" " in nm or cat_of.get(nm) == "pets")]
pats = {nm: re.compile(r"(?<![\w-])" + re.escape(nm) + r"(?![\w-])") for nm in names}
news = sorted({n["slug"]: n for n in lines("", "news.jsonl")}.values(), key=lambda n: n.get("published") or "")
news_out, mentions = [], {}
for n in news:
    body = (n.get("title") or "") + "\n" + (n.get("text") or "")
    # the substring test first: the regex needs the literal name anyway, and it skips ~99% of the regex runs (was 65 s)
    spans = {nm: sp for nm in names if nm in body and (sp := [m.span() for m in pats[nm].finditer(body)])}
    every = [s for sp in spans.values() for s in sp]
    inside = lambda s: any(a <= s[0] and s[1] <= b and (a, b) != s for a, b in every)  # part of a longer name's match
    hits = [nm for nm, sp in spans.items() if not all(inside(s) for s in sp)]
    if hits:
        news_out.append([n["slug"], n.get("title") or n["slug"], (n.get("published") or "")[:10]])
        for nm in hits:
            mentions.setdefault(nm, []).append(len(news_out) - 1)
for nm, idx in mentions.items():
    journal[nm]["news"] = idx
(SITE / "journal.json").write_text(json.dumps({"items": journal, "news": news_out}, separators=(",", ":")), encoding="utf-8")
print(len(journal), "journal entries,", len(mentions), "named in", len(news_out), "news posts,",
      round((SITE / "journal.json").stat().st_size / 1e6, 2), "MB")

# ---- Stats tab: what has been collected so far (aggregates only; no trader names leave the repo) ----
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

elve_ch = elve_upd
gg_ch = [(c["updatedAt"], c["itemName"], v) for c in gg_upd for v in ("Regular", "Neon", "Mega", "Item") if c.get(f"new{v}Value") is not None]
gg_dem = sum(1 for c in gg_upd for v in ("Regular", "Neon", "Mega", "Item") if c.get(f"new{v}Demand") is not None)
trades = lines("trades")
now = datetime.now(timezone.utc)
ago = lambda days: (now - timedelta(days=days)).isoformat()[:16]

monthly = defaultdict(lambda: [0, 0])
for c in elve_ch:
    monthly[c["effectiveAt"][:7]][0] += 1
for t, _, _ in gg_ch:
    monthly[t[:7]][1] += 1
busy = defaultdict(lambda: [0, 0])
for c in elve_ch:
    if c["effectiveAt"][:16] >= ago(90):
        busy[c["name"]][0] += 1
for t, name, _ in gg_ch:
    if t[:16] >= ago(90):
        busy[name][1] += 1
hourly = Counter(t["first_seen"][:13] for t in trades if t["first_seen"][:16] >= ago(3))
snaps = {s: sorted((DATA / "values" / s).glob("*.json.gz")) for s in ("elve", "amvgg")}


ACT_DAYS = 7  # the item pages' activity window


@functools.lru_cache(maxsize=None)
def bot_ads(source):
    """Offers the bot collected in the last ACT_DAYS days, one per listing id (Elvebredd listings reappear when renewed),
    and how many different ones were posted in the last 24 h."""
    cut, cut_24h, seen, last_24h = ago(ACT_DAYS), ago(1), {}, set()
    for d in sorted((DATA / "ads" / source).glob("20*")):
        if d.name < cut[:10]:
            continue
        for f in sorted(d.glob("*.jsonl.gz")):
            for line in gzip.open(f, "rt", encoding="utf-8"):
                a = json.loads(line)
                if a["t"][:16] >= cut:
                    seen[a["id"]] = a
                    if a["t"][:16] >= cut_24h:
                        last_24h.add(a["id"])
    return list(seen.values()), len(last_24h)


ads_24h = sum(bot_ads(s)[1] for s in ("amvgg", "elve"))

stats = {
    "built": now.isoformat(timespec="minutes"),
    "totals": {"elve_changes": len(elve_ch), "elve_first": min(c["effectiveAt"] for c in elve_ch)[:10],
               "amvgg_changes": len(gg_ch), "amvgg_first": min(t for t, _, _ in gg_ch)[:10], "amvgg_demand": gg_dem,
               "trades": len(trades), "trades_first": min((t["first_seen"] for t in trades), default="")[:10],
               "trades_24h": sum(t["first_seen"][:16] >= ago(1) for t in trades),
               "snapshots": len(snaps["elve"]) + len(snaps["amvgg"]), "ads_24h": ads_24h},
    "monthly": [[m, e, a] for m, (e, a) in sorted(monthly.items())],
    "hourly": sorted(hourly.items()),
    "busy_90d": sorted(([n, e, a] for n, (e, a) in busy.items()), key=lambda r: -(r[1] + r[2]))[:20],
}
(SITE / "stats.json").write_text(json.dumps(stats, separators=(",", ":")), encoding="utf-8")
print("stats:", stats["totals"])

# ---- Trade ads tab: the newest ads from both sites, items only (owner ids never leave the repo) ----
ADS_KEEP = {"amvgg": 3000, "elve": 1500}  # AMVGG gets ~2,000 ads an hour at peak, Elvebredd ~500


def recent_ads(source):
    files = sorted((DATA / "ads" / source).glob("20*/*.jsonl.gz"))[-60:]
    latest = {}
    for f in files:
        for line in gzip.open(f, "rt", encoding="utf-8"):
            a = json.loads(line)
            if a["id"] not in latest or a["t"] > latest[a["id"]]["t"]:  # Elve listings reappear when renewed
                latest[a["id"]] = a
    return sorted(latest.values(), key=lambda a: a["t"])[-ADS_KEEP[source]:]


tokens, tok_id, ads = [], {}, []
def tok(raw):  # "Name|BADGES" -> index into tokens: [site item name or raw name, badges, on the site?]
    if raw not in tok_id:
        name, _, badge = raw.partition("|")
        it = None if name.startswith("#") or name.strip().lower() in NOT_ITEMS else items.get(key(name))
        tok_id[raw] = len(tokens)
        tokens.append([it["name"] if it else name.lstrip("#"), badge, 1 if it else 0])
    return tok_id[raw]


for src, code in (("amvgg", "A"), ("elve", "E")):
    for a in recent_ads(src):
        # no offer ids: they are keys to the source's own offer page, which names the poster (removed 2026-12-01)
        ads.append([code, a["t"][:16], [tok(x) for x in a["give"]], [tok(x) for x in a["get"]]])
ads.sort(key=lambda a: a[1], reverse=True)
(SITE / "ads.json").write_text(json.dumps({"built": now.isoformat(timespec="minutes"), "tokens": tokens, "ads": ads},
                                          separators=(",", ":")), encoding="utf-8")
print(len(ads), "ads,", len(tokens), "item tokens,", round((SITE / "ads.json").stat().st_size / 1e6, 2), "MB")

# ---- Item pages: trade activity per item, last 7 days (items only; no trader names or ids) ----
RECENT = 5


@functools.lru_cache(maxsize=None)  # items is final by now; ~10M calls on a few thousand (name, badges) pairs
def vk(name, badges):
    """Item key + variant code ("r-fr", "n-np", ..., or "v" for non-pets) from a trade/offer item."""
    k = key(name)
    it = None if name.strip().lower() in NOT_ITEMS else items.get(k)
    if not it:
        return k, None
    if it["cat"] != "pets" or it.get("single"):
        return k, "v"
    b = badges or ""
    return k, f"{'m' if 'M' in b else 'n' if 'N' in b else 'r'}-" + {(1, 1): "fr", (1, 0): "f", (0, 1): "r", (0, 0): "np"}[("F" in b, "R" in b)]


def side_value(side, src):
    """Total value of one trade side on one list (current values), or None if any item on it has no value there."""
    total = 0.0
    for (n, b), c in side.items():
        k, v = vk(n, b)
        x = (items.get(k) or {}).get(src, {}).get(v) if v else None
        if not x:
            return None
        total += c * x
    return total


act = defaultdict(lambda: {"t": Counter(), "n": 0, "o": {"A": defaultdict(lambda: [0, 0]), "E": defaultdict(lambda: [0, 0])}, "r": [],
                           "p": {"A": defaultdict(list), "E": defaultdict(list)}})
week_trades = sorted((t for t in trades if t["first_seen"][:16] >= ago(ACT_DAYS) and len(t.get("sides", [])) == 2),
                     key=lambda t: t["first_seen"], reverse=True)
seen_ids = set()
for t in week_trades:
    if t["trade_id"] in seen_ids:  # union merges can repeat a line
        continue
    seen_ids.add(t["trade_id"])
    sides = [Counter((i["name"], i.get("badges", "")) for i in s["items"]) for s in t["sides"]]
    short = [[[items[key(n)]["name"] if key(n) in items else n, b, c] for (n, b), c in s.items()] for s in sides]
    worth = {src: [side_value(s, src) for s in sides] for src in ("A", "E")}
    keys = {vk(n, b) for s in sides for (n, b) in s}
    for k in keys:  # per variant (a trade with two variants of one item counts once for each variant)
        if k[1] is not None:
            act[k[0]]["t"][k[1]] += 1
    for ik in {k for k, v in keys if v is not None}:  # per item: each trade once
        a = act[ik]
        a["n"] += 1
        if len(a["r"]) < RECENT:  # 6 significant digits, not 3 decimals: cheap items' totals were rounded to 0.005 / 0.0
            a["r"].append([t["first_seen"][:16], *short, {src: [float(f"{x:.6g}") if x else None for x in w] for src, w in worth.items()}])
    # "how it trades vs its value": trades where one side is only this item (one variant, any count). The other side's
    # value divided by this side's value = what the other trader paid, as a multiple of the list value (1 = exactly).
    for i, s in enumerate(sides):
        ks = {vk(n, b) for (n, b) in s}
        if len(ks) != 1:
            continue
        (k, v), = ks
        if v is None:
            continue
        for src, (w0, w1) in worth.items():
            own, other = (w0, w1) if i == 0 else (w1, w0)
            if own and other:
                act[k]["p"][src][v].append(other / own)
# ---- Stats tab: most traded items by period (site/traded.json) ----
# Completed amvgg trades, each counted once per item (an item on both sides is one trade), by period, with the period
# before for comparison and the item's most traded variant. Trades are complete from 2026-11-12.
TRADED_N, PERIODS = 100, {"1": 1, "7": 7, "30": 30, "all": None}
uniq_trades = list({t["trade_id"]: t for t in trades if len(t.get("sides", [])) == 2}.values())
trade_keys = [(t["first_seen"][:16], {vk(i["name"], i.get("badges", "")) for s in t["sides"] for i in s["items"]})
              for t in uniq_trades]


def traded_in(lo, hi="9999"):
    """Trades per item, per item variant, and all trades, first seen in [lo, hi)."""
    n, var, total = Counter(), defaultdict(Counter), 0
    for at, ks in trade_keys:
        if lo <= at < hi:
            total += 1
            for k, v in ks:
                if v is not None:
                    var[k][v] += 1
            n.update({k for k, v in ks if v is not None})
    return n, var, total


traded_out = {"built": now.isoformat(timespec="minutes"), "first": min((a for a, _ in trade_keys), default="")[:10], "periods": {}}
for p, d in PERIODS.items():
    n, var, total = traded_in(ago(d) if d else "")
    pn, _, ptotal = traded_in(ago(2 * d), ago(d)) if d else (Counter(), None, None)
    rows = []
    for k, c in n.most_common(TRADED_N):
        tv, tc = var[k].most_common(1)[0]
        rows.append([items[k]["name"], items[k]["cat"], c, pn.get(k, 0) if d else None, tv, tc])
    traded_out["periods"][p] = {"days": d, "trades": total, "prev_trades": ptotal, "rows": rows}
(SITE / "traded.json").write_text(json.dumps(traded_out, separators=(",", ":")), encoding="utf-8")
print("most traded:", {p: (v["trades"], len(v["rows"])) for p, v in traded_out["periods"].items()})

ads_n = {}
for src, code in (("amvgg", "A"), ("elve", "E")):
    xs = bot_ads(src)[0]
    ads_n[code] = len(xs)
    seen_post = set()  # an item counts once per poster per day per side (repeat posts and spam don't pile up)
    for a in xs:
        who, day = a.get("owner") or ("ad", a["id"]), a["t"][:10]
        for side, slot in (("give", 0), ("get", 1)):
            for k in {vk(*x.split("|", 1)) for x in a[side] if not x.startswith("#") and "|" in x}:
                if k[1] is not None and (who, day, slot, k) not in seen_post:
                    seen_post.add((who, day, slot, k))
                    act[k[0]]["o"][code][k[1]][slot] += 1
def pay_summary(ratios):
    """[number of trades, median paid / value, how many paid 5%+ over, how many 5%+ under]"""
    return [len(ratios), round(statistics.median(ratios), 3), sum(x > 1.05 for x in ratios), sum(x < 0.95 for x in ratios)]


activity = {items[k]["name"]: {"t": dict(a["t"]), "n": a["n"], "o": {s: dict(v) for s, v in a["o"].items() if v}, "r": a["r"],
                               "p": {s: {v: pay_summary(x) for v, x in d.items()} for s, d in a["p"].items() if d}}
            for k, a in act.items()}
(SITE / "activity.json").write_text(json.dumps({"built": now.isoformat(timespec="minutes"), "days": ACT_DAYS,
                                                "trades": len(seen_ids), "ads": ads_n, "items": activity},
                                               separators=(",", ":")), encoding="utf-8")
print(len(activity), "items with activity,", len(seen_ids), "trades,", ads_n, "offers,",
      round((SITE / "activity.json").stat().st_size / 1e6, 2), "MB")

# ---- Item pages: how often an item is asked for vs offered over time, both sites, by day (site/demand.json) ----
# Raw counts per day and per kind (normal / neon / mega, or "v" for non-pets) plus each site's daily totals; the page
# adds days up into weeks when asked to, and turns counts into shares, because the sampling rate differs by site and
# period (Elve back to 2025-02, amvgg to 2026-08-20, backfills sparser than the bot, both raised on 2026-12-01). As in features/ad_features.py, an item counts once per ad side and once
# per poster per day per side, so one person reposting all day doesn't count as many.
def week_of(day):  # the Monday starting the ISO week of a "YYYY-MM-DD" day
    d = datetime.strptime(day, "%Y-%m-%d")
    return (d - timedelta(days=d.weekday())).strftime("%Y-%m-%d")


DEM_FROM = week_of("2026-10-01")  # the chart starts in October 2026 (user request: earlier weeks are a thin sample)


def day_demand(rows):
    """One day's mentions: {(item key, kind, site, wanted 0 / offered 1): count}."""
    n, posted, sighted = Counter(), set(), set()
    for code, a in rows:
        if (code, a["id"], a["t"]) in sighted:  # the bot and the backfill can both hold a sighting
            continue
        sighted.add((code, a["id"], a["t"]))
        who = a.get("owner") or ("ad", a["id"])
        for side, slot in (("get", 0), ("give", 1)):  # 0 = wanted (asked for), 1 = offered
            for k, v in {vk(*x.split("|", 1)) for x in a[side] if not x.startswith("#") and "|" in x}:
                if v is None:
                    continue
                kind = v[0] if v != "v" else "v"
                if (code, who, slot, k, kind) in posted:
                    continue
                posted.add((code, who, slot, k, kind))
                n[k, kind, code, slot] += 1
    return dict(n)


# day folders are named YYYY-MM-DD, backfill files YYYY-MM: skip whole files from before the chart's first week
dem_files = [(code, f) for src, code in (("amvgg", "A"), ("elve", "E")) for f in sorted((DATA / "ads" / src).glob("*/*.jsonl.gz"))
             if (f.stem.split(".")[0] if f.parent.name == "backfill" else f.parent.name) >= DEM_FROM[:7]]
# finished days come from the cache; it starts over when an item is added or changes category, or the code changes
dem_sig = signature_of(__file__, sorted((k, it["cat"] == "pets" and not it.get("single")) for k, it in items.items()))
dem_n, dem_tot = {}, Counter()
for day, counts in per_day("demand", dem_files, DEM_FROM, day_demand, dem_sig).items():
    for (k, kind, code, slot), n in counts.items():
        dem_n[k, kind, code, day, slot] = n
        dem_tot[code, day, slot] += n
dem_days = sorted(d for d in {d for _, d, _ in dem_tot} if d >= DEM_FROM)
di = {d: i for i, d in enumerate(dem_days)}
dem_items = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
for (k, kind, code, day, slot), n in dem_n.items():
    if day not in di:
        continue
    dem_items[items[k]["name"]][kind][code].setdefault(di[day], [0, 0])[slot] = n
demand = {"built": now.isoformat(timespec="minutes"), "days": dem_days,
          # per site: [wanted mentions, offered mentions] of all items, per day
          "tot": {c: [[dem_tot[c, d, 0], dem_tot[c, d, 1]] for d in dem_days] for c in ("A", "E")},
          # per item, per kind, per site: [day index, wanted, offered] for days with any mention
          "items": {name: {kind: {c: [[i, *wo] for i, wo in sorted(d.items())] for c, d in by.items()} for kind, by in kinds.items()}
                    for name, kinds in dem_items.items()}}
(SITE / "demand.json").write_text(json.dumps(demand, separators=(",", ":")), encoding="utf-8")
print(len(demand["items"]), "items with offer history,", len(dem_days), "days,",
      round((SITE / "demand.json").stat().st_size / 1e6, 2), "MB")

# ---- Trades tab (behind a code on the site): every completed amvgg trade, items only (no trader names or ids) ----
tokens, tok_id = [], {}  # a fresh item table for tok(), same format as ads.json
all_trades = {t["trade_id"]: t for t in trades if len(t.get("sides", [])) == 2}  # union merges can repeat a line
trade_rows = [[t["first_seen"][:16], *[[tok(f'{i["name"]}|{i.get("badges", "")}') for i in s["items"]] for s in t["sides"]]]
              for t in sorted(all_trades.values(), key=lambda t: t["first_seen"], reverse=True)]
(SITE / "trades.json").write_text(json.dumps({"built": now.isoformat(timespec="minutes"), "tokens": tokens, "trades": trade_rows},
                                             separators=(",", ":")), encoding="utf-8")
print(len(trade_rows), "trades for the Trades tab,", round((SITE / "trades.json").stat().st_size / 1e6, 2), "MB")

# ---- Item pages: the model's 30-day direction call (results/direction_<H>d<tag>.csv, written daily by forecast.yml) ----
import csv
from track_record import FLAT_PCT, KEYS as FC_KEY, SHOWN, SURE_DOWN  # variant labels, flat bands and the shown model versions, defined once

BACKTEST_MODEL = "gradient boosting + offers + events"  # the same model in elve_model.py's both mode (walk-forward test)


def mean(xs):
    xs = [float(x) for x in xs if x not in ("", "nan")]
    return statistics.fmean(xs) if xs else None


def horizon_block(h):
    """The model's call per pet and the walk-forward backtest, for one horizon (days); {} if there is no forecast."""
    fc_file = DATA.parent / "results" / f"direction_{h}d{SHOWN.get(h, '')}.csv"
    # 7 days: the test of the version with amvgg (scripts/site_amvgg.py); 30 / 90: elve_model.py both mode
    bt_file = DATA.parent / "results" / ("site_amvgg_folds.csv" if h == 7 else f"both_model_{h}d_folds.csv")
    if not fc_file.exists():
        return {}
    head, *rows = fc_file.read_text(encoding="utf-8").splitlines()
    fc_items, calibrated = {}, False
    for r in csv.DictReader(rows):
        it, k = items.get(key(r["name"])), FC_KEY.get(r["label"])  # predicted variants (r-fr only above 10)
        if it and k:
            # [P(up), P(down), call, raw rise-minus-drop score]: the two chances are calibrated (how often scores like
            # these came true in the walk-forward test, elve_model calib) when the forecast has them; the call and the
            # ranking stay on the raw scores, as tested
            cal = r.get("p_up_cal") not in (None, "")
            calibrated |= cal
            up, dn = (r["p_up_cal"], r["p_down_cal"]) if cal else (r["p_up"], r["p_down"])
            fc_items.setdefault(it["name"], {})[k] = [round(float(up), 3), round(float(dn), 3), r["call"],
                                                     round(float(r["p_up"]) - float(r["p_down"]), 4)]
            if h in SURE_DOWN and r["call"] == "down" and float(r["p_down"]) > SURE_DOWN[h]:
                fc_items[it["name"]][k].append(1)  # a sure drop call: "Likely to drop" on the site, the others "Might drop"
    model = "site + amvgg" if h == 7 else "logistic regression + offers + events" if h >= 90 else BACKTEST_MODEL  # as elve_model.forecast_main uses
    folds = [r for r in csv.DictReader(bt_file.open(encoding="utf-8")) if r["model"] == model] if bt_file.exists() else []
    every = f"top-20, new picks every {h}d"
    backtest = {"months": len(folds), "first": min((r["month"] for r in folds), default=""), "last": max((r["month"] for r in folds), default=""),
                "up_precision": mean(r["up precision"] for r in folds), "down_precision": mean(r["down precision"] for r in folds),
                "top20": mean(r.get(every, "") for r in folds), "all_pets": mean(r["universe mean change"] for r in folds),
                "months_beating": mean(float(r[every]) > float(r["universe mean change"]) for r in folds
                                       if r.get(every) not in (None, "", "nan"))} if folds else {}
    lv_file = DATA.parent / "results" / f"drop_levels_{h}d.csv"  # how often each level came true in the test
    if h in SURE_DOWN and lv_file.exists():
        lv = list(csv.DictReader(lv_file.open(encoding="utf-8")))
        n = lambda c: sum(int(r[c]) for r in lv)
        backtest["levels"] = {"months": len(lv), "sure": n("sure_right") / n("sure_calls"), "other": n("other_right") / n("other_calls")}
    return {"asof": head.removeprefix("# as of ")[:10], "note": head.lstrip("# "), "days": h, "flat": round(FLAT_PCT[h] * 100),
            "backtest": backtest, "calibrated": calibrated, "items": fc_items}


forecast = horizon_block(30)  # item pages and the track record use 30 days
forecast["h"] = {str(h): b for h in (7, 90) if (b := horizon_block(h))}  # the side panel can switch to these
# live track record: each logged day's calls scored against Elvebredd's value 30 days later (track_record.py)
from track_record import record
elve_snaps = [(datetime.strptime(t, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc), v) for t, v in snapshot_values("elve")]
checked_txt = (DATA / "values" / "checked.txt").read_text(encoding="utf-8").strip()
checked_at = datetime.strptime(checked_txt, "%Y-%m-%dT%H%MZ").replace(tzinfo=timezone.utc)
forecast["record"] = record(DATA.parent / "results" / "forecast_log" / "30d", elve_snaps, checked_at, key)
for h, block in forecast["h"].items():  # 7 and 90 days: their own records (7 days gives results weekly)
    block["record"] = record(DATA.parent / "results" / "forecast_log" / f"{h}d{SHOWN.get(int(h), '')}", elve_snaps, checked_at, key, int(h))
# with and without AMVGG's value moves (elve_model.py forecast amvgg / forecast), scored on the days both have. One of the
# two is the shown forecast (SHOWN); the other runs in the background only.
from track_record import load_log
for h, block in (("30", forecast), *forecast["h"].items()):
    tdir = DATA.parent / "results" / "forecast_log" / f"{h}d_amvgg"
    if tdir.exists() and "record" in block:
        pdir = DATA.parent / "results" / "forecast_log" / f"{h}d"
        days = set(load_log(tdir)) & set(load_log(pdir))
        block["trial"] = {"shown": "amvgg" if SHOWN.get(int(h)) else "plain",
                          "amvgg": record(tdir, elve_snaps, checked_at, key, int(h), days),
                          "plain": record(pdir, elve_snaps, checked_at, key, int(h), days)}
print("track record:", {k: v for k, v in forecast["record"].items() if k != "days"})
(SITE / "forecast.json").write_text(json.dumps(forecast, separators=(",", ":")), encoding="utf-8")
print(len(forecast.get("items", {})), "pets with a 30-day direction call, as of", forecast.get("asof", "-"), "| other horizons:",
      {h: (b["asof"], len(b["items"]), b["backtest"].get("months", 0)) for h, b in forecast["h"].items()})

if __name__ == "__main__":  # smoke check: a well-known pet joins across both lists with history
    sd = items[key("Shadow Dragon")]
    assert sd["E"].get("m-fr") and sd["A"].get("m-fr") and sd["hist"]["A"].get("m-fr"), sd
