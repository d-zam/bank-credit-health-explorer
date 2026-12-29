# Bank Credit Health Explorer

When interest rates rose, which came first for banks: better margins or bigger loan losses? This project answers that with public data that every FDIC-insured bank reports each quarter.

**[Explore the data](https://www.daryazamora.com/bank-credit-health-explorer/)** in your browser, or read the **[design decisions](DESIGN.md)**.

## What I found

Rates began rising in March 2022. Margins recovered in three quarters. Credit card losses climbed for nine.

| | Federal funds rate | Net interest margin | Credit card net charge-off rate |
|---|---|---|---|
| Q1 2022, when rates began rising | 0.12% | 2.54% | 1.85% |
| Q4 2022, margin back near its 2019 level | 3.65% | 3.39% | 2.62% |
| Q2 2024, card losses at their highest | 5.33% | 3.16% | 4.82% |
| Q3 2026, latest | 3.67% | 3.39% | 3.52% |

Credit card losses are now lower than in any quarter of 2019, when they ranged from 3.67% to 4.26%.

The timing doesn't prove that higher rates caused the losses. Pandemic aid also kept them unusually low in 2021.

## How I checked it

For the third quarter of 2026, my totals match the FDIC's Quarterly Banking Profile: 4,205 banks, a 0.55% net charge-off rate, and a 3.39% net interest margin.

## How it works

| Step | Tool | Where |
|---|---|---|
| Pull bank financials from the FDIC API, and check the row count | Python | `fetch_fdic.py` |
| Pull interest rates and unemployment from the FRED API | Python | `fetch_fred.py` |
| Clean, type, and test the data | dbt, DuckDB | `models/staging` |
| Build the bank dimension and the quarterly facts | dbt | `models/marts` |
| Define each metric once | dbt semantic layer (MetricFlow) | `models/marts/_marts.yml` |
| Compare the results with published figures | dbt | `checks` |
| Export the tables and metric queries for the website | Python | `export_site.py` |
| Run queries in the browser | DuckDB-WASM | `docs` |

## Run it yourself

You need Python 3.11 to 3.14 and a free [FRED API key](https://fredaccount.stlouisfed.org).

```bash
git clone https://github.com/d-zam/bank-credit-health-explorer.git
cd bank-credit-health-explorer
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
echo "FRED_API_KEY=your_key_here" > .env

python fetch_fdic.py     # download the bank data
python fetch_fred.py     # download interest rates and unemployment
dbt build                # build and test the tables
python export_site.py    # export the data for the website
```

Query a metric:

```bash
mf query --metrics net_interest_margin --group-by metric_time__quarter --order -metric_time__quarter
```

Open the website locally at `http://localhost:8000`:

```bash
python -m http.server 8000 -d docs
```

## Data sources

- [FDIC BankFind Suite](https://api.fdic.gov/banks/docs/), quarterly financials from the first quarter of 2019
- [FRED](https://fred.stlouisfed.org), series FEDFUNDS and UNRATE

This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.
