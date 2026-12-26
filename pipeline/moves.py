"""Flag unusual US share price moves and write site/data/moves.json.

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

DAILY = 25   # requests allowed per day by the free key, so the US groups can hold 25 shares at most
PAUSE = 13   # seconds between requests, which stays under five a minute
LIMITS = dict(day=3, week=6, month=10)
FILE = OUT / "moves.json"
STOCKS = json.loads((OUT / "stocks.json").read_text())  # the page reads the same list


def easter(year):
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    n = h + k - 7 * m + 114
    return date(year, n // 31, n % 31 + 1)


def market_open(d):
    """False at weekends and on US market holidays, for which Alpha Vantage repeats the previous close."""
    def nth(month, weekday, n):
        first = date(d.year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))

    def observed(month, day):
        h = date(d.year, month, day)
        return h + timedelta(days={5: -1, 6: 1}.get(h.weekday(), 0))

    new_year = date(d.year, 1, 1)
    memorial = date(d.year, 5, 31)
    holidays = {
        new_year + timedelta(days=new_year.weekday() == 6),  # not moved when it falls on a Saturday
        nth(1, 0, 3), nth(2, 0, 3), easter(d.year) - timedelta(days=2),
        memorial - timedelta(days=memorial.weekday()),
        observed(6, 19), observed(7, 4), nth(9, 0, 1), nth(11, 3, 4), observed(12, 25)}
    return d.weekday() < 5 and d not in holidays


def closes(symbol, key):
    url = ("https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&outputsize=compact"
           f"&symbol={symbol}&apikey={key}")
    for wait in (60, 0):
        if closes.used >= DAILY:
            raise ValueError("daily request limit used up")
        closes.used += 1
        j = json.loads(get(url))
        days = j.get("Time Series (Daily)")
        if days:
            return sorted((d, float(v["4. close"])) for d, v in days.items() if market_open(date.fromisoformat(d)))
        if closes.used + closes.left >= DAILY:
            break  # a second try would cost another share its request
        time.sleep(wait)
    message = str(j.get("Information") or j.get("Note") or j.get("Error Message"))
    raise ValueError(message.replace(key, "***")[:200])


closes.used = closes.left = 0  # requests made, and shares still to come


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
    shares = [s for g in STOCKS if g["region"] == "us" for s in g["stocks"]]  # the free key cannot cover the EU and UK too
    for i, s in enumerate(shares):
        if i:
            time.sleep(PAUSE)
        closes.left = len(shares) - i - 1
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
    if len(missed) * 2 > len(shares):
        print("moves: too many failures, keeping the last list", file=sys.stderr)
        return
    found.sort(key=lambda m: -max(abs(m[k]) / LIMITS[k] for k in m["hit"]))
    FILE.write_text(json.dumps(dict(asOf=as_of, checked=date.today().isoformat(), limits=LIMITS,
                                    count=len(shares) - len(missed), missed=missed, moves=found), indent=1) + "\n")
    print(f"moves: {len(found)} of {len(shares)} shares flagged")


if __name__ == "__main__":
    main()
