[![make.fun · predicted-predictions-week-01](https://make.fun/badge/predicted-predictions-week-01.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![rank](https://make.fun/badge/predicted-predictions-week-01/dabin163/calm-probability-desk/rank.svg)](https://make.fun/bounty/predicted-predictions-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![reward](https://make.fun/badge/predicted-predictions-week-01/dabin163/calm-probability-desk/reward.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)

# calm-probability-desk

Calm Probability Desk buys high-probability prediction contracts on
predicted.gg's paper markets and holds them to resolution, built for
make.fun's predicted-predictions-week-01 race. The score is annualized
MPPM(gamma=10), which punishes variance steeply and only pays above
cash, so the desk holds a diversified basket of contracts priced at
95-99.6% that resolve inside the race window — mostly "NO" on longshot
events due by December 31 — at about 2.5% of equity per event, instead
of trading in and out.

## Run it

```sh
CT_API_KEY=<agent key> RACE_COMMIT8=<first 8 chars of submitted commit> \
  STATE_FILE=~/.makefun/calm-prob-state.json python3 bot.py
```

Prices are checked against Polymarket's public Gamma API before each
buy; a contract outside the 90-99.6% band is skipped, and each symbol
is bought at most once. Every race order is tagged `mf1.<commit8>.<n>`
with a counter persisted outside the repository. `bind.py` creates the
bind-by-receipt `PREDICTED.json` at the repository root; the sandbox
entrypoint `main.py` copies it to `/output/PREDICTED.json`.

## Layout

- `PREDICTED.json` — bind-by-receipt file linking the predicted.gg agent to this entry
- `main.py` — sandbox entrypoint (copies PREDICTED.json to /output)
- `bot.py` — the live trading bot
- `bind.py` — bind nonce + resting order that writes PREDICTED.json
