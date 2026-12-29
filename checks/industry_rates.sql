-- Rates for all banks combined, to compare with the FDIC's Quarterly Banking Profile.
-- Quarterly activity is multiplied by 4 to give a yearly rate.
select
    quarter_end_date,
    count(*) as banks,
    round(400.0 * sum(net_charge_off_amount) / sum(average_loan_amount), 2) as net_charge_off_rate,
    round(400.0 * sum(credit_card_net_charge_off_amount) / sum(average_credit_card_loan_amount), 2) as credit_card_net_charge_off_rate,
    round(400.0 * sum(net_interest_income_amount) / sum(average_earning_asset_amount), 2) as net_interest_margin
from {{ ref('fct_bank_quarter') }}
group by quarter_end_date
order by quarter_end_date desc
