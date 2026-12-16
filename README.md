# Free pre-market gap scanner

Finds the US stocks gapping up (or down) before the open, ranked by gap size, with pre-market dollar volume and relative volume (RVAT). It runs in your browser or in a Python terminal and uses Alpaca's free market data, so it costs nothing.

![Scanner showing example gappers with gap %, price, previous close, pre-market dollar volume and RVAT](docs/scanner.png)

*Example data: made-up stocks and numbers.*

**Step-by-step guide with screenshots:** [tickdial.com/guides/premarket-gap-scanner](https://tickdial.com/guides/premarket-gap-scanner/)

## What it shows

| Column | Meaning |
|---|---|
| Gap | Latest pre-market price against yesterday's close, in % |
| Price / Prev close | Latest pre-market price and the previous day's close |
| PM $ volume | Dollar volume traded in the pre-market so far |
| RVAT | Relative volume at this time: pre-market volume so far today against the average up to the same time over the last 20 days |

Filters: minimum gap, minimum price, minimum pre-market dollar volume and gap-downs. You can also replay a past morning. Results export to CSV or copy as a ticker list.

## Browser version (easiest)

1. Get free paper-trading API keys at [alpaca.markets](https://alpaca.markets/).
2. Download this repo (Code → Download ZIP) and double-click `scanner.html`. It opens in your web browser.
3. Paste the Key and Secret the first time, then click **Scan now**.

Nothing to install. Your keys are saved in your own browser and sent only to Alpaca. The file has no server.

## Python version (terminal)

Same maths, for people who prefer the terminal.

- **Windows:** double-click `start.bat`. The first run installs what it needs and asks for your keys.
- **Mac, Linux or manual:**

```bash
python3 -m pip install -r requirements.txt
python3 scan.py                               # scan now
python3 scan.py --loop 3                      # rescan every 3 minutes until the open
python3 scan.py --date 2026-12-10 --at 09:00  # replay a past morning
```

Options: `--min-gap`, `--min-price`, `--min-pm-usd`, `--top`, `--downs`.

Keys are read from a `.env` file next to the script (see `.env.example`) or from the environment variables `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY`. The first run creates `.env` for you. Never commit it.

## Good to know

- **15 minutes behind.** Alpaca's free data is delayed 15 minutes. The scanner shows the time the data runs up to. Check the live price in your broker before you act.
- **A list, not advice.** Many gaps fade, so a gap alone is no reason to buy.
- **Make it your own.** The scanner was written with Claude. Paste a file into a chat and ask for changes in plain English, for example "only show stocks under $20" or "play a sound when a new stock enters the top 5". The guide shows how.

## Next step

Turn the scanner into a practice trading bot that places paper orders on Alpaca: [Build a trading bot with Claude](https://tickdial.com/guides/claude-trading-bot/).

More free trading calculators (position size, risk/reward, compound interest): [tickdial.com](https://tickdial.com/)

## License

MIT. This is educational software, not investment advice. Trading involves a risk of loss.

The chart buttons in `scanner.html` open TradingView with an affiliate link: Tickdial may earn a commission if you buy a TradingView plan, at no extra cost to you.
