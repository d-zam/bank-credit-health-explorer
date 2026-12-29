-- One row per quarter. Averages the monthly figures, to line up with the bank data.
with quarters as (
    select
        last_day(date_trunc('quarter', month_start_date) + interval 2 month) as quarter_end_date,
        avg(observation_value) filter (series_id = 'FEDFUNDS') as federal_funds_rate,
        avg(observation_value) filter (series_id = 'UNRATE') as unemployment_rate,
        count(observation_value) filter (series_id = 'FEDFUNDS') as federal_funds_month_count,
        count(observation_value) filter (series_id = 'UNRATE') as unemployment_month_count
    from {{ ref('stg_fred__observations') }}
    group by 1
)

select *
from quarters
where federal_funds_month_count = 3  -- leave out a quarter that isn't finished
