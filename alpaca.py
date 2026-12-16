"""Small client for Alpaca's free market data API.

Keys come from a .env file next to this script (or environment variables):

    APCA_API_KEY_ID=PK...
    APCA_API_SECRET_KEY=...

The free "Basic" plan gives all-exchange (SIP) bars with a 15-minute delay.
That is enough to rank pre-market gappers, as long as you remember the
numbers are 15 minutes old.
"""
import os
import time
from pathlib import Path

import requests

DATA = "https://data.alpaca.markets"
TRADING = "https://paper-api.alpaca.markets"


def _load_env():
    env = Path(__file__).parent / ".env"
    if env.exists():
        # utf-8-sig: Notepad may add an invisible BOM at the start of the file
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()
if not os.environ.get("APCA_API_KEY_ID") or not os.environ.get("APCA_API_SECRET_KEY"):
    # First run: ask for the keys and save them in .env, so nobody has to create the file by hand.
    print("No Alpaca keys found yet. Paste them from your Alpaca paper dashboard (API Keys).")
    key = input("Key (starts with PK): ").strip().strip('"')
    secret = input("Secret: ").strip().strip('"')
    if not key or not secret:
        raise SystemExit("Both the Key and the Secret are needed. Run the scanner again to retry.")
    (Path(__file__).parent / ".env").write_text(
        f"APCA_API_KEY_ID={key}\nAPCA_API_SECRET_KEY={secret}\n", encoding="utf-8")
    os.environ["APCA_API_KEY_ID"], os.environ["APCA_API_SECRET_KEY"] = key, secret
    print("Saved in .env - you won't be asked again.\n")
session = requests.Session()
session.headers.update({
    "APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", ""),
    "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", ""),
})


def get(url: str, params: dict | None = None) -> dict | list:
    for attempt in range(5):
        r = session.get(url, params=params, timeout=30)
        if r.status_code == 429:                  # 200 calls/min on the free plan
            time.sleep(3 * (attempt + 1))
            continue
        if r.status_code == 401 or (r.status_code == 403 and "forbidden" in r.text.lower() and "sip" not in r.text.lower()):
            raise SystemExit("Alpaca rejected the keys. Delete the .env file in this folder and run the "
                             "scanner again to paste them once more (use your paper-trading keys).")
        if r.status_code == 403:
            raise SystemExit("Alpaca's free plan can't show the last 15 minutes of all-exchange data. "
                             f"Pick an earlier --at time. ({r.text[:120]})")
        r.raise_for_status()
        return r.json()
    raise RuntimeError("Alpaca kept rate-limiting us; try again in a minute.")


def assets() -> list[dict]:
    return get(f"{TRADING}/v2/assets", {"status": "active", "asset_class": "us_equity"})


def bars(symbols: list[str], timeframe: str, start: str, end: str | None = None,
         batch: int = 200) -> dict[str, list[dict]]:
    """All bars for many symbols, following next_page_token. Feed: SIP (all exchanges)."""
    out: dict[str, list[dict]] = {}
    for i in range(0, len(symbols), batch):
        params = {"symbols": ",".join(symbols[i:i + batch]), "timeframe": timeframe,
                  "start": start, "limit": 10000, "feed": "sip", "adjustment": "split"}
        if end:
            params["end"] = end
        while True:
            data = get(f"{DATA}/v2/stocks/bars", params)
            for sym, rows in (data.get("bars") or {}).items():
                out.setdefault(sym, []).extend(rows)
            token = data.get("next_page_token")
            if not token:
                break
            params["page_token"] = token
    return out
