"""Elve-only model: predict whether Elvebredd moves a pet variant's value up / flat / down over the next H days,
using only Elvebredd's own change log (no AMVGG, no trades yet).
Project: https://github.com/Minuii/adoptme-ml (site: https://minuii.github.io/adoptme-ml/)

    python elve_model.py            # build the panel, run the walk-forward test, write results/elve_model.md
    python elve_model.py ads        # same test on the months that have offers (trade listings), with and without the offer features
                                    # (features/ad_features.py) -> results/ads_model.md
    python elve_model.py ads 3      # only the last 3 test months (quick check)
    python elve_model.py events [N] # same, with and without game-update features from playadopt.me/news
                                    # (features/event_features.py) -> results/events_model.md
    python elve_model.py both [N]   # offer months only: base, + offers, + events, + both -> results/both_model.md
                                    # (H=30 python elve_model.py both -> results/both_model_30d.md)
    python elve_model.py amvgg [N]  # months with AMVGG's own change log (2026-07 on): base vs + AMVGG value moves
                                    # (features/amvgg_features.py), plus the "AMVGG moved first" rule as a baseline -> results/amvgg_model.md
    python elve_model.py trades [N] # days with completed trades (from 2026-11-18): offers + news, with and without what pets
                                    # really trade for (features/trade_features.py) -> results/trades_model.md. Needs ~2
                                    # months of trades to train on, so the first full test month is February 2027
    python elve_model.py size [N]   # how much, not just which way: expected % change + 10-90% range (offers + news),
                                    # tested walk-forward -> results/size_model.md, plus results/forecast.csv for today
    python elve_model.py tiers [N]  # the site's model (offers + news), scored inside value tiers (<= 1, 1-10, 10-60, 60-100,
                                    # > 100) against repeat-last-change -> results/tiers_model.md
    python elve_model.py nn [N]     # small neural network (MLP) vs gradient boosting on the TOP_PETS (default 100) dearest
                                    # pets, offers + news features -> results/nn_model.md
    python elve_model.py forecast   # no test: train the offers + news classifier on every row with a known outcome and call
                                    # the newest day up / flat / down -> results/direction_<H>d.csv (the site shows it;
                                    # the daily forecast workflow runs H=30), and keeps a copy in results/forecast_log/<H>d/<day>.csv.gz
                                    # for the live track record (track_record.py). ~10 min, ~5 GB RAM.
    python elve_model.py forecast amvgg  # the same plus AMVGG's value moves -> direction_<H>d_amvgg.csv and
                                    # forecast_log/<H>d_amvgg/ (the site shows it at 7 days, see track_record.SHOWN; the Stats tab scores both)
    python elve_model.py calib [N]  # walk-forward of the site's model keeping every prediction, then isotonic curves that turn a
                                    # score into how often it came true -> results/calibration_<H>d.json / .md (~45 min at 30 days)
    python elve_model.py calib-refit # the curves and tables again from the saved predictions (calib_preds_<H>d.csv.gz), seconds

Only pets that AMVGG also lists (802) are modelled. AMVGG's value moves are used at 7 days only;
completed trades are tested in `trades` mode only (short history).

Steps:
  1. Daily value of every pet variant (6 per pet: default/neon/mega x no potion/fly ride), rebuilt from the change log.
     Only the newest unbroken run of update batches is used, so backfill gaps can't fake "no change" periods.
  2. Features at the end of day t, from data up to t only (own momentum, other variants of the same pet, rarity and market activity).
  3. Target: log change from end of day t to end of day t+H, as down / flat / up (|change| < FLAT counts as flat).
  4. Walk-forward by month: train on everything that ends before the test month (gap of H days), test on that month.
"""
import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import scraper

H = int(os.environ.get("H", 7))  # horizon in days; H=30 python elve_model.py events -> results/events_model_30d.md
# moves under this count as flat; wider for longer horizons (2% / 5% / 10% at 7 / 30 / 90 days), override with FLAT=0.03
FLAT = np.log1p(float(os.environ.get("FLAT", 0.02 if H <= 7 else 0.05 if H <= 30 else 0.10)))
SUFFIX = "" if H == 7 else f"_{H}d"
WARMUP = 30          # days of history needed before a row is used
TOP_K = 20           # picks per day in the trading simulation
AGE_CAP = 365        # age_days stops counting here; pets older than the window start at the cap (their real age is unknown)
# A quarter of default no-potion values are under 0.1, where one step of Elve's list is a 25%+ move. The picks are also
# scored on pets worth at least this much, so a result can't rest on penny pets alone. Override with VALUE_FLOOR=1.
VALUE_FLOOR = float(os.environ.get("VALUE_FLOOR", 0.25))
RECALL_AT = 0.30     # "precision at 30% recall": how often the model is right when asked to catch 3 in 10 moves
LABELS = {"default no potion": "rvalue - nopotion", "default fly ride": "rvalue - fly&ride",
          "neon no potion": "nvalue - nopotion", "neon fly ride": "nvalue - fly&ride",
          "mega no potion": "mvalue - nopotion", "mega fly ride": "mvalue - fly&ride"}
# Elve logs these three reliably (~90% of rebuilt values match today's snapshot). The other three (~76%) often change
# without a log entry, so they only feed the pet-level features and are never predicted.
MAIN = ["default no potion", "neon fly ride", "mega fly ride"]
# Default fly ride is also predicted on days its value is above this (2026-12-01, the user's request): Elve keeps the
# dear pets' fly ride values up to date, the penny ones are the unreliable part.
FR_FLOOR = float(os.environ.get("FR_FLOOR", 10))
UNTRACKED_DAYS = 365  # a normal variant with no logged change this long, while its twin has some, is left out (features())
UNTRACKED_TWIN_MOVES = 2  # no potion is left out once fly ride has this many logged changes since its own last one
OUT = Path("results")


def contiguous_log():
    """Pet changes from the newest unbroken run of batches (the backfill runs newest-first, so older gaps get cut off)."""
    df = scraper.load_elve_updates()
    batches = sorted(set(df.batch) | {scraper.json.loads(l)["batch"] for l in
                                      (scraper.DATA / "elve_updates" / "empty.jsonl").read_text(encoding="utf-8").splitlines()})
    first = batches[-1]
    for b in reversed(batches):
        if b != first and b != first - 1:
            break
        first = b
    df = df[(df.batch >= first) & (df.itemType == "pets") & df.label.isin(LABELS)]
    return df, first


def amvgg_pet_keys():
    """item_key of every pet on AMVGG's list: the model's universe (the same 802 pets on both sites)."""
    f = sorted((scraper.DATA / "values" / "amvgg").glob("*.json.gz"))[-1]
    return {scraper.item_key(i["name"]) for i in json.loads(gzip.decompress(f.read_bytes())) if i.get("kind", "pets") == "pets"}


def last_complete_day(log):
    """The last UTC day that had ended when the bot last read Elvebredd (data/values/checked.txt, hourly; the change log
    is read on the same run). Elvebredd posts its updates late in the evening, so "newest log day minus one" left the
    forecast a day behind every morning (found 2026-11-14). Without checked.txt: the old rule."""
    checked = scraper.DATA / "values" / "checked.txt"
    if checked.exists():
        at = pd.to_datetime(checked.read_text(encoding="utf-8").strip(), format="%Y-%m-%dT%H%MZ")
        return at.normalize() - pd.Timedelta(days=1)
    return log.day.max() - pd.Timedelta(days=1)


def daily_values(log):
    """Wide matrix: rows = days, columns = (pet, variant), value at end of day. NaN before a pet's release."""
    snap = scraper.load_values("elve")
    snap = snap[(snap.scraped_at == snap.scraped_at.max()) & (snap.type == "pets")]
    # Elvebredd lists some pets twice (e.g. "Skele-Rex" / "Skele-rex"); keep the entry the log follows, under one name
    keep = amvgg_pet_keys()
    canon = {i["id"]: i["name"] for k, i in scraper.elve_canonical(snap.to_dict("records"), log.to_dict("records")).items() if k in keep}
    log = log[log.petId.isin(canon)]
    snap = snap[snap.id.isin(canon)]
    log = log.assign(name=log.petId.map(canon).fillna(log.name))
    today = snap[["name"] + list(LABELS.values())].melt(id_vars=["name"], value_vars=list(LABELS.values()), var_name="col", value_name="val")
    today["label"] = today.col.map({v: k for k, v in LABELS.items()})
    rarity = dict(zip(snap.name, snap.rarity))

    log = log.assign(day=log.effectiveAt.dt.tz_convert(None).dt.normalize())
    days = pd.date_range(log.day.min(), last_complete_day(log))
    log = log[log.day <= days[-1]]
    pairs = sorted(set(zip(today.name, today.label)) | set(zip(log.name, log.label)))
    cols = pd.MultiIndex.from_tuples(pairs, names=["name", "label"])

    end = log.groupby(["day", "name", "label"]).newValue.last().unstack(["name", "label"]).reindex(index=days, columns=cols)
    first = log.groupby(["name", "label"]).previousValue.first().reindex(cols)  # value before the first logged change
    now = today.set_index(["name", "label"]).val.reindex(cols)
    start = first.where(first.notna(), now.where(log.groupby(["name", "label"]).size().reindex(cols).isna()))
    start = start.where(start > 0)  # previousValue 0 = pet released inside the window
    V = end.copy()
    V.iloc[0] = V.iloc[0].fillna(start)
    V = V.ffill()
    nchg = log.groupby(["day", "name", "label"]).size().unstack(["name", "label"]).reindex(index=days, columns=cols).fillna(0)
    return V, nchg, rarity


def features(V, nchg, rarity):
    """Long table: one row per (day, pet variant) with features and the H-day target."""
    L = np.log(V.where(V > 0))
    r1 = L.diff()  # daily log change
    up, dn = (r1 > 1e-9).astype(float), (r1 < -1e-9).astype(float)
    changed = (nchg > 0) | (up + dn > 0)

    idx = np.arange(len(V))[:, None] * np.ones(V.shape[1])
    last = pd.DataFrame(np.where(changed, idx, np.nan), index=V.index, columns=V.columns).ffill()
    # Days since the pet first had a value, capped. Pets that already existed on the window's first day would otherwise
    # all count up from that day together (a calendar clock the trees can read the period from), so they sit at the cap.
    born = V.notna().cumsum().clip(upper=AGE_CAP)
    born.loc[:, V.iloc[0].notna().values] = AGE_CAP
    lastchg = r1.where(changed).ffill()

    pet = V.columns.get_level_values("name")
    def by_pet(M):  # sum over the pet's other variants
        return M.T.groupby(pet).transform("sum").T - M
    def roll(M, n):
        return M.rolling(n, min_periods=1).sum()

    rar = pd.Series([rarity.get(n, "unknown") for n in pet], index=V.columns)
    def by_rarity_share(n):  # share of moves that were up in the pet's rarity, last n days
        u, d = roll(up, n), roll(dn, n)
        su = u.T.groupby(rar.values).transform("sum").T
        sd = d.T.groupby(rar.values).transform("sum").T
        return su / (su + sd).replace(0, np.nan)

    mkt_moves = changed.sum(axis=1)
    mkt_up7 = roll(up, 7).sum(axis=1) / (roll(up, 7) + roll(dn, 7)).sum(axis=1).replace(0, np.nan)

    F = {
        "log_value": L,
        "ret_1": r1, "ret_7": L - L.shift(7), "ret_30": L - L.shift(30), "ret_90": L - L.shift(90),
        "n_up_30": roll(up, 30), "n_dn_30": roll(dn, 30), "n_up_90": roll(up, 90), "n_dn_90": roll(dn, 90),
        "days_since_change": pd.DataFrame(idx, index=V.index, columns=V.columns) - last,
        "last_change": lastchg,
        "age_days": born,
        "pet_up_3": by_pet(roll(up, 3)), "pet_dn_3": by_pet(roll(dn, 3)),
        "pet_up_14": by_pet(roll(up, 14)), "pet_dn_14": by_pet(roll(dn, 14)),
        "rarity_up_share_7": by_rarity_share(7), "rarity_up_share_30": by_rarity_share(30),
        "target": L.shift(-H) - L,
    }
    df = pd.concat({k: v.stack(["name", "label"], future_stack=True) for k, v in F.items()}, axis=1)
    df.index.names = ["day", "name", "label"]
    df = df.reset_index()
    df["mkt_moves_1"] = df.day.map(mkt_moves)
    df["mkt_moves_7"] = df.day.map(mkt_moves.rolling(7, min_periods=1).sum())
    df["mkt_up_share_7"] = df.day.map(mkt_up7)
    df["rarity"] = df.name.map(rarity).fillna("unknown")
    df["kind"] = df.label.str.split().str[0]
    df["no_potion"] = df.label.str.endswith("no potion").astype(int)
    df["dow"] = df.day.dt.day_of_week
    for c in ("rarity", "kind"):
        df = pd.concat([df, pd.get_dummies(df[c], prefix=c, dtype=float)], axis=1)
    used = df.label.isin(MAIN) | ((df.label == "default fly ride") & (df.log_value > np.log(FR_FLOOR)))
    df = df[df.log_value.notna() & (df.day >= V.index[0] + pd.Timedelta(days=WARMUP)) & used]
    # Elve's log often follows only one of a pet's two normal variants (no potion or fly ride); the other changes on its
    # list without a log entry, so its rebuilt value freezes (Balloon Unicorn no potion: 7 rebuilt vs 194 real, 1 Dec).
    # A normal variant is left out on days it had no logged change in the past year while its twin did (past data only).
    yr = nchg.rolling(UNTRACKED_DAYS, min_periods=1).sum()
    twin = {"default no potion": "default fly ride", "default fly ride": "default no potion"}
    tw = yr.reindex(columns=pd.MultiIndex.from_tuples([(n, twin.get(l, l)) for n, l in yr.columns]))
    tw.columns = yr.columns
    untracked = ((yr == 0) & (tw > 0)) & pd.Series([l in twin for _, l in yr.columns], index=yr.columns)
    # Normal fly ride is stricter: its last logged change must be at least as recent as no potion's. Otherwise Elve has
    # usually moved it since without logging (Haetyphoon: 149 rebuilt vs 7 real). On 1 Dec this kept 43 of 73 pets above
    # 10, 86% of them matching Elve's list (the rest a day behind), against 52% for all 73.
    idx = pd.DataFrame(np.arange(len(nchg))[:, None] * np.ones(nchg.shape[1]), index=nchg.index, columns=nchg.columns)
    seen = idx.where(nchg > 0).ffill()  # row number of the last logged change (NaN: never)
    tw_seen = seen.reindex(columns=pd.MultiIndex.from_tuples([(n, twin.get(l, l)) for n, l in seen.columns]))
    tw_seen.columns = seen.columns
    is_fr = pd.Series([l == "default fly ride" for _, l in seen.columns], index=seen.columns)
    untracked |= is_fr & ~(seen >= tw_seen.fillna(-1))
    # No potion the other way round: left out once fly ride has 2+ logged changes since no potion's last one. Elve then
    # moves it on the list without logging (Amethyst Penguin, 2 Dec: no potion last logged 68 days back, fly ride 28
    # times since; 798 rebuilt vs 120 real). On 2 Dec this hit only that pet; every other kept pet was at 0 or 1.
    cum = nchg.cumsum()
    tw_cum = cum.reindex(columns=pd.MultiIndex.from_tuples([(n, twin.get(l, l)) for n, l in cum.columns]))
    tw_cum.columns = cum.columns
    tw_after = tw_cum - tw_cum.where(nchg > 0).ffill().fillna(0)  # twin's changes since this variant's last one
    is_np = pd.Series([l == "default no potion" for _, l in nchg.columns], index=nchg.columns)
    untracked |= is_np & (tw_after >= UNTRACKED_TWIN_MOVES)
    u = untracked.stack(["name", "label"], future_stack=True).rename("untracked").rename_axis(["day", "name", "label"])
    df = df.join(u, on=["day", "name", "label"])
    df = df[~df.untracked.fillna(False).astype(bool)].drop(columns="untracked")
    df["y"] = np.select([df.target > FLAT, df.target < -FLAT], [2, 0], 1)  # 0 down, 1 flat, 2 up
    df.loc[df.target.isna(), "y"] = -1  # future unknown (last H days)
    return df


def baselines(test):
    flat = np.tile([0, 1, 0], (len(test), 1)).astype(float)
    # repeat the last change's direction if it happened in the last 30 days, else flat
    rep = np.where(test.days_since_change <= 30, np.sign(test.last_change.fillna(0)) + 1, 1).astype(int)
    out = {"always flat": flat, "repeat last change (30d)": np.eye(3)[rep]}
    if "gg_lead_30" in test:  # the project's first idea: AMVGG moves first, Elvebredd follows
        lead = test.gg_lead_30.fillna(0).values
        out["AMVGG moved first (30d gap)"] = np.eye(3)[np.select([lead > FLAT, lead < -FLAT], [2, 0], 1)]
    return out


def pick_stats(test, score, jitter=1e-9):
    """Trading sim: each day hold the TOP_K variants with the highest score (only scores above 0); result = their H-day
    change. Besides the plain mean: the median, the same on pets worth at least VALUE_FLOOR, one kind at a time, and with
    new picks only every H days (counted from the test month's first day). Daily picks are held H days, so they overlap and one good call is counted up to H times;
    the every-H-days version counts each bet once."""
    score = np.asarray(score, dtype=float)
    # the jitter only breaks ties between real picks: a score of exactly 0 ("flat") must never become a random pick
    t = test.assign(s=score + jitter * np.random.default_rng(0).random(len(test)))[score > 0]

    def top(d):
        return np.expm1(d.sort_values("s", ascending=False).groupby("day").head(TOP_K).target)
    picks = top(t)
    out = {f"top-{TOP_K} mean {H}d change": picks.mean(), f"top-{TOP_K} median": picks.median(),
           f"top-{TOP_K}, new picks every {H}d": top(t[(t.day - test.day.min()).dt.days % H == 0]).mean(),
           f"top-{TOP_K}, value >= {VALUE_FLOOR:g}": top(t[t.log_value >= np.log(VALUE_FLOOR)]).mean()}
    for kind in ("default", "neon", "mega"):
        out[f"top-{TOP_K}, {kind} only"] = top(t[t.kind == kind]).mean()
    return out


def scores(y, P, test):
    from sklearn.metrics import average_precision_score, f1_score, log_loss, precision_recall_curve
    pred = P.argmax(1)
    # a month with no calls has no precision (NaN, left out of the mean), not 0 (as before 2026-12-01)
    prec = lambda c: ((pred == c) & (y == c)).sum() / (pred == c).sum() if (pred == c).any() else np.nan
    out = {"accuracy": (pred == y).mean(), "macro F1": f1_score(y, pred, average="macro"),
           "up precision": prec(2),
           "up recall": ((pred == 2) & (y == 2)).sum() / max((y == 2).sum(), 1),
           "down precision": prec(0),
           "down recall": ((pred == 0) & (y == 0)).sum() / max((y == 0).sum(), 1)}
    soft = np.clip(P, 1e-3, 1)
    out["log loss"] = log_loss(y, soft / soft.sum(1, keepdims=True), labels=[0, 1, 2])
    # The numbers above take the likeliest class, and most rows are flat, so few moves get called. These two don't
    # depend on that cut-off: they rank rows by P(up) / P(down).
    for side, cls in (("up", 2), ("down", 0)):
        pos = y == cls
        ap = prec = np.nan
        if pos.any() and not pos.all():
            ap = average_precision_score(pos, P[:, cls])
            pr, rc, _ = precision_recall_curve(pos, P[:, cls])
            prec = pr[rc >= RECALL_AT].max()
        out[f"{side} avg precision"], out[f"{side} precision @{RECALL_AT:.0%} recall"] = ap, prec
    out.update(pick_stats(test, P[:, 2] - P[:, 0], 1e-6))
    out["universe mean change"] = np.expm1(test.target).mean()
    return out


def boot_table(res, cols, n=2000):
    """Mean over test months with a 90% range from resampling the months (each month is one draw), and the share of
    months in which the picks beat the average pet."""
    rng, rows = np.random.default_rng(0), []
    for model, g in res.groupby("model", sort=False):
        for c in cols:
            ok = g[c].notna()
            x = g.loc[ok, c].values
            if len(x) < 2:
                continue
            m = rng.choice(x, (n, len(x))).mean(1)
            row = {"model": model, "picks": c, "months": len(x), "mean": x.mean(), "5%": np.quantile(m, .05), "95%": np.quantile(m, .95)}
            if "universe mean change" in g:
                row["months beating all pets"] = (x > g.loc[ok, "universe mean change"].values).mean()
            rows.append(row)
    return pd.DataFrame(rows)


def tables(res, summ):
    """Markdown for a results file: the picks table (each row = one model) and the month-resampled ranges."""
    pick_cols = [c for c in summ.columns if c.startswith("top-")]
    md = ["\n\n## Top-20 picks: how solid is the gain\n",
          f"Mean {H}-day change of the picks. *new picks every {H}d* counts each bet once (daily picks are held {H} days and "
          f"overlap); *value >= {VALUE_FLOOR:g}* leaves out penny pets, where one step of the list is a huge % move.\n",
          summ[pick_cols + [c for c in ("universe mean change",) if c in summ]].to_markdown(floatfmt=".3f")]
    boot = boot_table(res, pick_cols[:1] + [c for c in pick_cols if "new picks" in c])
    if len(boot):
        md += ["\n\n### Range over months (90%, months resampled 2,000 times)\n", boot.to_markdown(index=False, floatfmt=".3f")]
    return md, pick_cols


NOT_FEATURES = ("day", "name", "label", "target", "y", "rarity", "kind")


def varying(train, feats):
    """Drop columns with under 2 distinct values in the training rows: they carry nothing, and scikit-learn's
    histogram boosting crashes on them ("window shape cannot be larger than input array shape")."""
    keep = [c for c in feats if train[c].nunique() > 1]
    if len(keep) < len(feats):
        print("  constant in training, dropped:", ", ".join(c for c in feats if c not in keep), flush=True)
    return keep


def walk_forward(df, feature_sets=None, last=None):
    """feature_sets: {suffix: feature columns}; every set gets a logistic regression and a gradient boosting model,
    all tested on the same rows. last: only the newest N test months."""
    boosting = _classifier  # XGBoost on a GPU machine (Kaggle), scikit-learn otherwise; same shape of model
    print("gradient boosting:", type(boosting()).__name__, flush=True)

    feature_sets = feature_sets or {"": [c for c in df.columns if c not in NOT_FEATURES]}
    data = df[df.y >= 0]
    months = sorted(data.day.dt.to_period("M").unique())
    # a month is tested only if its training rows (everything up to H days before it) span at least ~2 months;
    # for H=7 that is the same months as before, for H=90 the first ~4 months are skipped instead of training on nothing
    test_months = [m for m in months if m.start_time - pd.Timedelta(days=H) - data.day.min() >= pd.Timedelta(days=50)]
    if not test_months:
        sys.exit(f"Not enough history to test yet: usable days start {data.day.min().date()}, and a test month needs "
                 f"{50 + H} days before it.")
    rows, imp = [], None
    for m in test_months[-last:] if last else test_months:
        test = data[data.day.dt.to_period("M") == m]
        train = data[data.day < test.day.min() - pd.Timedelta(days=H)]
        preds = baselines(test)
        for suffix, feats in feature_sets.items():
            feats = varying(train, feats)
            Xtr, Xte = train[feats], test[feats]
            models = {
                "logistic regression": _linear(),  # gaps get the training mean (see _linear)
                # boosting handles missing values itself, so "no ad data" stays distinct from "zero demand"
                "gradient boosting": boosting(),
            }
            for name, mdl in models.items():
                mdl.fit(Xtr.values, train.y.values)
                preds[name + suffix] = mdl.predict_proba(Xte.values)
            lin = models["logistic regression"]
            ind = getattr(lin[0], "indicator_", None)  # the "was missing" flags come after the features
            imp = (lin[-1].coef_, feats + ([f"{feats[i]} missing" for i in ind.features_] if ind else []))
        for name, P in preds.items():
            rows.append(dict(month=str(m), model=name, n_test=len(test), **scores(test.y.values, P, test)))
        print(f"{m}: train {len(train):,} rows, test {len(test):,}", flush=True)
    return pd.DataFrame(rows), imp


def add_groups(df, V, groups, optional=()):
    """Merge extra feature groups ("offers", "events", "amvgg", "trades") and keep only days where every group exists, except the
    groups in `optional`: those are left blank (NaN) before they start, and the rows are kept."""
    pets = sorted(set(V.columns.get_level_values("name")))
    cols, start = {}, df.day.min()
    for g in groups:
        if g == "offers":
            from features.ad_features import ad_features
            X, on = ad_features(V.index, pets), ["day", "name", "kind"]
        elif g == "amvgg":
            from features.amvgg_features import amvgg_features
            X, on = amvgg_features(V.index, pets), ["day", "name", "kind"]
        elif g == "trades":
            from features.trade_features import trade_features
            X, on = trade_features(V.index, pets), ["day", "name", "kind"]
        else:
            from features.event_features import event_features
            X, on = event_features(V.index, pets), ["day", "name"]
        cols[g] = [c for c in X.columns if c not in ("day", "name", "kind")]
        df = df.merge(X, on=on, how="left")
        if g not in optional:
            start = max(start, X.loc[X[cols[g]].notna().any(axis=1), "day"].min())  # first day this group exists
        if g == "amvgg":  # how far AMVGG has moved ahead of Elvebredd: above 0 = AMVGG rose more (or fell less)
            df["gg_lead_7"], df["gg_lead_30"] = df.gg_ret_7 - df.ret_7, df.gg_ret_30 - df.ret_30
            cols[g] += ["gg_lead_7", "gg_lead_30"]
    df = df[df.day >= start]
    print(f"{'+'.join(groups)} features from {start.date()}: {len(df):,} rows, coverage "
          + ", ".join(f"{c} {df[c].notna().mean():.0%}" for cs in cols.values() for c in cs), flush=True)
    return df, cols


# ---- size model: how much, not just which way -------------------------------------------------------------------
QUANTILES = (0.1, 0.5, 0.9)  # the range shown is the 10%-90% band: about 8 in 10 outcomes should land inside it


def _gpu():
    import shutil
    if not shutil.which("nvidia-smi"):
        return False
    try:
        import xgboost  # noqa: F401
        return True
    except ImportError:
        return False


def _classifier():
    if _gpu():
        from xgboost import XGBClassifier
        return XGBClassifier(device="cuda", tree_method="hist", n_estimators=300, learning_rate=0.05, max_leaves=31,
                             grow_policy="lossguide", reg_lambda=1.0, random_state=0)
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, l2_regularization=1.0, random_state=0)


def _linear():
    """Logistic regression. It can't take gaps (offer features are empty before a site's offers begin, or on thin
    days), so they get the training mean, plus a 0/1 "was missing" column per feature with gaps (appended after the
    features). Until 2026-12-01 they were filled with 0 before scaling, which for the log-share offer features (around
    -5 to -8) meant "this pet is 100% of all offers"; mean fill alone lost the missing signal the 0 carried (90 d top 20
    +23.9 -> +20.6%), hence the flags."""
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(SimpleImputer(strategy="mean", add_indicator=True), StandardScaler(), LogisticRegression(max_iter=300, C=0.5))


def _regressor(loss="squared_error", q=None):
    """Boosted regressor on the log change; loss "quantile" with q = the quantile."""
    if _gpu():
        from xgboost import XGBRegressor
        kw = dict(objective="reg:quantileerror", quantile_alpha=q) if loss == "quantile" else dict(objective="reg:squarederror")
        return XGBRegressor(device="cuda", tree_method="hist", n_estimators=300, learning_rate=0.05, max_leaves=31,
                            grow_policy="lossguide", reg_lambda=1.0, random_state=0, **kw)
    from sklearn.ensemble import HistGradientBoostingRegressor
    kw = dict(loss="quantile", quantile=q) if loss == "quantile" else dict(loss="squared_error")
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, l2_regularization=1.0,
                                         random_state=0, **kw)


def fit_size(train, feats):
    """Two-part model. 1) classifier: P(down / flat / up). 2) regressors trained only on rows that moved: typical size of
    a rise and of a drop. Expected change = P(up) x rise + P(down) x drop + P(flat) x (mean flat drift), in % terms.
    Also quantile regressors on the raw log change for the 10/50/90% range."""
    X, y, t = train[feats].values, train.y.values, train.target.values
    m = {"clf": _classifier().fit(X, y)}
    for k, cls in (("up", 2), ("down", 0)):
        sel = y == cls
        m[k] = _regressor().fit(X[sel], t[sel])
    m["flat"] = float(np.expm1(t[y == 1]).mean())
    m["direct"] = _regressor().fit(X, t)  # one regressor on everything, to show why the two-part model is needed
    m["q"] = [_regressor("quantile", q).fit(X, t) for q in QUANTILES]
    return m


def predict_size(m, test, feats):
    X = test[feats].values
    P = m["clf"].predict_proba(X)
    up = np.maximum(np.expm1(m["up"].predict(X)), np.expm1(FLAT))    # a rise is at least the flat band
    dn = np.minimum(np.expm1(m["down"].predict(X)), np.expm1(-FLAT))
    q = np.sort(np.column_stack([np.expm1(r.predict(X)) for r in m["q"]]), axis=1)  # sorted, so the band never crosses
    return pd.DataFrame({"p_down": P[:, 0], "p_flat": P[:, 1], "p_up": P[:, 2], "rise_if_up": up, "drop_if_down": dn,
                         "expected": P[:, 2] * up + P[:, 0] * dn + P[:, 1] * m["flat"],
                         "direct": np.expm1(m["direct"].predict(X)),
                         **{f"q{int(a * 100)}": q[:, i] for i, a in enumerate(QUANTILES)}}, index=test.index)


def size_scores(test, pred):
    """Errors in % points of value change; rank IC = mean daily Spearman correlation between predicted and real change."""
    actual = np.expm1(test.target)
    moved = test.y != 1
    rep = np.where(test.days_since_change <= 30, np.expm1(test.last_change.fillna(0)), 0.0)
    rows = []
    for name, p in {"no change": np.zeros(len(test)), "repeat last change (30d)": rep,
                    "direct regression": pred.direct.values, "two-part (expected)": pred.expected.values,
                    "median (q50)": pred.q50.values}.items():
        p = pd.Series(p, index=test.index)
        ic = pd.DataFrame({"d": test.day, "p": p, "a": actual}).groupby("d").apply(
            lambda g: g.p.corr(g.a, method="spearman") if g.p.nunique() > 1 and g.a.nunique() > 1 else np.nan)
        rows.append({"model": name, "MAE (pp)": 100 * (p - actual).abs().mean(),
                     "MAE on movers (pp)": 100 * (p - actual)[moved].abs().mean(),
                     "direction right on movers": (np.sign(p[moved]) == np.sign(actual[moved])).mean(),
                     "rank IC": ic.mean(), **pick_stats(test, p), "universe mean change": actual.mean()})
    inside = (actual >= pred.q10) & (actual <= pred.q90)
    band = {"model": "10-90% range", "coverage": inside.mean(), "coverage on movers": inside[moved].mean(),
            "mean width (pp)": 100 * (pred.q90 - pred.q10).mean(), "share of zero-width ranges": ((pred.q90 - pred.q10) < 1e-4).mean()}
    return rows, band


def size_main(df, feats, V, lab, last):
    data = df[df.y >= 0]
    months = sorted(data.day.dt.to_period("M").unique())
    test_months = [m for m in months if m.start_time - pd.Timedelta(days=H) - data.day.min() >= pd.Timedelta(days=50)]
    rows, bands = [], []
    for mo in test_months[-last:] if last else test_months:
        test = data[data.day.dt.to_period("M") == mo]
        train = data[data.day < test.day.min() - pd.Timedelta(days=H)]
        f = varying(train, feats)
        r, b = size_scores(test, predict_size(fit_size(train, f), test, f))
        rows += [dict(month=str(mo), **x) for x in r]
        bands.append(dict(month=str(mo), **b))
        print(f"{mo}: train {len(train):,} rows, test {len(test):,}", flush=True)
    res, band = pd.DataFrame(rows), pd.DataFrame(bands)

    # forecast for the newest day: train on every row whose outcome is known, predict the newest day
    newest = df.day.max()
    now = df[df.day == newest]
    f = varying(data, feats)
    p = predict_size(fit_size(data, f), now, f)
    fc = now[["name", "label"]].assign(value=np.exp(now.log_value)).join(p)
    for c in ("expected", "q10", "q50", "q90"):
        fc[f"value_{c}"] = fc.value * (1 + fc[c])
    fc = fc.sort_values("expected", ascending=False)

    out = f"size_model{SUFFIX}"
    OUT.mkdir(exist_ok=True)
    res.to_csv(OUT / f"{out}_folds.csv", index=False)
    fc.round(4).to_csv(OUT / f"forecast{SUFFIX}.csv", index=False)
    summ = res.drop(columns="month").groupby("model", sort=False).mean()
    pick_md, pick_cols = tables(res, summ)
    bsum = band.drop(columns=["month", "model"]).mean().to_frame("10-90% range")
    show = ["name", "label", "value", "p_up", "p_down", "expected", "q10", "q90"]
    md = [f"# Elve size model (offers + news): expected % change over {H} days, with a 10-90% range\n",
          f"_Window {V.index[0].date()} to {V.index[-1].date()}, {len(df):,} rows (offer months only). "
          f"Flat = move under {np.expm1(FLAT):.0%}. Class shares down/flat/up: {', '.join(f'{x:.1%}' for x in lab)}._\n",
          f"Walk-forward by month ({res.month.nunique()} test months), averages. pp = percentage points of value change.\n",
          summ.drop(columns=pick_cols[1:] + ["universe mean change"]).to_markdown(floatfmt=".3f"), *pick_md,
          "\n\n## Range (10%-90% quantiles)\n",
          "Coverage should be about 0.80. A zero-width range means the model expects no change at all.\n",
          bsum.to_markdown(floatfmt=".3f"), "\n\n## Per month: rank IC\n",
          res.pivot(index="month", columns="model", values="rank IC").to_markdown(floatfmt=".3f"),
          f"\n\n## Forecast from {newest.date()}: top 15 expected rises and drops (full list in forecast{SUFFIX}.csv)\n",
          pd.concat([fc.head(15), fc.tail(15)])[show].to_markdown(index=False, floatfmt=".3f")]
    (OUT / f"{out}.md").write_text("\n".join(md), encoding="utf-8")
    print(summ.round(3).to_string())
    print(bsum.round(3).to_string())


# value tiers (Elvebredd units, value on the forecast day): a 5% move means something different at 0.5 than at 500
TIERS = [(0, 1, "<= 1"), (1, 10, "1-10"), (10, 60, "10-60"), (60, 100, "60-100"), (100, np.inf, "> 100")]
TIER_K = 5  # picks per day inside one tier (the 60-100 tier has only ~50 variants, so 20 would be most of it)


def tier_of(log_value):
    v = np.exp(log_value)
    return pd.Series(np.select([(v > lo) & (v <= hi) for lo, hi, _ in TIERS], [n for *_, n in TIERS], "?"), index=log_value.index)


def tiers_main(df, feats, V, last):
    """The site's model (gradient boosting + offers + events), walk-forward as in both mode, scored inside each value
    tier, next to repeat-last-change. Precision etc. are pooled over all test rows (small tiers make monthly numbers noisy);
    picks are per month, with the month-resampled range."""
    from sklearn.metrics import average_precision_score
    data = df[df.y >= 0]
    months = sorted(data.day.dt.to_period("M").unique())
    test_months = [m for m in months if m.start_time - pd.Timedelta(days=H) - data.day.min() >= pd.Timedelta(days=50)]
    parts = []
    for mo in test_months[-last:] if last else test_months:
        test = data[data.day.dt.to_period("M") == mo]
        train = data[data.day < test.day.min() - pd.Timedelta(days=H)]
        f = varying(train, feats)
        P = _classifier().fit(train[f].values, train.y.values).predict_proba(test[f].values)
        rep = baselines(test)["repeat last change (30d)"]
        parts.append(test[["day", "name", "label", "kind", "log_value", "target", "y"]].assign(
            month=str(mo), p_down=P[:, 0], p_up=P[:, 2], r_down=rep[:, 0], r_up=rep[:, 2]))
        print(f"{mo}: train {len(train):,} rows, test {len(test):,}", flush=True)
    t = pd.concat(parts)
    t["tier"] = tier_of(t.log_value)
    t["chg"] = np.expm1(t.target)
    tier_names = [n for *_, n in TIERS]
    groups = {n: t[t.tier == n] for n in tier_names} | {"<= 10 (all)": t[np.exp(t.log_value) <= 10], "all pets": t}

    def prec(call, hit):
        return (call & hit).sum() / max(call.sum(), 1)

    rows = []
    for g, d in groups.items():
        pu, pd_ = d.p_up.values, d.p_down.values
        cu, cd = (pu > np.maximum(pd_, 1 - pu - pd_)), (pd_ > np.maximum(pu, 1 - pu - pd_))  # likeliest class
        up, dn = (d.y == 2).values, (d.y == 0).values
        movers = d.chg[d.y != 1].abs()
        rows.append({"tier": g, "pet variants (newest day)": (d.day == d.day.max()).sum(), "test rows": len(d),
                     "share up": up.mean(), "share down": dn.mean(), "median size of a move": movers.median(),
                     "up calls": cu.sum(), "up precision": prec(cu, up), "up recall": prec(up, cu),
                     "down precision": prec(cd, dn), "down recall": prec(dn, cd),
                     "up avg precision": average_precision_score(up, pu) if 0 < up.sum() < len(up) else np.nan,
                     "repeat-last: up precision": prec(d.r_up.values > 0, up),
                     "repeat-last: down precision": prec(d.r_down.values > 0, dn)})
    pooled = pd.DataFrame(rows).set_index("tier")

    def picks(d, score, k, every=False):  # mean H-day change of the top k per day (score > 0), per month
        d = d.assign(s=score)[score > 0]
        if every:
            d = d[(d.day - d.groupby("month").day.transform("min")).dt.days % H == 0]
        return d.sort_values("s", ascending=False).groupby("day").head(k).groupby("month").chg.mean()

    prow, boot_in = [], []
    for g, d in groups.items():
        k = TOP_K if g in ("all pets", "<= 10 (all)") else TIER_K
        s_m, s_r = (d.p_up - d.p_down).values, (d.r_up - d.r_down).values
        mon = {f"model top-{k}": picks(d, s_m, k), f"model top-{k}, new picks every {H}d": picks(d, s_m, k, True),
               f"repeat-last top-{k}": picks(d, s_r + 1e-6 * np.random.default_rng(0).random(len(d)), k),
               "tier mean": d.groupby("month").chg.mean()}
        prow.append({"tier": g, **{c.replace(f"-{k}", "-k"): v.mean() for c, v in mon.items()}})
        for c, v in mon.items():
            if c.startswith("model"):
                boot_in.append(pd.DataFrame({"model": g, c.replace(f"-{k}", "-k"): v, "universe mean change": mon["tier mean"]}))
    pick_tab = pd.DataFrame(prow).set_index("tier")
    boot = pd.concat([boot_table(b, [c for c in b.columns if c.startswith("model top")]) for b in boot_in])
    # where the overall top 20 comes from
    a = t.assign(s=t.p_up - t.p_down)[t.p_up > t.p_down].sort_values("s", ascending=False).groupby("day").head(TOP_K)
    mix = a.groupby("tier").chg.agg(share_of_picks="size", mean_change="mean")
    mix["share_of_picks"] /= len(a)
    mix = mix.reindex(tier_names)

    out = f"tiers_model{SUFFIX}"
    OUT.mkdir(exist_ok=True)
    md = [f"# Model by value tier: {H}-day up/flat/down (gradient boosting + offers + events, the site's model)\n",
          f"_Window {V.index[0].date()} to {V.index[-1].date()}, {t.month.nunique()} test months ({t.month.min()} to "
          f"{t.month.max()}), {len(t):,} test rows. Tier = Elvebredd value on the forecast day. Flat = move under "
          f"{np.expm1(FLAT):.0%} in every tier._\n",
          "## Calls, pooled over all test rows\n",
          "*median size of a move* = median |change| of rows that moved more than the flat band. *up recall* = share of "
          "real rises the model called. *repeat-last* = repeat the last change's direction (the baseline).\n",
          pooled.to_markdown(floatfmt=".3f"),
          f"\n\n## Picks inside each tier: mean {H}-day change\n",
          f"Top {TIER_K} per day inside a tier (top {TOP_K} for *all pets* and *<= 10 (all)*), averaged over months. "
          f"*tier mean* = the average pet of that tier.\n",
          pick_tab.to_markdown(floatfmt=".3f"),
          "\n\n### Range over months (90%, months resampled 2,000 times)\n", boot.to_markdown(index=False, floatfmt=".3f"),
          f"\n\n## Where the overall top {TOP_K} comes from\n", mix.to_markdown(floatfmt=".3f")]
    (OUT / f"{out}.md").write_text("\n".join(md), encoding="utf-8")
    print(pooled.round(3).to_string()); print(pick_tab.round(3).to_string()); print(mix.round(3).to_string())


def forecast_main(df, feats, V, tag=""):
    """Today's direction call per pet variant, for the site. Same model as in both mode (whose walk-forward results are
    the backtest the site quotes): "gradient boosting + offers + events", except at 90 days, where "logistic regression +
    offers + events" tested clearly better (2026-11-13: up precision 52% vs 37%, top 20 +25% vs +18% per 90 days).
    Trained on every row whose H-day outcome is already known, i.e. up to H days before the newest day."""
    data = df[df.y >= 0]
    newest = df.day.max()
    now = df[df.day == newest]
    f = varying(data, feats)
    mdl = _linear() if H >= 90 else _classifier()  # as in walk_forward
    P = mdl.fit(data[f].values, data.y.values).predict_proba(now[f].values)
    name = "LogisticRegression" if H >= 90 else type(mdl).__name__
    fc = now[["name", "label"]].assign(value=np.exp(now.log_value).round(4), p_down=P[:, 0], p_flat=P[:, 1], p_up=P[:, 2])
    fc["call"] = np.array(["down", "flat", "up"])[P.argmax(1)]  # calls and rankings stay on the raw scores (as tested)
    cal = load_calibration()
    if cal:  # what the site shows: how often a score like this came true in the walk-forward test (calib_main)
        Pc = calibrate(P, cal)
        fc["p_up_cal"], fc["p_down_cal"] = Pc[:, 2], Pc[:, 0]
    fc = fc.sort_values("p_up", ascending=False).round(4)
    OUT.mkdir(exist_ok=True)
    path = OUT / f"direction_{H}d{tag}.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        fh.write(f"# as of {newest.date()} (end of day UTC), {H} days ahead, trained on {data.day.min().date()} to "
                 f"{data.day.max().date()}, {len(data):,} rows, {name}\n")
        fc.to_csv(fh, index=False, lineterminator="\n")
    # keep every day's calls, so they can be scored once their outcome is known (track_record.py, the site's Stats tab)
    log_dir = OUT / "forecast_log" / f"{H}d{tag}"
    log_dir.mkdir(parents=True, exist_ok=True)
    fc[["name", "label", "value", "p_down", "p_flat", "p_up", "call"]].to_csv(
        log_dir / f"{newest.date()}.csv.gz", index=False, lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    print(f"{path}: {len(fc)} pet variants as of {newest.date()}; calls:", fc.call.value_counts().to_dict())


TOP_PETS = int(os.environ.get("TOP_PETS", 100))


def _mlp():
    """Small neural network (scikit-learn MLP). Gaps get the training mean plus a "was missing" flag, as in _linear()."""
    from sklearn.impute import SimpleImputer
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(SimpleImputer(strategy="mean", add_indicator=True), StandardScaler(),
                         MLPClassifier(hidden_layer_sizes=(64, 32), alpha=1e-3, batch_size=512, learning_rate_init=1e-3,
                                       max_iter=200, early_stopping=True, n_iter_no_change=10, random_state=0))


def nn_main(df, feats, V, last):
    """Neural network test on the TOP_PETS dearest pets (2026-12-02, the user's question). Each day the top pets are
    ranked by their default no-potion value that day (data up to t only); all their predicted variants are tested.
    Compared on the same test rows: the site's gradient boosting trained on every pet, boosting and a small MLP trained
    on top-pet rows only, and the average of site boosting + MLP."""
    dnp = V.xs("default no potion", level="label", axis=1)
    rank = dnp.rank(axis=1, ascending=False, method="first").stack().rename("pet_rank").rename_axis(["day", "name"])
    df = df.join(rank, on=["day", "name"])
    data = df[df.y >= 0]
    top = data.pet_rank <= TOP_PETS
    months = sorted(data.day.dt.to_period("M").unique())
    test_months = [m for m in months if m.start_time - pd.Timedelta(days=H) - data.day.min() >= pd.Timedelta(days=50)]
    rows = []
    for mo in test_months[-last:] if last else test_months:
        in_mo = data.day.dt.to_period("M") == mo
        test = data[in_mo & top]
        cut = data.day < data[in_mo].day.min() - pd.Timedelta(days=H)
        train_all, train_top = data[cut], data[cut & top]
        preds = baselines(test)
        f_all, f_top = varying(train_all, feats), varying(train_top, feats)
        P_site = _classifier().fit(train_all[f_all].values, train_all.y.values).predict_proba(test[f_all].values)
        preds["gradient boosting, all pets (site)"] = P_site
        preds[f"gradient boosting, top {TOP_PETS} only"] = _classifier().fit(
            train_top[f_top].values, train_top.y.values).predict_proba(test[f_top].values)
        P_nn = _mlp().fit(train_top[f_top].values, train_top.y.values).predict_proba(test[f_top].values)
        preds[f"neural net, top {TOP_PETS} only"] = P_nn
        preds["average: site boosting + neural net"] = (P_site + P_nn) / 2
        for name, P in preds.items():
            rows.append(dict(month=str(mo), model=name, n_test=len(test), **scores(test.y.values, P, test)))
        print(f"{mo}: train {len(train_all):,} rows ({len(train_top):,} top), test {len(test):,}", flush=True)
    res = pd.DataFrame(rows)
    out = f"nn_model{SUFFIX}"
    OUT.mkdir(exist_ok=True)
    res.to_csv(OUT / f"{out}_folds.csv", index=False)
    summ = res.drop(columns=["month", "n_test"]).groupby("model", sort=False).mean()
    pick_md, pick_cols = tables(res, summ)
    md = [f"# Neural network vs gradient boosting, top {TOP_PETS} pets: {H}-day up/flat/down (offers + news features)\n",
          f"_Window {V.index[0].date()} to {V.index[-1].date()}. Test rows: every predicted variant of the {TOP_PETS} pets "
          f"with the highest default no-potion value that day, {res.month.nunique()} test months. Flat = move under "
          f"{np.expm1(FLAT):.0%}. Neural net: scikit-learn MLP (64, 32), mean fill + missing flags, scaled, early stopping._\n",
          summ.drop(columns=pick_cols[1:] + ["universe mean change"]).to_markdown(floatfmt=".3f"), *pick_md,
          "\n\n## Per month: macro F1\n",
          res.pivot(index="month", columns="model", values="macro F1").to_markdown(floatfmt=".3f")]
    (OUT / f"{out}.md").write_text("\n".join(md), encoding="utf-8")
    print(summ[["up precision", "down precision", "macro F1", "up avg precision", pick_cols[0], pick_cols[2],
                "universe mean change"]].round(3).to_string())


def site_model():
    """The model the site's forecast uses (forecast_main): gradient boosting, or logistic regression at 90 days."""
    return _linear() if H >= 90 else _classifier()


CALIB_CLASSES = {"up": 2, "down": 0}
CALIB_TAIL = 500  # the curve's top steps are pooled until they hold 500 test rows: isotonic's last steps can rest on a
#                   handful of rows (2026-12-01: 1 to 9 rows took 7 d / 30 d "up" to 100%)


def calibrate(P, cal):
    """Map raw P(up) / P(down) through the isotonic curves in `cal` (from calib_main); P is (n, 3) down/flat/up."""
    out = P.copy()
    for side, c in CALIB_CLASSES.items():
        if side in cal:
            out[:, c] = np.interp(P[:, c], cal[side]["x"], cal[side]["y"])
    s = out[:, 0] + out[:, 2]
    over = s > 1  # the two curves are fit apart, so a pet can get e.g. 60% up + 46% down: scale both down to sum to 100%
    out[over, 0] /= s[over]
    out[over, 2] /= s[over]
    out[:, 1] = 1 - out[:, 0] - out[:, 2]
    return out


def load_calibration():
    f = OUT / f"calibration_{H}d.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def calib_curve(p, hit):
    """Isotonic curve (x, y) from scores p to whether the move came true, its thin top steps pooled (CALIB_TAIL)."""
    from sklearn.isotonic import IsotonicRegression
    p, hit = np.asarray(p, float), np.asarray(hit, float)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(p, hit)
    x, y = iso.X_thresholds_, iso.y_thresholds_.copy()
    fitted = iso.predict(p)
    levels = np.unique(y)[::-1]  # the curve's steps, highest first; each is the hit rate of the rows on it
    for i in range(len(levels)):  # pool the top steps until they hold CALIB_TAIL rows
        top = fitted >= levels[i]
        if top.sum() >= CALIB_TAIL:
            break
    y[y >= levels[i]] = hit[top].mean()  # their pooled rate: still above every lower step, so the curve stays monotone
    return x, y


def calib_main(df, feats, last):
    """How often the site model's raw scores came true, and isotonic curves that turn a score into that rate.
    Walk-forward like both mode (the same test months, training up to H days before each), but only the site's model,
    keeping every test row's prediction (results/calib_preds_<H>d.csv.gz, gitignored); calib_fit does the rest."""
    data = df[df.y >= 0]
    months = sorted(data.day.dt.to_period("M").unique())
    test_months = [m for m in months if m.start_time - pd.Timedelta(days=H) - data.day.min() >= pd.Timedelta(days=50)]
    parts = []
    for m in test_months[-last:] if last else test_months:
        test = data[data.day.dt.to_period("M") == m]
        train = data[data.day < test.day.min() - pd.Timedelta(days=H)]
        f = varying(train, feats)
        P = site_model().fit(train[f].values, train.y.values).predict_proba(test[f].values)
        parts.append(test[["day", "name", "label", "y"]].assign(month=str(m), p_down=P[:, 0], p_flat=P[:, 1], p_up=P[:, 2]))
        print(f"{m}: train {len(train):,}, test {len(test):,}", flush=True)
    pr = pd.concat(parts, ignore_index=True)
    pr.to_csv(OUT / f"calib_preds_{H}d.csv.gz", index=False)
    calib_fit(pr)


def calib_fit(pr):
    """Curves fit on all out-of-sample rows -> results/calibration_<H>d.json (read by forecast_main), and a table
    comparing raw scores, and calibrated ones fit on earlier months only, with how often they came true (.md).
    `python elve_model.py calib-refit` reruns just this from the saved predictions (seconds, not ~45 min)."""
    cal = {}
    for side, c in CALIB_CLASSES.items():
        x, y = calib_curve(pr[f"p_{side}"], pr.y == c)
        cal[side] = {"x": [round(float(v), 5) for v in x], "y": [round(float(v), 5) for v in y]}
    cal["months"], cal["rows"] = [pr.month.min(), pr.month.max()], len(pr)
    (OUT / f"calibration_{H}d.json").write_text(json.dumps(cal), encoding="utf-8")
    # honest check: calibrate each month with curves fit only on months whose outcomes were all known when it began
    # (a month's last day + H days before the month starts: 2 months back at 7 / 30 days, 4 at 90)
    ms = sorted(pr.month.unique())
    known = lambda m, cur: pd.Period(m, "M").end_time + pd.Timedelta(days=H) < pd.Period(cur, "M").start_time
    checked = []
    for side, c in CALIB_CLASSES.items():
        pr[f"c_{side}"] = np.nan
        for m in ms:
            past = [p for p in ms if known(p, m)]
            if len(past) < 3:
                continue
            d, cur = pr[pr.month.isin(past)], pr.month == m
            x, y = calib_curve(d[f"p_{side}"], d.y == c)
            pr.loc[cur, f"c_{side}"] = np.interp(pr.loc[cur, f"p_{side}"], x, y)
            if side == "up":
                checked.append(m)
    bins = [0, .1, .2, .3, .4, .5, .6, .7, .8, 1.001]
    md = [f"# Calibration of the site's {H}-day scores\n",
          f"_{len(pr):,} out-of-sample test rows, {ms[0]} to {ms[-1]}. \"came true\" = the {np.expm1(FLAT):.0%}+ move "
          f"happened. Top steps of each curve pooled until they hold {CALIB_TAIL} rows. Calibrated columns: curves fit only "
          f"on earlier months whose outcomes were all known by then (from {checked[0] if checked else '-'})._\n"]
    for side in CALIB_CLASSES:
        hit = pr.y == CALIB_CLASSES[side]
        t = pr.assign(hit=hit, b=pd.cut(pr[f"p_{side}"], bins, right=False)).groupby("b", observed=True).agg(
            rows=("hit", "size"), mean_score=(f"p_{side}", "mean"), came_true=("hit", "mean"))
        c = pr.dropna(subset=[f"c_{side}"])
        tc = c.assign(hit=hit[c.index], b=pd.cut(c[f"c_{side}"], bins, right=False)).groupby("b", observed=True).agg(
            rows=("hit", "size"), mean_calibrated=(f"c_{side}", "mean"), came_true=("hit", "mean"))
        call = pr[pr[["p_down", "p_flat", "p_up"]].values.argmax(1) == CALIB_CLASSES[side]]
        md += [f"\n## {side}: raw score vs how often it came true\n", t.to_markdown(floatfmt=".3f"),
               f"\n\nRows called \"likely {side}\": {len(call):,}, mean raw score {call[f'p_{side}'].mean():.3f}, "
               f"came true {(call.y == CALIB_CLASSES[side]).mean():.3f}.\n",
               f"\n### {side}: calibrated (earlier months only) vs how often it came true\n", tc.to_markdown(floatfmt=".3f")]
    (OUT / f"calibration_{H}d.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


def main():
    if sys.argv[1:2] == ["calib-refit"]:  # curves and tables again from the saved calib predictions, no model runs
        return calib_fit(pd.read_csv(OUT / f"calib_preds_{H}d.csv.gz"))
    log, first_batch = contiguous_log()
    V, nchg, rarity = daily_values(log)
    df = features(V, nchg, rarity)
    lab = df[df.y >= 0].y.value_counts(normalize=True).sort_index()
    print(f"window {V.index[0].date()} -> {V.index[-1].date()} (batches {first_batch}+), {V.shape[1]} pet variants, "
          f"{len(df):,} rows; down/flat/up = {lab.round(3).tolist()}", flush=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    out, title = "elve_model", "Elve-only model"
    last = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None
    if mode == "forecast":
        base = [c for c in df.columns if c not in NOT_FEATURES]
        # "forecast amvgg": shown at 7 days, a live trial at 30. Same model and rows as the real forecast, plus AMVGG's value moves (blank
        # before 2026-07, when AMVGG's log starts). Saved apart and scored against the real one (track_record.py).
        trial = "amvgg" in sys.argv[2:]
        df, cols = add_groups(df, V, ("offers", "events") + (("amvgg",) if trial else ()), optional=("amvgg",))
        forecast_main(df, base + [c for cs in cols.values() for c in cs], V, "_amvgg" if trial else "")
        return
    if mode == "calib":
        base = [c for c in df.columns if c not in NOT_FEATURES]
        df, cols = add_groups(df, V, ("offers", "events"))
        calib_main(df, base + [c for cs in cols.values() for c in cs], last)
        return
    if mode == "nn":
        base = [c for c in df.columns if c not in NOT_FEATURES]
        df, cols = add_groups(df, V, ("offers", "events"))
        nn_main(df, base + [c for cs in cols.values() for c in cs], V, last)
        return
    if mode == "tiers":
        base = [c for c in df.columns if c not in NOT_FEATURES]
        df, cols = add_groups(df, V, ("offers", "events"))
        tiers_main(df, base + [c for cs in cols.values() for c in cs], V, last)
        return
    if mode == "size":
        base = [c for c in df.columns if c not in NOT_FEATURES]
        df, cols = add_groups(df, V, ("offers", "events"))
        size_main(df, base + [c for cs in cols.values() for c in cs], V, lab, last)
        return
    if mode in ("ads", "events", "both", "amvgg", "trades"):  # same test with and without extra feature groups
        base = [c for c in df.columns if c not in NOT_FEATURES]
        groups = {"ads": ("offers",), "events": ("events",), "both": ("offers", "events"), "amvgg": ("amvgg",),
                  "trades": ("offers", "events", "trades")}[mode]
        df, cols = add_groups(df, V, groups)
        sets = {"": base, **{f" + {g}": base + cs for g, cs in cols.items()}}
        if mode == "trades":  # the question is what trades add to the site's model
            site = base + cols["offers"] + cols["events"]
            sets = {" + offers + events": site, " + offers + events + trades": site + cols["trades"]}
        elif len(cols) > 1:
            sets[" + offers + events"] = base + [c for cs in cols.values() for c in cs]
        res, (coef, feats) = walk_forward(df, sets, last)
        label = {"ads": "offer", "events": "game-update (news)", "both": "offer and game-update (news)",
                 "amvgg": "AMVGG value-move", "trades": "completed-trade"}[mode]
        out, title = f"{mode}_model", f"Elve model with {label} features"
    else:
        res, (coef, feats) = walk_forward(df, last=last)

    out += SUFFIX
    OUT.mkdir(exist_ok=True)
    res.to_csv(OUT / f"{out}_folds.csv", index=False)
    summ = res.drop(columns=["month", "n_test"]).groupby("model", sort=False).mean()
    pick_md, pick_cols = tables(res, summ)
    upcoef = pd.Series(coef[2] - coef[0], index=feats).sort_values()
    md = [f"# {title}: {H}-day up/flat/down\n",
          f"_Window {V.index[0].date()} to {V.index[-1].date()}, {V.shape[1]:,} pet variants, {len(df):,} rows. "
          f"Flat = move under {np.expm1(FLAT):.0%}. Class shares down/flat/up: {', '.join(f'{x:.1%}' for x in lab)}._\n",
          f"Walk-forward by month ({res.month.nunique()} test months), averages:\n",
          summ.drop(columns=pick_cols[1:] + ["universe mean change"]).to_markdown(floatfmt=".3f"), *pick_md,
          "\n\n## Per month: macro F1\n",
          res.pivot(index="month", columns="model", values="macro F1").to_markdown(floatfmt=".3f"),
          "\n\n## Logistic regression: features pushing toward up (+) or down (-), last fold\n",
          pd.concat([upcoef.head(8), upcoef.tail(8)]).to_frame("up minus down coef").to_markdown(floatfmt=".3f")]
    (OUT / f"{out}.md").write_text("\n".join(md), encoding="utf-8")
    print(summ.round(3).to_string())


if __name__ == "__main__":
    main()
