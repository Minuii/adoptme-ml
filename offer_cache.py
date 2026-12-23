"""Per-day results over the trade offers (data/ads/), kept between site builds. Used by build_site.py and build_offers.py.
Project: https://github.com/Minuii/adoptme-ml (site: https://minuii.github.io/adoptme-ml/)

    from offer_cache import per_day
    results = per_day("demand", files, first_day, compute, signature)   # {day: compute(rows of that day)}

An offer's day is the date it was posted, and offers are only ever added in new files, so a finished day's result stays
the same. The cache (.cache/<name>.pkl.gz, gitignored; pages.yml carries it from run to run) remembers which days each file holds;
a day is worked out again only when a file holding it is new, changed size or went away. Everything is rebuilt when
`signature` changes (pass whatever else the result depends on). Without a cache the results are the same, just slower.
"""
import gzip
import hashlib
import json
import pickle
import re
from collections import defaultdict
from pathlib import Path

from scraper import DATA

CACHE = Path(__file__).parent / ".cache"
DAY = re.compile(r'"t": ?"(\d{4}-\d\d-\d\d)')  # quotes inside JSON strings are escaped, so this only matches the key
FOLDER = re.compile(r"\d{4}-\d\d-\d\d")  # the bot's day folders (the backfill has its own)


def read_lines(path):
    out = []
    try:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                out.append(line)
    except (EOFError, OSError):
        pass  # a file still being written: keep the lines read so far
    return out


def signature_of(script, *parts):
    """Changes when the calling script, scraper.py (name matching) or any of `parts` (JSON-able) does."""
    h = hashlib.sha256(json.dumps(parts).encode())
    for f in (Path(script), Path(__file__), Path(__file__).parent / "scraper.py"):
        h.update(f.read_bytes())
    return h.hexdigest()


def per_day(name, files, first_day, compute, signature):
    """files: [(site code, path)] in reading order. compute gets that day's [(site code, offer)] in the same order."""
    store = CACHE / f"{name}.pkl.gz"
    old = {"files": {}, "days": {}}
    try:
        with gzip.open(store, "rb") as fh:
            saved = pickle.load(fh)
        if saved["signature"] == signature:
            old = saved
    except Exception:  # no cache yet, or a damaged one (pickle can raise nearly anything): start over
        pass
    size = {(code, p.relative_to(DATA).as_posix()): p.stat().st_size for code, p in files}
    path = {(code, p.relative_to(DATA).as_posix()): p for code, p in files}
    held, dirty, fresh = {}, set(), {}
    for f, n in size.items():
        if f in old["files"] and old["files"][f][0] == n:
            held[f] = old["files"][f][1]
        else:
            folder = path[f].parent.name
            if FOLDER.fullmatch(folder):
                held[f] = [folder]  # scraper.save_ads files each offer under its own day: no need to read it yet
            else:  # a backfill file covers a month or more: read it to see which days (a handful of files)
                fresh[f] = read_lines(path[f])
                held[f] = sorted({m[1] for line in fresh[f] if (m := DAY.search(line))})
            dirty.update(held[f])
    for f, (n, days) in old["files"].items():
        if held.get(f) is None or size[f] != n:
            dirty.update(days)
    by_day = defaultdict(list)
    for f, days in held.items():
        for d in days:
            if d >= first_day:
                by_day[d].append(f)
    results, redone, misfiled = {}, 0, 0
    for d in sorted(by_day):
        if d not in dirty and d in old["days"]:
            results[d] = old["days"][d]
            continue
        rows = []
        for f in by_day[d]:
            for line in fresh.get(f) or read_lines(path[f]):
                m = DAY.search(line)
                if m and m[1] == d:
                    try:
                        rows.append((f[0], json.loads(line)))
                    except json.JSONDecodeError:
                        pass  # the cut-off last line of a file still being written
                elif m and len(held[f]) == 1:
                    misfiled += 1
        results[d] = compute(rows)
        redone += 1
    if misfiled:  # never seen (23 Dec: 0 in 13,796 files); it would mean save_ads files offers differently now
        print(f"::warning::{name}: {misfiled} offers sit in another day's folder and were left out", flush=True)
    CACHE.mkdir(exist_ok=True)
    with gzip.open(store, "wb", compresslevel=1) as fh:
        pickle.dump({"signature": signature, "files": {f: (size[f], held[f]) for f in size}, "days": results}, fh, protocol=5)
    print(f"{name}: {redone} of {len(results)} days worked out, the rest from the cache"
          f" ({store.stat().st_size / 1e6:.0f} MB)", flush=True)
    return results
