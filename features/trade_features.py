"""Completed-trade features: does a pet trade above or below its Elvebredd value, and how often?

    from features.trade_features import trade_features
    T = trade_features(days, names)   # long table: day, name, kind + feature columns, to merge into the model panel

amvgg's completed trades, complete since 2026-11-12. Each side is valued with Elvebredd's list as it stood when the
trade was first seen (this site's own snapshots), never with later values: today's list would leak the answer. A trade
counts only if every item in it has a value. Its imbalance, log(other side / own side), is credited to each item on the
side in proportion to the item's share of that side's value: a pet alone on its side gets the full signal, a small
extra almost none.
A feature for day t only uses trades first seen up to the end of day t (UTC).
"""
import bisect
import gzip
import json
from datetime import datetime

import numpy as np
import pandas as pd

import scraper

START = "2026-11-12"  # first complete day
CLIP = 1.0            # one side worth e (2.7) times the other: a gift, a scam or a wrong value, not a price
SHRINK = 5.0          # pulls a pet with few trades towards 0 ("trades at its value")
KINDS = {"r": "default", "n": "neon", "m": "mega"}


def elve_snapshots():
    """[(time "YYYY-MM-DDTHH:MM", {item key: {variant or "v": value}})], oldest first."""
    out, updates = [], [c for c in scraper.lines("elve_updates") if "newValue" in c]  # which of two entries the log follows
    for f in sorted((scraper.DATA / "values" / "elve").glob("*.json.gz")):
        vals = {}
        for k, i in scraper.elve_canonical(json.loads(gzip.decompress(f.read_bytes())), updates).items():
            v = {x: float(i[c]) for x, c in scraper.ELVE_SNAP.items() if i.get(c)} if i.get("type") == "pets" else {}
            v = {x: y for x, y in v.items() if y > 0}
            one = float(i.get("value") or i.get("rvalue") or 0)
            vals[k] = v or ({"v": one} if one > 0 else {})
        out.append((f"{f.name[:13]}:{f.name[13:15]}", vals))
    return out


def variant(badges):
    b = badges or ""
    kind = "m" if "M" in b else "n" if "N" in b else "r"
    return f"{kind}-" + {(1, 1): "fr", (1, 0): "f", (0, 1): "r", (0, 0): "np"}["F" in b, "R" in b]


def trade_rows(names):
    """One row per (trade, side, pet kind): day, name, kind, w = share of its side's value, x = clipped imbalance."""
    snaps = elve_snapshots()
    times, rows = [t for t, _ in snaps], []
    for t in scraper.lines("trades"):
        at = t["first_seen"][:16]
        i = bisect.bisect_right(times, at) - 1
        if at < START or i < 0 or len(t.get("sides", [])) != 2:
            continue
        vals, sides = snaps[i][1], []
        for s in t["sides"]:
            side = []
            for it in s["items"]:
                k = scraper.item_key(it["name"])
                v = vals.get(k) or {}
                var = "v" if "v" in v else variant(it.get("badges"))
                side.append((k, var, v.get(var)))
            sides.append(side)
        if not all(sides) or any(v is None for s in sides for _, _, v in s):
            continue
        tot = [sum(v for _, _, v in s) for s in sides]
        for j, side in enumerate(sides):
            x = float(np.clip(np.log(tot[1 - j] / tot[j]), -CLIP, CLIP))
            share = {}
            for k, var, v in side:
                if k in names and var != "v":
                    share[k, var[0]] = share.get((k, var[0]), 0) + v / tot[j]
            rows += [(at[:10], names[k], KINDS[kd], w, x) for (k, kd), w in share.items()]
    df = pd.DataFrame(rows, columns=["day", "name", "kind", "w", "x"])
    df["day"] = pd.to_datetime(df.day)
    return df


def trade_features(days, pet_names):
    """Long table (day, name, kind):

      tr_prem_3 / tr_prem_14   average imbalance, last 3 / 14 days: above 0 = people pay over its Elvebredd value
      tr_prem_chg              tr_prem_3 - tr_prem_14: the price is moving
      tr_n_7                   log share of all pet appearances in trades, last 7 days
      tr_n_chg                 the same minus the last 28 days' share: trading picks up or dries up
    """
    names = {scraper.item_key(n): n for n in pet_names}
    R = trade_rows(names)
    R["wx"] = R.w * R.x
    cols = pd.MultiIndex.from_product([sorted(pet_names), list(KINDS.values())], names=["name", "kind"])
    days = pd.DatetimeIndex(days)
    g = R.groupby(["day", "name", "kind"])
    wide = lambda s: s.unstack(["name", "kind"]).reindex(index=days, columns=cols).fillna(0.0)
    w, wx, n = wide(g.w.sum()), wide(g.wx.sum()), wide(g.size())
    roll = lambda M, d: M.rolling(d, min_periods=1).sum()
    prem = lambda d: roll(wx, d) / (roll(w, d) + SHRINK)
    def share(d):
        c = roll(n, d)
        return np.log((c + 0.5).div(c.sum(axis=1) + 0.5 * c.shape[1], axis=0))
    F = {"tr_prem_3": prem(3), "tr_prem_14": prem(14), "tr_prem_chg": prem(3) - prem(14),
         "tr_n_7": share(7), "tr_n_chg": share(7) - share(28)}
    ready = pd.Series(days >= pd.Timestamp(START) + pd.Timedelta(days=6), index=days)  # a full first week
    out = pd.concat({k: v.where(ready, axis=0).stack(["name", "kind"], future_stack=True) for k, v in F.items()}, axis=1)
    return out.rename_axis(["day", "name", "kind"]).reset_index()


if __name__ == "__main__":  # quick look: which pets trade furthest from their value
    pets = [i["name"] for i in json.loads(gzip.decompress(sorted((scraper.DATA / "values" / "elve").glob("*.json.gz"))[-1].read_bytes()))
            if i.get("type") == "pets" and i.get("name")]
    pets = sorted({scraper.item_key(n): n for n in pets}.values())
    T = trade_features(pd.date_range(START, datetime.now().date() - pd.Timedelta(days=1)), pets)
    last = T[T.day == T.day.max()].sort_values("tr_prem_14")
    print("below value:\n", last.head(8).to_string(index=False), "\nabove value:\n", last.tail(8).to_string(index=False))
