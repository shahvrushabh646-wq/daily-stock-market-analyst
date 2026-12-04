# Daily Stock Market Analyst — FINAL

All-in-one system: FII/DII, all-sector scanning, news+sentiment, dashboard, scanner, strategies, walk-forward backtester, Telegram bot, tests.

## Run

```bash
pip install -r requirements.txt
streamlit run app/dashboard.py
python run_scanner.py
pytest -q
```

## Telegram

```bash
export TELEGRAM_TOKEN=your_token
export TELEGRAM_CHAT_ID=your_chat_id
python automation/telegram_bot.py
```
