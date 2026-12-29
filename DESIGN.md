# Design decisions

The main choices in this project, why I made them, and what would change my mind.

## 1. The rates cover the same banks as the FDIC's totals

The API returns more institutions than the FDIC counts in its industry totals. Two classes make up the difference: `NC`, which isn't FDIC-insured, and `OI`, which is an insured branch of a foreign bank. Without them, the third quarter of 2026 has 4,205 banks, the same number the FDIC reports.

I noticed this because 17 foreign branches report loans but no charge-offs, reserves, or interest income. A 0 would say they lost nothing, and counting their loans would make the loss rate look too low. My first rule was to drop any bank with missing charge-offs, but that kept 62 uninsured institutions. The class covers both.

They stay in staging, flagged with `is_in_industry_totals`, and are filtered out of `fct_bank_quarter`.

**Trade-off:** the project can't say anything about these institutions.

## 2. Rates use quarterly figures, not year-to-date ones

The FDIC sends both. They agree until one bank absorbs another. Then the buyer's year-to-date figure takes in the other bank's losses from earlier in the year, while its quarterly figures don't change.

| Buyer | Bank absorbed | Its last year-to-date charge-offs | Gap in the buyer's figures |
|---|---|---|---|
| JPMorgan Chase | Chase Bank USA | $815.3 million | $815.3 million |
| PNC | BBVA USA | $292.9 million | $292.9 million |
| Capital One | Capital One Bank USA | $1,839.3 million | $1,839.3 million |
| U.S. Bank | MUFG Union Bank | $126.8 million | $126.8 million |

Subtracting one year-to-date figure from the next would show losses the buyer didn't have that quarter. `checks/quarters_vs_year_to_date.sql` lists every case.

## 3. Rates divide by average loans

Losses build up over a quarter, so I divide by the average of the opening and closing loan balance.

**Known gap:** when a bank absorbs another, its opening balance doesn't include the loans it is about to take on. Its average is too low that quarter, so its loss rate looks too high.

## 4. Ratios aren't stored

Averaging a stored ratio gives the wrong answer at a higher level, because a small bank would count as much as a large one. The fact table holds the amounts, and the division happens when the query runs.

I checked the result against the FDIC's Quarterly Banking Profile for the third quarter of 2026 (`checks/industry_rates.sql`):

| | This project | FDIC |
|---|---|---|
| Banks | 4,205 | 4,205 |
| Net charge-off rate | 0.55% | 0.55% |
| Net interest margin | 3.39% | 3.39% |

## 5. Banks show their current name

Since 2019, 442 banks have changed names. BB&T is now Truist, and Golden Pacific Bank is now SoFi Bank.

`dim_bank` has one row per bank with its latest name, so a bank's whole history appears under the name people know today. Earlier names are in `former_names`, so a search for the old one still works. The name a bank used in a given quarter stays on the fact table as `reported_bank_name`.

A dimension with one row per version of a bank would also work, but every query would need to join on dates to answer a question few people ask.

**Trade-off:** when a buyer takes a new name, its history from before the merger shows the new name too.

Names aren't unique. In the third quarter of 2026, 788 banks shared a name with at least one other, so joins use the FDIC certificate number.

## 6. Interest rates are averaged to the quarter

The bank data is quarterly and the federal funds rate is monthly, so `fct_economy_quarter` averages the three months. Using only the last month would miss a change earlier in the quarter. A quarter is left out until all three months are published.

Unemployment can have a missing month. The average uses the months that exist, and `unemployment_month_count` shows how many there were.

**What this can't show:** a loss rate that rises after interest rates do isn't proof that one caused the other. Pandemic aid also kept losses low in 2021.

## 7. The website uses Parquet files

The bank table is about 20 MB as a CSV and 4 MB as Parquet, so the page loads much faster. Parquet also keeps the column types, so the page doesn't have to be told what they are.

As in my Medicare project, the files load into DuckDB in the visitor's browser, so there is no server to pay for or secure.

**What would change this:** loan-level data, which would be too large to send to a browser.
