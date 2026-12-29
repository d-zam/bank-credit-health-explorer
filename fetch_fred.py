"""Download monthly interest rates and unemployment from FRED, one JSON Lines file per series."""

import json
import logging
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

URL = "https://api.stlouisfed.org/fred/series/observations"
START_DATE = "2019-01-01"  # the same start as the bank data
MAX_ATTEMPTS = 4
OUTPUT_DIR = Path("data/raw/fred")

SERIES = {
    "FEDFUNDS": "federal funds rate, monthly average",
    "UNRATE": "unemployment rate, seasonally adjusted",
}

log = logging.getLogger(__name__)


def get_api_key():
    """Read the key from .env, so it never appears in the code."""
    load_dotenv()
    key = os.environ.get("FRED_API_KEY")
    if not key:
        raise RuntimeError("FRED_API_KEY is missing. Add it to a .env file in this folder.")
    return key


def fetch_series(series_id, api_key):
    """Return every monthly value for one series, retrying if the problem looks temporary."""
    params = {
        "series_id": series_id,
        "observation_start": START_DATE,
        "file_type": "json",
        "api_key": api_key,
    }

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(URL, params=params, timeout=30)
            if response.status_code == 200:
                return response.json()["observations"]
            problem = f"status {response.status_code}"
            temporary = response.status_code == 429 or response.status_code >= 500
        except (requests.ConnectionError, requests.Timeout) as error:
            problem = type(error).__name__
            temporary = True

        # FRED puts the key in the web address, and raise_for_status() would print
        # that address. This message leaves it out.
        if not temporary:
            raise RuntimeError(f"{series_id}: {problem}. A 400 often means the key is wrong.")

        if attempt < MAX_ATTEMPTS:
            wait = 2 ** attempt  # 2, 4, 8 seconds
            log.warning("%s: %s on attempt %s, waiting %ss", series_id, problem, attempt, wait)
            time.sleep(wait)

    raise RuntimeError(f"Gave up on {series_id}: {problem}")


def save_rows(rows, path):
    """Write one JSON object per line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row) + "\n")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    api_key = get_api_key()

    for series_id, description in SERIES.items():
        observations = fetch_series(series_id, api_key)
        if not observations:
            raise RuntimeError(f"{series_id}: FRED returned no rows")
        rows = [
            {"series_id": series_id, "date": item["date"], "value": item["value"]}
            for item in observations
        ]
        save_rows(rows, OUTPUT_DIR / f"{series_id}.jsonl")
        log.info("%s (%s): saved %s months, latest %s", series_id, description, len(rows), rows[-1]["date"])


if __name__ == "__main__":
    main()
