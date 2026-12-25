"""Download every series in the catalog and write site/data/*.json.

    python pipeline/build.py            all series
    python pipeline/build.py us-cpi ... only these

A series that fails keeps its last good figures and is marked stale.
The run fails only if more than a quarter of the series did.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from catalog import SERIES
from sources import FETCH, PUBLISHED, link

OUT = Path(__file__).resolve().parent.parent / "site" / "data"
REGIONS = ("commodities", "us", "eu", "uk", "cn")


def back(d, months):
    y, m = divmod(int(d[:4]) * 12 + int(d[5:7]) - 1 - months, 12)
    return f"{y}-{m + 1:02d}{d[7:]}"


def calc(raw, how, freq):
    """Compare by date, not position, so a missing month never shifts the comparison."""
    if how is None:
        return raw
    if isinstance(how, float):
        return {d: v * how for d, v in raw.items()}
    if how == "less100":
        return {d: v - 100 for d, v in raw.items()}
    step = 12 if how == "yoy" else {"M": 1, "Q": 3}[freq]
    out = {}
    for d, v in raw.items():
        p = raw.get(back(d, step))
        if p is None:
            continue
        out[d] = v - p if how == "diff" else (v / p - 1) * 100
    return out


def thin(points):
    """Daily history older than ten years keeps one point a week."""
    cut = (date.today() - timedelta(days=3653)).isoformat()
    old = {date.fromisoformat(d).isocalendar()[:2]: (d, v) for d, v in points if d < cut}
    return list(old.values()) + [p for p in points if p[0] >= cut]


def near(points, target):
    """Last value on or before the target date."""
    return next((v for d, v in reversed(points) if d <= target), None)


def pct(v, base):
    return round((v / base - 1) * 100, 2) if base and base > 0 and v > 0 else None


def summarise(s, pts):
    d, v = pts[-1]
    prev = pts[-2] if len(pts) > 1 else (None, None)
    if s["id"].endswith(("policy", "mro")):  # previous level, not yesterday's identical one
        prev = next((p for p in reversed(pts) if p[1] != v), prev)
    since = d
    for p in reversed(pts):
        if p[1] != v:
            break
        since = p[0]
    recent = pts[-30:] if s["freq"] != "D" else pts[-250::8] + [pts[-1]]
    hi, lo = max(pts, key=lambda p: p[1]), min(pts, key=lambda p: p[1])
    rec = {k: s[k] for k in ("id", "name", "region", "group", "source", "unit", "freq", "dec", "kind", "note")}
    rec |= dict(area=s.get("area"), link=link(s["source"], s["code"]), date=d, last=v, prev=prev[1], prevDate=prev[0],
                since=since, hi=hi[1], hiDate=hi[0], lo=lo[1], loDate=lo[0], start=pts[0][0], spark=[p[1] for p in recent])
    if s["kind"] == "price":
        for key, months in (("m1", 1), ("y1", 12)):
            base = near(pts, back(d, months))
            rec[key] = pct(v, base)
        if s["freq"] == "D":
            rec["d1"] = pct(v, prev[1])
            rec["w1"] = pct(v, near(pts, (date.fromisoformat(d) - timedelta(days=7)).isoformat()))
    return rec


def published(s, rec, was, first):
    """The day the latest figure came out: from the publisher, or the day this job first saw it."""
    if s["id"].endswith(("policy", "mro")):
        return rec["since"]
    if s["freq"] == "D":
        return None
    if s["source"] == "ons":
        return PUBLISHED[s["code"]]
    if was and was.get("published") and (was["date"], was["last"]) == (rec["date"], rec["last"]):
        return was["published"]
    if was and (was["date"], was["last"]) != (rec["date"], rec["last"]):
        return date.today().isoformat()
    known = first.get(s["id"])
    return known[1] if known and known[0] == rec["date"] else None


def load(name, default):
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else default


def main(only):
    OUT.mkdir(parents=True, exist_ok=True)
    old = {r["id"]: r for r in load("index.json", {"series": []})["series"]}
    hist = {r["id"]: r for g in REGIONS for r in load(f"{g}.json", [])}
    todo = [s for s in SERIES if not only or s["id"] in only]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

    def fetch(s):
        try:
            raw = FETCH[s["source"]](s["code"])
            pts = [(d, round(v, 4)) for d, v in sorted(calc(raw, s["calc"], s["freq"]).items()) if d >= "1960"]
            if not pts:
                raise ValueError("no observations")
            return s, thin(pts) if s["freq"] == "D" else pts, None
        except Exception as e:  # one bad source must not stop the rest
            return s, None, f"{type(e).__name__}: {e}"

    first = json.loads((Path(__file__).parent / "first_published.json").read_text())
    failed = []
    with ThreadPoolExecutor(12) as pool:
        for s, pts, err in pool.map(fetch, todo):
            if err:
                failed.append(s["id"])
                print(f"FAIL {s['id']}: {err}", file=sys.stderr)
                if s["id"] in old:
                    old[s["id"]]["stale"] = True
                continue
            rec = summarise(s, pts)
            rec["published"] = published(s, rec, old.get(s["id"]), first)
            old[s["id"]] = rec | {"fetched": now}
            hist[s["id"]] = dict(id=s["id"], d=[p[0] for p in pts], v=[p[1] for p in pts])

    ids = [s["id"] for s in SERIES if s["id"] in old]
    dump = lambda o: json.dumps(o, separators=(",", ":"), ensure_ascii=False)
    (OUT / "index.json").write_text('{"built":"%s","series":[\n%s\n]}\n' % (now, ",\n".join(dump(old[i]) for i in ids)))
    for g in REGIONS:
        rows = [dump(hist[i]) for i in ids if old[i]["region"] == g]
        (OUT / f"{g}.json").write_text("[\n" + ",\n".join(rows) + "\n]\n")
    print(f"{len(todo) - len(failed)} of {len(todo)} series updated")
    return 1 if len(failed) * 4 > len(todo) else 0


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
