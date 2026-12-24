-- Staging: typed bank statement lines.
select
    cast(bank_txn_id as bigint) as bank_txn_id,
    entity_id,
    cast(value_date as date) as value_date,
    cast(amount as decimal(18, 2)) as amount,
    reference,
    bank_account,
    date_trunc('month', value_date)::date as period_month
from {{ source('raw', 'bank_transactions') }}
