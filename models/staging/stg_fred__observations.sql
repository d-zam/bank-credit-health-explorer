-- One row per series per month.
select
    series_id || '_' || date as observation_id,
    series_id,
    cast(date as date) as month_start_date,
    -- FRED sends a period when a month has no value
    cast(nullif(value, '.') as decimal(6, 2)) as observation_value

from {{ source('fred', 'observations') }}
