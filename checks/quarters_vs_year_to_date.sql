-- Do a bank's quarterly charge-offs add up to its year-to-date figure?
-- Returns the bank quarters where they don't, largest gap first.
with running as (
    select
        bank_name,
        quarter_end_date,
        net_charge_off_ytd_amount,
        sum(net_charge_off_amount) over (
            partition by bank_id, year(quarter_end_date)
            order by quarter_end_date
        ) as running_total,
        count(*) over (
            partition by bank_id, year(quarter_end_date)
            order by quarter_end_date
        ) as quarters_so_far,
        quarter(quarter_end_date) as quarter_number
    from {{ ref('stg_fdic__financials') }}
    where is_in_industry_totals
)

select
    bank_name,
    quarter_end_date,
    running_total,
    net_charge_off_ytd_amount,
    net_charge_off_ytd_amount - running_total as difference
from running
where quarters_so_far = quarter_number  -- skip banks missing an earlier quarter
    and running_total != net_charge_off_ytd_amount
order by abs(difference) desc
