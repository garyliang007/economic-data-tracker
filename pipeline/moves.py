"""Flag unusual share price moves and write site/data/moves.json.

A share is listed if it moved, up or down, by at least 3% in a day, 6% in a week or 10% in a month.
Prices come from Alpha Vantage's free service (25 requests a day), read with the key in the
ALPHAVANTAGE_KEY environment variable. Only names and percentages are written, never prices.
Runs once a day: later runs on the same day do nothing.
"""
import json
import os
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

from build import OUT, back
from sources import get

LIMITS = dict(day=3, week=6, month=10)
FILE = OUT / "moves.json"
STOCKS = json.loads((OUT / "stocks.json").read_text())  # the page reads the same list


def closes(symbol, key):
    url = ("https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&outputsize=compact"
           f"&symbol={symbol}&apikey={key}")
    for wait in (15, 65, 0):
        j = json.loads(get(url))
        days = j.get("Time Series (Daily)")
        if days:
            return sorted((d, float(v["4. close"])) for d, v in days.items())
        time.sleep(wait)  # over the per-minute limit
    message = str(j.get("Information") or j.get("Note") or j.get("Error Message"))
    raise ValueError(message.replace(key, "***")[:200])


def moves(points):
    """Percent change over a day, a week and a month; None where the share has no price that far back."""
    today, last = points[-1]
    out = dict(day=(last / points[-2][1] - 1) * 100 if len(points) > 1 else None)
    week = (date.fromisoformat(today) - timedelta(days=7)).isoformat()
    for name, target in (("week", week), ("month", back(today, 1))):
        base = next((v for d, v in reversed(points) if d <= target), None)
        out[name] = (last / base - 1) * 100 if base else None
    return {k: None if v is None else round(v, 2) for k, v in out.items()}


def looks_split(points):
    """Free prices are not adjusted for splits, which would look like a crash or a leap."""
    recent = [v for d, v in points if d >= back(points[-1][0], 2)]
    return any(not 0.6 < b / a < 1.67 for a, b in zip(recent, recent[1:]))


def main():
    key = os.environ.get("ALPHAVANTAGE_KEY", "").strip()
    old = json.loads(FILE.read_text()) if FILE.exists() else {}
    if not key:
        print("moves: no ALPHAVANTAGE_KEY, skipped")
        if not old:
            FILE.write_text('{"asOf":null}\n')
        return
    if old.get("checked") == date.today().isoformat():
        print("moves: already done today")
        return
    found, missed, as_of = [], [], ""
    shares = [s for g in STOCKS for s in g["stocks"]]
    for s in shares:
        try:
            points = closes(s["symbol"].split(":")[1], key)
            if looks_split(points):
                raise ValueError("possible share split")
            m = moves(points)
        except Exception as e:
            missed.append(s["name"])
            print(f"moves: {s['name']}: {re.sub(re.escape(key), '***', str(e))}", file=sys.stderr)
            continue
        as_of = max(as_of, points[-1][0])
        hit = [k for k, limit in LIMITS.items() if m[k] is not None and abs(m[k]) >= limit]
        if hit:
            found.append(dict(name=s["name"], symbol=s["symbol"], date=points[-1][0], hit=hit, **m))
        time.sleep(2)
    if len(missed) * 2 > len(shares):
        print("moves: too many failures, keeping the last list", file=sys.stderr)
        return
    found.sort(key=lambda m: -max(abs(m[k]) / LIMITS[k] for k in m["hit"]))
    FILE.write_text(json.dumps(dict(asOf=as_of, checked=date.today().isoformat(), limits=LIMITS,
                                    count=len(shares) - len(missed), missed=missed, moves=found), indent=1) + "\n")
    print(f"moves: {len(found)} of {len(shares)} shares flagged")


if __name__ == "__main__":
    main()
