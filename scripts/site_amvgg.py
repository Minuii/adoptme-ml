# One-off (23 Dec 2026): run from the project folder on Kaggle, H=7 PYTHONPATH=. python scripts/site_amvgg.py
# The site's 7-day model (offers + news, trained on every row since offers start) with and without amvgg's value moves,
# exactly as the daily forecast / live trial build them; walk-forward by month, test months Aug 2026 on.
import sys, gc
import numpy as np, pandas as pd, elve_model as M
log, _ = M.contiguous_log(); V, n, r = M.daily_values(log); df = M.features(V, n, r)
base = [c for c in df.columns if c not in M.NOT_FEATURES]
df, cols = M.add_groups(df, V, ("offers", "events", "amvgg"), optional=("amvgg",))
site = base + cols["offers"] + cols["events"]
sets = {"site": site, "site + amvgg": site + cols["amvgg"]}
d = df[df.y >= 0]; rows, keep = [], []
for m in pd.period_range("2026-08", d.day.max().to_period("M"), freq="M"):
    te = d[d.day.dt.to_period("M") == m]; tr = d[d.day < te.day.min() - pd.Timedelta(days=M.H)]
    P = {"repeat last change": M.baselines(te)["repeat last change (30d)"]}
    for k, f in sets.items():
        f = M.varying(tr, f)
        P[k] = M._classifier().fit(tr[f].values, tr.y.values).predict_proba(te[f].values)
    out = te[["day", "name", "label", "kind", "log_value", "target", "y"]].copy()
    for k, p in P.items():
        rows.append(dict(month=str(m), model=k, n_test=len(te), days=te.day.nunique(), **M.scores(te.y.values, p, te)))
        if k != "repeat last change": out[k + "|dn"], out[k + "|up"] = p[:, 0].round(5), p[:, 2].round(5)
        else: out["rep"] = p.argmax(1)
    keep.append(out); print(m, len(tr), len(te), type(M._classifier()).__name__, flush=True)
R = pd.DataFrame(rows); R.to_csv("results/site_amvgg_folds.csv", index=False)
pd.concat(keep).to_csv("results/site_amvgg_preds.csv.gz", index=False)
print(R.drop(columns=["month"]).groupby("model", sort=False).mean().round(3).T.to_string())
