# Daily Stock Market Analyst

All-in-one research dashboard with FII/DII context, sector stock analysis, news sentiment, technical indicators, trade planning, scanner, walk-forward analysis, and Telegram notifications.

## Run locally

```bash
pip install -r requirements.txt
streamlit run dashboard.py
```

## Run the scanner

```bash
python run_scanner.py
```

## Run tests

```bash
pytest -q
```

## Telegram notifications

Set `TELEGRAM_TOKEN` and `TELEGRAM_CHAT_ID` as environment variables, then run:

```bash
python telegram_bot.py
```

The dashboard and scanner use the Python modules stored in the repository root. This repository does not use `data/`, `core/`, `strategies/`, or `reports/` package directories.

**Disclaimer:** Research and educational tool only. Signals are not guaranteed and are not investment advice.
