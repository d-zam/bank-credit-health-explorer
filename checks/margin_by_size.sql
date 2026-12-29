-- Net interest margin by bank size for the latest quarter, to compare with the
-- FDIC's Quarterly Banking Profile.
select
    asset_size_group,
    count(*) as banks,
    round(400.0 * sum(net_interest_income_amount) / sum(average_earning_asset_amount), 2) as net_interest_margin,
    round(400.0 * sum(net_charge_off_amount) / sum(average_loan_amount), 2) as net_charge_off_rate
from {{ ref('fct_bank_quarter') }}
where quarter_end_date = (select max(quarter_end_date) from {{ ref('fct_bank_quarter') }})
group by asset_size_group
order by asset_size_group
