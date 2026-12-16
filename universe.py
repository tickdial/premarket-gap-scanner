"""Which stocks to scan: every active, tradable US common stock on a real exchange.

Alpaca's asset list has no "is this an ETF" flag, so we drop NYSE Arca
(home of most ETFs) and names that point to funds, trusts, warrants,
units, rights and preferreds.
"""
import json
import re
from datetime import date
from pathlib import Path

from alpaca import assets

CACHE = Path(__file__).parent / "data" / "universe.json"
EXCHANGES = {"NASDAQ", "NYSE", "AMEX"}
# Whole words only: " unit" must not drop "United Airlines".
SKIP = re.compile(r"\b(etfs?|etns?|funds?|warrants?|units?|rights?|preferred|notes|debentures?|"
                  r"acquisition corp|depositary units|proshares|direxion|ishares|spdr|invesco|"
                  r"wisdomtree|vaneck|graniteshares|leverage shares|defiance|tradr|t-rex|yieldmax|"
                  r"(?:income|bond|muni\w*|term|credit|floating[- ]rate|duration|dividend|strategy)\b.{0,40}\btrust)\b", re.I)


def clean(name: str) -> str:
    """'Vanda Pharmaceuticals Inc. Common Stock' -> 'Vanda Pharmaceuticals Inc.'"""
    name = re.split(r"\s+(?:-\s+)?(?:Class [A-Z]\s+)?(?:Common Stock|Common Shares|Ordinary Shares|"
                    r"American Depositary Shares|American depositary shares|ADS\b|Depositary Shares)",
                    name, maxsplit=1)[0]
    return name.strip(" ,-")


def load_universe(refresh: bool = False) -> dict[str, str]:
    """Return {symbol: company name}. Cached for the day in data/universe.json."""
    if CACHE.exists() and not refresh and date.fromtimestamp(CACHE.stat().st_mtime) == date.today():
        return json.loads(CACHE.read_text())
    keep = {}
    for a in assets():
        name = a.get("name") or ""
        if (a.get("tradable") and a.get("exchange") in EXCHANGES
                and not SKIP.search(name)):
            keep[a["symbol"]] = clean(name)
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(dict(sorted(keep.items()))))
    return keep


if __name__ == "__main__":
    u = load_universe(refresh=True)
    print(f"{len(u)} stocks, e.g. {', '.join(list(u)[:5])}")
