# Daily Stock Market Analyst

A Vercel-compatible web dashboard for daily Indian stock research. The web UI is served from `index.html`; Python serverless functions under `api/` run the existing market-data and strategy modules.

## Deploy to Vercel

1. Import this GitHub repository into Vercel (or open the existing Vercel project).
2. Set the production branch to `main`.
3. Keep the project root directory as `./`.
4. Do not set a custom Build Command or Output Directory. Vercel serves the root `index.html` and deploys the Python files in `api/` as serverless functions.
5. Deploy. No environment variables are required for the basic public-data version.

## API routes

- `GET /api/health` — deployment health check.
- `POST /api/analyze` — analyzes one supported stock. JSON body: `{"sector":"Banking","symbol":"HDFCBANK.NS","capital":100000}`.

## Local development

The Python analysis modules can be tested locally with Python 3.10+:

```bash
pip install -r requirements.txt
python -c "from market_data import get_daily_data; print(get_daily_data('HDFCBANK.NS').tail())"
```

For the browser UI and serverless API, deploy to Vercel or use the Vercel CLI with the Python runtime enabled.

## Notes

- Price history is fetched through yfinance. FII/DII and bulk/block deal sources depend on public NSE endpoints and may be blocked or delayed in serverless environments.
- A provider outage returns an explicit error; the app does not fabricate prices or signals.
- Strategy scores and candidate plans are rule-based research outputs, not guaranteed predictions or investment advice.
- The scanner and Telegram scripts remain separate command-line utilities; Vercel request functions are not a persistent scheduler.
