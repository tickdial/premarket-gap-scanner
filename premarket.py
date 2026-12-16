"""The maths: gap, pre-market volume and RVAT from 5-minute bars.

    gap %  = last pre-market price / yesterday's close - 1
    RVAT   = pre-market volume today up to now
             / average pre-market volume of the last 20 days up to the same time

Two guards learned from running this live:
  * A stock that barely trades before the open has an average near zero,
    which blows RVAT up. The average is floored at 1.5 % of its average
    daily volume.
  * RVAT is capped at 50.
"""
from collections import defaultdict
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
PM_OPEN, MARKET_OPEN = time(4, 0), time(9, 30)
DAYS, FLOOR, CAP = 20, 0.015, 50.0


def et(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(ET)


def prev_close(daily: list[dict], today) -> float | None:
    """Close of the last full session before today."""
    past = [b for b in daily if et(b["t"]).date() < today]
    return past[-1]["c"] if past else None


def premarket_today(bars5: list[dict], today) -> tuple[float | None, int, float]:
    """(last pre-market price, pre-market shares so far, pre-market dollar volume so far)."""
    pm = [b for b in bars5 if et(b["t"]).date() == today and PM_OPEN <= et(b["t"]).time() < MARKET_OPEN]
    if not pm:
        return None, 0, 0.0
    return pm[-1]["c"], int(sum(b["v"] for b in pm)), sum(b["v"] * (b.get("vw") or b["c"]) for b in pm)


def rvat(bars5: list[dict], today, cutoff: time, avg_daily_vol: float) -> float | None:
    by_day = defaultdict(float)
    for b in bars5:
        t = et(b["t"])
        if PM_OPEN <= t.time() < cutoff:
            by_day[t.date()] += b["v"]
    hist = [v for d, v in sorted(by_day.items()) if d < today][-DAYS:]
    if len(hist) < 5:
        return None
    avg = max(sum(hist) / len(hist), FLOOR * avg_daily_vol)
    return round(min(by_day.get(today, 0) / avg, CAP), 2) if avg > 0 else None


def cutoff_now(now: datetime) -> time:
    """Compare like with like: up to the time of the newest bar we can see."""
    t = (now - timedelta(minutes=15)).time()       # free data is 15 minutes behind
    return min(max(t, PM_OPEN), MARKET_OPEN)
