-- One row per bank. The name, state, and class come from the bank's latest quarter.
with bank_quarters as (
    select *
    from {{ ref('stg_fdic__financials') }}
    where is_in_industry_totals
),

latest_quarter as (
    select *
    from bank_quarters
    qualify row_number() over (partition by bank_id order by quarter_end_date desc) = 1
),

history as (
    select
        bank_id,
        min(quarter_end_date) as first_quarter_end_date,
        max(quarter_end_date) as last_quarter_end_date
    from bank_quarters
    group by bank_id
),

former_names as (
    select
        bank_quarters.bank_id,
        string_agg(distinct bank_quarters.bank_name, ', ' order by bank_quarters.bank_name) as former_names
    from bank_quarters
    join latest_quarter on bank_quarters.bank_id = latest_quarter.bank_id
    where bank_quarters.bank_name != latest_quarter.bank_name
    group by bank_quarters.bank_id
)

select
    latest_quarter.bank_id,
    latest_quarter.bank_name,
    -- many banks share a name, even within a state, so the label includes the ID
    concat_ws(', ', latest_quarter.bank_name, latest_quarter.state)
        || ' (' || latest_quarter.bank_id || ')' as bank_label,
    former_names.former_names,
    latest_quarter.state,
    latest_quarter.bank_class,
    history.first_quarter_end_date,
    history.last_quarter_end_date,
    history.last_quarter_end_date = (select max(quarter_end_date) from bank_quarters) as is_active

from latest_quarter
join history on latest_quarter.bank_id = history.bank_id
left join former_names on latest_quarter.bank_id = former_names.bank_id
