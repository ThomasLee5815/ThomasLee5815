"""Fetch current quotes from Finnhub and write data/prices.json.

Run by .github/workflows/update-prices.yml. Needs the FINNHUB_API_KEY
environment variable (stored as a GitHub Actions secret, never in the repo).
If a quote fails, the last saved price for that ticker is kept.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

TICKERS = ["SNOW", "LNG", "CEG", "AROC", "DAL", "BGS", "HD"]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "prices.json")
BASE = os.environ.get("FINNHUB_BASE", "https://finnhub.io/api/v1")


def quote(symbol, key):
    url = f"{BASE}/quote?" + urllib.parse.urlencode({"symbol": symbol, "token": key})
    with urllib.request.urlopen(url, timeout=15) as r:
        q = json.load(r)
    # Finnhub returns c=0 for unknown symbols
    if not q.get("c"):
        raise ValueError(f"no price returned for {symbol}")
    return {"price": round(q["c"], 2), "day_change_pct": q.get("dp"), "quote_time": q.get("t")}


def main():
    key = os.environ.get("FINNHUB_API_KEY")
    if not key:
        sys.exit("FINNHUB_API_KEY is not set")

    try:
        with open(OUT) as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    prices = data.get("prices", {})

    ok = 0
    for t in TICKERS:
        try:
            prices[t] = quote(t, key)
            ok += 1
        except Exception as e:  # keep the previous value for this ticker
            print(f"warning: {t}: {e}", file=sys.stderr)
        time.sleep(1.1)  # stay well under the free tier's 60 calls/minute

    if ok == 0:
        sys.exit("every quote failed; leaving prices.json unchanged")

    data = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "prices": prices}
    with open(OUT, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"updated {ok}/{len(TICKERS)} tickers")


if __name__ == "__main__":
    main()
