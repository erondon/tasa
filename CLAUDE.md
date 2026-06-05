# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

Single-file Python script that polls the [cotizave.com](https://api.cotizave.com) API every 3 hours, tracking the Binance USD/VES (Venezuelan Bolivar) ask rate and recording only **new all-time highs** to a CSV. A Telegram notification is sent each time a new high is detected.

## Commands

### Run directly
```powershell
python monitor_binance.py
```

### Run via Docker (persistent, auto-restart)
```powershell
docker-compose up -d --build   # build and start in background
docker-compose logs -f         # follow logs
docker-compose down            # stop
```

The `data/` directory is mounted as a volume so `binance_highs.csv` persists across container restarts.

## Architecture

`monitor_binance.py` is the entire application. Key flow:

1. **Startup** — reads `data/binance_highs.csv` to recover the previous maximum. If no history exists, fetches the current rate as the initial threshold.
2. **Loop** — sleeps `INTERVAL_HOURS` (3 h), fetches the Binance ask via `get_binance_ask()`, and compares against the running `threshold`.
3. **New high** — appends a row to the CSV, updates `threshold`, and calls `send_telegram()`.

### Configuration (top of file)
| Variable | Purpose |
|---|---|
| `API_URL` / `API_KEY` | cotizave.com endpoint and bearer token |
| `TELEGRAM_TOKEN` / `TELEGRAM_CHAT_ID` | Telegram bot credentials |
| `INTERVAL_HOURS` | Polling frequency |
| `CSV_FILE` | Path to the historical highs file (`data/binance_highs.csv`) |

All credentials are currently hardcoded. When externalizing them, use environment variables and read via `os.environ`.
