"""Export the tables, chart data, and preset queries that the website uses.

Run this after dbt build. It writes everything the page needs to docs/data/.
"""

import json
import subprocess
from pathlib import Path

import duckdb

DATABASE = "data/bank_credit_health.duckdb"
OUTPUT = Path("docs/data")

# Each table is sorted so similar rows sit together, which makes the file smaller.
TABLES = {
    "fct_bank_quarter": "bank_id, quarter_end_date",
    "dim_bank": "bank_id",
    "fct_economy_quarter": "quarter_end_date",
}

CHART_METRICS = [
    "credit_card_net_charge_off_rate",
    "net_interest_margin",
    "average_federal_funds_rate",
]

# Stored as fractions, shown on the page as percents
PERCENT_COLUMNS = CHART_METRICS + [
    "average_unemployment_rate",
    "net_charge_off_rate",
    "noncurrent_loan_rate",
    "reserve_coverage",
    "loan_to_deposit_ratio",
]

# "metrics" presets get their SQL from MetricFlow, so the site always matches the semantic layer.
# "sql" presets are written by hand, for questions that don't use a metric.
PRESETS = [
    {
        "question": "How did margins and card losses follow interest rates?",
        "note": "These are the numbers behind the chart, for all banks combined.",
        "metrics": CHART_METRICS,
        "group_by": "metric_time__quarter",
        "order": "-metric_time__quarter",
    },
    {
        "question": "Do small or large banks earn wider margins?",
        "note": "Banks are grouped by total assets in each quarter, so a bank can move between groups.",
        "metrics": ["net_interest_margin", "net_charge_off_rate"],
        "group_by": "metric_time__quarter,bank_quarter__asset_size_group",
        "order": "-metric_time__quarter,bank_quarter__asset_size_group",
    },
    {
        "question": "Have banks set aside enough for bad loans?",
        "note": "Reserve coverage compares money set aside with loans already in trouble. Under 100% means there is less set aside than that.",
        "metrics": ["reserve_coverage", "noncurrent_loan_rate"],
        "group_by": "metric_time__quarter",
        "order": "-metric_time__quarter",
    },
    {
        "question": "What does one bank's history look like?",
        "note": "Change TRUIST to another name, in capitals. Old names work too: BRANCH BANKING finds the same bank.",
        "sql": """SELECT
    b.bank_label,
    f.quarter_end_date,
    f.reported_bank_name AS name_that_quarter,
    ROUND(f.total_loan_amount / 1e6, 1) AS loans_in_billions,
    4.0 * f.net_charge_off_amount / NULLIF(f.average_loan_amount, 0) AS net_charge_off_rate,
    4.0 * f.net_interest_income_amount / NULLIF(f.average_earning_asset_amount, 0) AS net_interest_margin
FROM fct_bank_quarter AS f
JOIN dim_bank AS b ON f.bank_id = b.bank_id
WHERE b.bank_name LIKE '%TRUIST%' OR b.former_names LIKE '%TRUIST%'
ORDER BY b.bank_label, f.quarter_end_date DESC""",
    },
    {
        "question": "Which large banks are no longer reporting?",
        "note": "Some merged and some failed. This data doesn't say which.",
        "sql": """SELECT
    b.bank_label,
    b.last_quarter_end_date,
    ROUND(f.total_asset_amount / 1e6, 1) AS last_assets_in_billions
FROM dim_bank AS b
JOIN fct_bank_quarter AS f
    ON b.bank_id = f.bank_id
    AND b.last_quarter_end_date = f.quarter_end_date
WHERE NOT b.is_active
ORDER BY last_assets_in_billions DESC
LIMIT 20""",
    },
]


def metric_sql(metrics, group_by, order):
    """Ask MetricFlow for the SQL behind one or more metrics."""
    command = [
        "mf", "query",
        "--metrics", ",".join(metrics),
        "--group-by", group_by,
        "--order", order,
        "--explain",
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    start = result.stdout.find("SELECT")
    if result.returncode != 0 or start == -1:
        raise RuntimeError(f"MetricFlow failed for {metrics}:\n{result.stdout}{result.stderr}")
    return result.stdout[start:].strip()


def export_table(connection, table, sort_by):
    """Write one table to Parquet and return its column names."""
    path = OUTPUT / f"{table}.parquet"
    connection.sql(f"SELECT * FROM {table} ORDER BY {sort_by}").write_parquet(str(path), compression="zstd")
    return [name for name, *_ in connection.sql(f"DESCRIBE {table}").fetchall()]


def export_chart(connection):
    """Return one row per quarter, using the same metric definitions as everything else."""
    sql = metric_sql(CHART_METRICS, "metric_time__quarter", "metric_time__quarter")
    rows = connection.sql(sql).fetchall()
    return [
        {"quarter": f"{day.year} Q{(day.month + 2) // 3}", "values": [round(value, 5) for value in values]}
        for day, *values in rows
    ]


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(DATABASE, read_only=True) as connection:
        tables = {table: export_table(connection, table, sort_by) for table, sort_by in TABLES.items()}
        chart = export_chart(connection)

    queries = []
    for preset in PRESETS:
        if "metrics" in preset:
            sql = metric_sql(preset["metrics"], preset["group_by"], preset["order"])
        else:
            sql = preset["sql"]
        queries.append({"question": preset["question"], "note": preset["note"], "sql": sql})

    site = {"tables": tables, "chart": chart, "percent_columns": PERCENT_COLUMNS, "queries": queries}
    (OUTPUT / "site.json").write_text(json.dumps(site, indent=2))
    print(f"Exported {len(tables)} tables, {len(chart)} quarters, and {len(queries)} queries to {OUTPUT}")


if __name__ == "__main__":
    main()
