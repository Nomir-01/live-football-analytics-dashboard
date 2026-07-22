# Live Football Analytics Dashboard

A Streamlit football dashboard implemented with two data sources:

- `api_dashboard/` uses the official API-Football v3 endpoint with one API key.
- `scraper_dashboard/` extracts selected public match information from ESPN pages.

The project demonstrates API integration, web-data extraction, tabular processing, interactive charts, and dashboard development. The API implementation deliberately does not rotate keys or accounts to bypass provider quotas.

## Features

- Live and scheduled fixtures
- League standings
- Top scorers
- Match events and status information
- Team-form metrics
- Interactive Streamlit and Plotly visualizations

## Repository structure

```text
.
├── api_dashboard/       # API-Football implementation
├── scraper_dashboard/   # ESPN scraping implementation
├── requirements.txt     # Combined Python dependencies
└── Live-Football-Dashboard-using-API-Football.pptx
```

## Installation

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
```

Activate the environment, then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## API dashboard

Copy the example configuration without committing the resulting `.env` file:

```bash
cd api_dashboard
copy .env.example .env
```

On macOS or Linux, use `cp .env.example .env`. Add a single API-Football key:

```dotenv
API_FOOTBALL_KEY=your_key_here
```

Run the application from `api_dashboard/` so its local imports resolve correctly:

```bash
streamlit run app.py
```

Responses are cached for five minutes to conserve quota. When the provider reports that the daily quota is exhausted, the dashboard stops requesting data and displays an explanatory message.

## Scraper dashboard

From the repository root:

```bash
cd scraper_dashboard
streamlit run app.py
```

The scraper depends on ESPN page structure and can stop working when that structure changes. Use it responsibly, cache results, avoid rapid repeated requests, and comply with the source site's terms and robots guidance.

## Security

- `.env`, Streamlit secrets, Python caches, and local API-usage files are ignored.
- Never commit API credentials or store raw keys in usage-tracking files.
- If a key has previously been exposed, rotate it before using this repository.

## Validation

All Python modules can be syntax-checked without contacting either data source:

```bash
python -m compileall api_dashboard scraper_dashboard
```

Live validation requires network access and, for the API dashboard, a valid API-Football subscription with access to the selected season.
