-- One row per bank per quarter. Dollar amounts are in thousands.
-- Covers the same banks as the FDIC's industry totals.
with financials as (
    select *
    from {{ ref('stg_fdic__financials') }}
    where is_in_industry_totals
)

select
    -- identifiers
    current_quarter.bank_quarter_id,
    current_quarter.bank_id,
    current_quarter.quarter_end_date,

    -- the bank as it was that quarter; dim_bank has its current name and state
    current_quarter.bank_name as reported_bank_name,
    current_quarter.state as reported_state,
    case
        when current_quarter.total_asset_amount < 1000000 then '1. Under $1 billion'
        when current_quarter.total_asset_amount < 10000000 then '2. $1 to $10 billion'
        when current_quarter.total_asset_amount < 100000000 then '3. $10 to $100 billion'
        when current_quarter.total_asset_amount < 250000000 then '4. $100 to $250 billion'
        else '5. $250 billion and over'
    end as asset_size_group,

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
