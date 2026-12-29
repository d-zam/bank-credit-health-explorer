-- One row per bank per quarter. Dollar amounts are in thousands, as the FDIC sends them.
select
    -- identifiers and location
    ID as bank_quarter_id,
    cast(CERT as integer) as bank_id,
    cast(strptime(REPDTE, '%Y%m%d') as date) as quarter_end_date,
    NAME as bank_name,
    nullif(STALP, '') as state,
    BKCLASS as bank_class,

    -- balances on the last day of the quarter
    cast(ASSET as bigint) as total_asset_amount,
    cast(ERNAST as bigint) as earning_asset_amount,
    cast(DEP as bigint) as total_deposit_amount,
    cast(LNLSGR as bigint) as total_loan_amount,
    cast(LNCRCD as bigint) as credit_card_loan_amount,
    cast(NCLNLS as bigint) as noncurrent_loan_amount,
    cast(LNATRES as bigint) as loan_loss_reserve_amount,

    -- activity during the quarter; charge-offs are negative when a bank recovers more than it writes off
    cast(NTLNLSQ as bigint) as net_charge_off_amount,
    cast(NTCRCDQ as bigint) as credit_card_net_charge_off_amount,
    cast(NIMQ as bigint) as net_interest_income_amount,

    -- the same activity added up from January 1
    cast(NTLNLS as bigint) as net_charge_off_ytd_amount,
    cast(NTCRCD as bigint) as credit_card_net_charge_off_ytd_amount,
    cast(NIM as bigint) as net_interest_income_ytd_amount,

    -- the FDIC leaves these two classes out of its industry totals:
    -- NC is not FDIC-insured, and OI is an insured branch of a foreign bank
    BKCLASS not in ('NC', 'OI') as is_in_industry_totals

from {{ source('fdic', 'financials') }}
