"""Pre-market gap scanner (free data from Alpaca).

    python scan.py                          # scan right now
    python scan.py --loop 3                 # rescan every 3 minutes until the open
    python scan.py --min-gap 5 --top 15     # stricter filters
    python scan.py --date 2026-12-10 --at 09:00   # replay a past morning

Finds US stocks trading above (or below) yesterday's close before the open,
ranks them by gap size and adds relative volume (RVAT) for the leaders.
Free data runs 15 minutes behind the market.
"""
import argparse
import csv
import time as clock
from datetime import date, datetime, time, timedelta
from pathlib import Path

from rich.console import Console
from rich.table import Table

import alpaca
from premarket import ET, MARKET_OPEN, PM_OPEN, cutoff_now, premarket_today, prev_close, rvat
from universe import load_universe

console = Console()


def iso(d: date, t: time) -> str:
    return datetime.combine(d, t, ET).isoformat()


def scan(names: dict[str, str], args, day: date, at: datetime) -> list[dict]:
    symbols = list(names)
    end = None if args.date is None else at.isoformat()
    daily = alpaca.bars(symbols, "1Day", (day - timedelta(days=12)).isoformat(), end)
    intraday = alpaca.bars(symbols, "5Min", iso(day, PM_OPEN), end)

    rows = []
    for sym in symbols:
        d = daily.get(sym, [])
        prev = prev_close(d, day)
        last, pm_vol, pm_usd = premarket_today(intraday.get(sym, []), day)
        if not prev or not last or last < args.min_price:
            continue
        gap = (last / prev - 1) * 100
        if gap < args.min_gap and not (args.downs and gap <= -args.min_gap):
            continue
        past = [b["v"] for b in d if b["t"][:10] < day.isoformat()][-10:]
        rows.append({"symbol": sym, "name": names[sym], "gap_pct": round(gap, 2),
                     "price": last, "prev_close": prev, "pm_vol": pm_vol, "pm_usd": round(pm_usd),
                     "avg_vol": sum(past) / len(past) if past else 0})
    rows = [r for r in rows if r["pm_usd"] >= args.min_pm_usd]
    rows.sort(key=lambda r: abs(r["gap_pct"]), reverse=True)
    top = rows[:args.top]

    if top:   # RVAT only for the leaders: it needs 20 days of 5-minute bars
        hist = alpaca.bars([r["symbol"] for r in top], "5Min",
                           iso(day - timedelta(days=32), PM_OPEN), end, batch=25)
        cut = MARKET_OPEN if args.date and not args.at else cutoff_now(at)
        for r in top:
            r["rvat"] = rvat(hist.get(r["symbol"], []), day, cut, r["avg_vol"])
    return top


def human(n) -> str:
    if n is None:
        return "–"
    for unit, size in (("M", 1e6), ("K", 1e3)):
        if n >= size:
            return f"{n / size:.1f}{unit}"
    return str(int(n))


def usd(n) -> str:
    """12_500_000 -> $12.5m, 52_000_000 -> $52m"""
    for unit, size in (("b", 1e9), ("m", 1e6), ("k", 1e3)):
        if n >= size:
            v = n / size
            return f"${v:.0f}{unit}" if v >= 10 else f"${v:.1f}".rstrip("0").rstrip(".") + unit
    return f"${n:.0f}"


def show(rows: list[dict], n: int, at: datetime, live: bool):
    stamp = f"data up to {(at - timedelta(minutes=15 if live else 0)):%H:%M} ET"
    t = Table(title=f"Pre-market gappers · {at:%a %d %b} · {stamp} · {n:,} stocks scanned",
              title_justify="left", header_style="bold")
    for col, j in (("Ticker", "left"), ("Company", "left"), ("Gap", "right"), ("Price", "right"),
                   ("Prev close", "right"), ("PM $ volume", "right"), ("RVAT", "right")):
        t.add_column(col, justify=j, no_wrap=col != "Company", max_width=30 if col == "Company" else None)
    for r in rows:
        g, rv = r["gap_pct"], r.get("rvat")
        t.add_row(r["symbol"], r["name"],
                  f"[{'green' if g > 0 else 'red'}]{g:+.1f}%[/]",
                  f"{r['price']:.2f}", f"{r['prev_close']:.2f}", usd(r["pm_usd"]),
                  "–" if rv is None else (f"[bold yellow]{rv:.1f}x[/]" if rv >= 2 else f"{rv:.1f}x"))
    console.print(t)
    if not rows:
        console.print("[dim]No gappers match your filters yet. Pre-market runs 04:00–09:30 ET.[/]")


def save(rows: list[dict], at: datetime):
    if not rows:
        return
    out = Path(__file__).parent / "data" / f"gappers_{at:%Y-%m-%d_%H%M}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser(description="Pre-market gap scanner")
    p.add_argument("--min-gap", type=float, default=3.0, help="minimum gap in percent (default 3)")
    p.add_argument("--min-price", type=float, default=1.0, help="skip stocks below this price (default 1)")
    p.add_argument("--min-pm-usd", type=float, default=50_000, help="minimum pre-market dollar volume (default 50,000)")
    p.add_argument("--top", type=int, default=20, help="how many gappers to show (default 20)")
    p.add_argument("--downs", action="store_true", help="include gap-downs")
    p.add_argument("--loop", type=float, default=0, help="rescan every N minutes until the open")
    p.add_argument("--date", type=date.fromisoformat, help="replay a past morning, e.g. 2026-12-10")
    p.add_argument("--at", type=time.fromisoformat, help="with --date: time of day in ET (default 09:30)")
    args = p.parse_args()

    names = load_universe()
    while True:
        started = clock.time()
        if args.date:
            at = datetime.combine(args.date, args.at or MARKET_OPEN, ET)
        else:
            at = datetime.now(ET)
        rows = scan(names, args, at.date(), at)
        show(rows, len(names), at, live=args.date is None)
        save(rows, at)
        console.print(f"[dim]Scan took {clock.time() - started:.0f}s · saved to data/[/]")
        if not args.loop or args.date or datetime.now(ET).time() >= MARKET_OPEN:
            break
        clock.sleep(max(10, args.loop * 60 - (clock.time() - started)))


if __name__ == "__main__":
    main()
