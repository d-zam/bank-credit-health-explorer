"""Look at the raw FDIC files before modeling them."""

import duckdb

RAW = "read_json('data/raw/financials/*.jsonl')"

print("1. Row counts, and is it one row per bank per quarter?")
duckdb.sql(f"""
    select
        count(*) as row_count,
        count(distinct (CERT, REPDTE)) as bank_quarters,
        count(distinct REPDTE) as quarters
    from {RAW}
""").show()

print("2. JPMorgan Chase in 2025: how do the two charge-off columns relate?")
duckdb.sql(f"""
    select
        REPDTE,
        NTLNLS,
        NTLNLSQ,
        sum(NTLNLSQ) over (order by REPDTE) as running_total
    from {RAW}
    where CERT = 628 and REPDTE::varchar like '2025%'
    order by REPDTE
""").show()

print("3. Which banks have no quarterly charge-offs?")
duckdb.sql(f"""
    select
        CERT,
        any_value(NAME) as bank_name,
        any_value(STALP) as state,
        count(*) as quarters_missing
    from {RAW}
    where NTLNLSQ is null
    group by CERT
    order by bank_name
""").show(max_rows=50)
