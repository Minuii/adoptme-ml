"""Checks for offer_cache.py with made-up offer files: a build on top of a cache must equal a build from nothing.

    python tests/test_offer_cache.py      # or: pytest tests
"""
import gzip
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import offer_cache


def write(path, *ads):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        fh.writelines(json.dumps({"id": i, "t": t}) + "\n" for i, t in ads)


def test_cached_build_equals_fresh_build():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        offer_cache.DATA, offer_cache.CACHE = tmp / "data", tmp / "cache"
        ads, calls = tmp / "data" / "ads", []

        def compute(rows):
            calls.append({a["t"][:10] for _, a in rows})
            return [(code, a["id"]) for code, a in rows]

        def build(name="x", first="2026-01-02", sig="s"):
            calls.clear()
            files = [("A", f) for f in sorted(ads.glob("*/*.gz"))]
            return offer_cache.per_day(name, files, first, compute, sig)

        def check(redone, **kw):
            got = build(**kw)
            assert len(calls) == redone, calls
            n[0] += 1
            assert got == build(name=f"fresh{n[0]}", **kw)

        n = [0]
        write(ads / "backfill" / "2026-01.gz", (1, "2026-01-01T05:00"), (2, "2026-01-02T05:00"), (3, "2026-01-04T05:00"))
        write(ads / "2026-01-02" / "a.gz", (4, "2026-01-02T09:00"))
        write(ads / "2026-01-03" / "a.gz", (5, "2026-01-03T09:00"))
        check(3)  # days 2, 3, 4; day 1 is before the first day
        check(0)  # nothing new
        write(ads / "2026-01-03" / "b.gz", (6, "2026-01-03T23:59"))
        write(ads / "2026-01-04" / "a.gz", (7, "2026-01-04T00:01"))
        check(2)  # a run just after midnight writes one file per day: both days change
        write(ads / "2026-01-03" / "a.gz", (5, "2026-01-03T09:00"), (8, "2026-01-03T10:00"), (9, "2026-01-03T11:00"))
        check(1)  # a file that grew
        (ads / "2026-01-04" / "a.gz").unlink()
        check(1)  # a file that went away
        write(ads / "backfill" / "2026-02.gz", (10, "2026-01-02T07:00"), (11, "2026-01-04T07:00"))
        check(2)  # a backfill file touches every day it holds
        check(0, first="2026-01-03")  # the window moved on
        check(2, first="2026-01-03", sig="other")  # new item names or code: everything again
        next(offer_cache.CACHE.glob("x.*")).write_bytes(b"broken")
        check(2, first="2026-01-03", sig="other")


if __name__ == "__main__":
    test_cached_build_equals_fresh_build()
    print("ok")
