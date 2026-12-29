-- One row per bank per quarter. Dollar amounts are in thousands.
-- Only includes banks with income data, so every row can be used in a rate.
with financials as (
    select *
    from {{ ref('stg_fdic__financials') }}
    where has_income_data
)

select
    -- identifiers
    current_quarter.bank_quarter_id,
    current_quarter.bank_id,
    current_quarter.bank_name,
    current_quarter.state,
    current_quarter.quarter_end_date,

    -- balances on the last day of the quarter
    current_quarter.total_asset_amount,
    current_quarter.total_deposit_amount,
    current_quarter.total_loan_amount,
    current_quarter.credit_card_loan_amount,
    current_quarter.noncurrent_loan_amount,
    current_quarter.loan_loss_reserve_amount,

    -- average of the opening and closing balance, used as the bottom half of a rate
    -- a bank's first quarter has no opening balance, so it uses the closing one
    (coalesce(previous_quarter.total_loan_amount, current_quarter.total_loan_amount)
        + current_quarter.total_loan_amount) / 2.0 as average_loan_amount,
    (coalesce(previous_quarter.credit_card_loan_amount, current_quarter.credit_card_loan_amount)
        + current_quarter.credit_card_loan_amount) / 2.0 as average_credit_card_loan_amount,
    (coalesce(previous_quarter.earning_asset_amount, current_quarter.earning_asset_amount)
        + current_quarter.earning_asset_amount) / 2.0 as average_earning_asset_amount,

    -- activity during the quarter
    current_quarter.net_charge_off_amount,
    current_quarter.credit_card_net_charge_off_amount,
    current_quarter.net_interest_income_amount

from financials as current_quarter
left join financials as previous_quarter
    on current_quarter.bank_id = previous_quarter.bank_id
    and previous_quarter.quarter_end_date = last_day(current_quarter.quarter_end_date - interval 3 month)
