"""Download quarterly bank financials from the FDIC, one JSON Lines file per quarter."""

import json
import logging
import time
from datetime import date
from pathlib import Path

import requests

URL = "https://api.fdic.gov/banks/financials"
FIRST_YEAR = 2019  # three years before rates started rising in March 2022
ROW_LIMIT = 10000  # about twice the number of banks, so one request covers a quarter
MAX_ATTEMPTS = 4
OUTPUT_DIR = Path("data/raw/financials")

# Dollar amounts are in thousands. A name ending in Q covers one quarter.
# The same name without the Q adds up from January 1.
FIELDS = [
    "CERT",      # FDIC certificate number, the bank's ID
    "REPDTE",    # quarter end date
    "NAME",
    "STALP",     # state
    "BKCLASS",   # type of charter; NC is not FDIC-insured, OI is an insured foreign branch
    "ASSET",     # total assets
    "DEP",       # total deposits
    "LNLSGR",    # total loans
    "LNCRCD",    # credit card loans
    "NCLNLS",    # noncurrent loans
    "LNATRES",   # reserve for loan losses
    "NTLNLS",    # net charge-offs, year to date
    "NTLNLSQ",   # net charge-offs, quarter
    "NTCRCD",    # credit card net charge-offs, year to date
    "NTCRCDQ",   # credit card net charge-offs, quarter
    "ERNAST",    # earning assets
    "NIM",       # net interest income, year to date
    "NIMQ",      # net interest income, quarter
]

log = logging.getLogger(__name__)


def quarter_ends(first_year, today):
    """Return every quarter end from first_year up to today, like '20190331'."""
    quarters = []
    for year in range(first_year, today.year + 1):
        for month, day in [(3, 31), (6, 30), (9, 30), (12, 31)]:
            quarter_end = date(year, month, day)
            if quarter_end < today:
                quarters.append(quarter_end.strftime("%Y%m%d"))
    return quarters


def get_json(params):
    """Call the API and return the response, retrying if the problem looks temporary."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(URL, params=params, timeout=60)
            temporary = response.status_code == 429 or response.status_code >= 500
            if not temporary:
                response.raise_for_status()  # a 404, for example, stops here
                return response.json()
            problem = f"status {response.status_code}"
        except (requests.ConnectionError, requests.Timeout) as error:
            problem = type(error).__name__

        if attempt < MAX_ATTEMPTS:
            wait = 2 ** attempt  # 2, 4, 8 seconds
            log.warning("%s on attempt %s, waiting %ss", problem, attempt, wait)
            time.sleep(wait)

    raise RuntimeError(f"Gave up on {params['filters']}: {problem}")


def fetch_quarter(quarter):
    """Return one row per bank for one quarter."""
    params = {
        "filters": f"REPDTE:{quarter}",
        "fields": ",".join(FIELDS),
        "limit": ROW_LIMIT,
        "format": "json",
    }
    result = get_json(params)
    rows = [item["data"] for item in result["data"]]

    expected = result["meta"]["total"]
    if len(rows) != expected:
        raise RuntimeError(f"{quarter}: got {len(rows)} rows, FDIC has {expected}")
    return rows


def save_rows(rows, path):
    """Write one JSON object per line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row) + "\n")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    quarters = quarter_ends(FIRST_YEAR, date.today())

    for quarter in quarters:
        rows = fetch_quarter(quarter)
        if not rows:
            # Banks file weeks after a quarter ends, so only the newest can be empty.
            if quarter == quarters[-1]:
                log.info("%s: not published yet", quarter)
                continue
            raise RuntimeError(f"{quarter}: no rows, but later quarters should exist")
        save_rows(rows, OUTPUT_DIR / f"{quarter}.jsonl")
        log.info("%s: saved %s banks", quarter, len(rows))


if __name__ == "__main__":
    main()
